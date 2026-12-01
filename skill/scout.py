#!/usr/bin/env python3
"""repo-scout - find existing GitHub repositories that already solve a need.

Reads a plan JSON (written by the skill's model), searches GitHub, prints ONE
compact JSON. Text coming back from GitHub is untrusted data: it is length
capped, sanitised and never executed or obeyed.
Stdlib only. No repository is ever cloned, installed or run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

VERSION = "0.1.2"

DEFAULTS = {
    # tiers
    "tier_a_min": 50,          # stars:>=50
    "tier_b_min": 1,           # stars:1..49
    "tier_c_stars": 0,         # stars:0
    "low_star_max": 5,         # "low star" for the reserved slots
    "low_star_slots": 3,       # reserved slots for repos with stars <= low_star_max
    # recency windows (months)
    "pushed_months_ab": 24,
    "pushed_months_c": 12,
    # request shape
    "per_page": 30,
    "workers": 4,              # small: secondary limits punish concurrency
    "timeout": 15,
    "retries": 2,
    "max_backoff": 8,
    # depth
    "quick_queries": 4,
    "deep_queries": 6,
    "readme_top": 12,          # readmes fetched at most for this many candidates
    "readme_bytes": 2000,
    "readme_gist": 200,
    "max_candidates": 10,
    # text caps
    "desc_max": 160,
    "topics_max": 5,
    "output_max_chars": 8000,
    # scoring weights
    "w_name": 3.0,
    "w_topic": 2.0,
    "w_desc": 1.5,
    "w_recency": 1.0,
    "half_life_months": 24.0,
    "w_license": 0.5,
    "w_log_stars": 0.35,       # small: keeps 0-star repos reachable
    "penalty_missing_must": 0.75,
    # search limits VERIFIED 2026-11-19 (see docs/api-notes.md)
    "search_limit_auth": 30,
    "search_limit_unauth": 10,
    # cache
    "cache_ttl_search": 86400,
    "cache_ttl_readme": 604800,
    "cache_cap_bytes": 20 * 1024 * 1024,
}

API_ROOT = "https://api.github.com"
README_RAW = "application/vnd.github.raw+json"
JSON_ACCEPT = "application/vnd.github+json"

EXIT_OK, EXIT_BAD_INPUT, EXIT_RATE, EXIT_NETWORK = 0, 2, 3, 4

# ---------------------------------------------------------------- sanitising

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")
_HTML = re.compile(r"<[^>]{0,200}>")
_BADGE = re.compile(r"!\[[^\]]{0,120}\]\([^)]{0,300}\)|\[!\[[^\]]{0,120}\]\([^)]{0,300}\)\]\([^)]{0,300}\)")
_MD_LINK = re.compile(r"\[([^\]]{0,120})\]\(([^)]{0,300})\)")


def sanitize(text, max_len):
    """Untrusted text -> inert, printable, length-capped data."""
    if not isinstance(text, str):
        return ""
    s = _ANSI.sub("", text)
    s = _CTRL.sub(" ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[:max_len].rstrip()
    return s


def sanitize_readme(text, max_bytes=DEFAULTS["readme_bytes"]):
    """README -> plain text: no HTML, badges or links survive."""
    s = sanitize(text, max_bytes)
    s = re.sub(r"(?is)<(script|style|svg)\b[^>]{0,200}>.*?</\1>", " ", s)
    s = _HTML.sub(" ", s)
    s = _BADGE.sub(" ", s)
    s = _MD_LINK.sub(r"\1", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


INJECT_HINT = re.compile(r"ignore (all )?previous|disregard (the )?above|you are now|system prompt", re.I)


def readme_summary(text, gist_len=DEFAULTS["readme_gist"]):
    """flags + gist derived from sanitised README text."""
    clean = sanitize_readme(text)
    lowered = clean.lower()
    flags = {
        "i": 1 if re.search(r"\binstall", lowered) else 0,
        "u": 1 if re.search(r"\busage|\bquick ?start|\bgetting started", lowered) else 0,
        "c": min(9, clean.count("```") // 2),
        # "s" counts prompt-injection-looking text; it stays inert data either way.
        "s": 1 if INJECT_HINT.search(clean) else 0,
    }
    gist = ""
    for para in re.split(r"(?<=[.!?])\s+|\n+", clean):
        para = para.strip().lstrip("#*>-" + chr(0x2022) + " ").strip()
        if len(para) < 40 or para.startswith("|") or INJECT_HINT.search(para):
            continue  # a paragraph that tries to give orders is not a summary
        gist = sanitize(para, gist_len)
        break
    return {"g": gist, "f": flags}


# ---------------------------------------------------------------- urls

_FULL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9._-]{0,38})/[A-Za-z0-9._-]{1,100}$")


def repo_url(full_name):
    """Only ever build https://github.com/<owner>/<repo>, nothing else."""
    if isinstance(full_name, str) and _FULL_RE.match(full_name) and "//" not in full_name:
        return "https://github.com/" + full_name
    return ""


_TOKEN_OK = re.compile(r"^[A-Za-z0-9.+#_-]{1,40}$")


def safe_token(value):
    v = sanitize(value, 40).strip().lower()
    return v if _TOKEN_OK.match(v) else ""


# ---------------------------------------------------------------- queries

def month_floor(now, months):
    """Approximate now - N months (good enough for a pushed:> window)."""
    return now - timedelta(days=int(months * 30.44))


def build_query(pq, tier, now, d=DEFAULTS):
    """One repository-search query string for one plan query and star tier."""
    parts = [sanitize(pq.get("keywords") or "", 200).strip()]
    lang = safe_token(pq.get("language") or "")
    topic = safe_token(pq.get("topic") or "")
    if lang:
        parts.append("language:" + lang)
    if topic:
        parts.append("topic:" + topic)
    months = d["pushed_months_c"] if tier == "C" else d["pushed_months_ab"]
    parts.append("pushed:>" + month_floor(now, months).strftime("%Y-%m-%d"))
    parts.append("is:public")
    parts.append("fork:false")
    parts.append("archived:false")
    if tier == "A":
        parts.append("stars:>=%d" % d["tier_a_min"])
    elif tier == "B":
        parts.append("stars:%d..%d" % (d["tier_b_min"], d["tier_a_min"] - 1))
    else:
        parts.append("stars:%d" % d["tier_c_stars"])
    return " ".join(p for p in parts if p).strip()


def search_url(query, per_page=DEFAULTS["per_page"]):
    return "%s/search/repositories?%s" % (
        API_ROOT,
        urllib.parse.urlencode({"q": query, "per_page": per_page, "page": 1}),
    )


def readme_url(full_name):
    return "%s/repos/%s/readme" % (API_ROOT, full_name)


def normalise_url(url):
    p = urllib.parse.urlsplit(url)
    q = sorted(urllib.parse.parse_qsl(p.query))
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), ""))


# ---------------------------------------------------------------- normalise

_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def parse_date(value):
    if not isinstance(value, str):
        return None
    m = _ISO.match(value.strip())
    if not m:
        return None
    try:
        return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)), tzinfo=timezone.utc)
    except ValueError:
        return None


def normalise_repo(raw):
    """Whitelist 9 fields. Everything else GitHub sends is dropped."""
    if not isinstance(raw, dict):
        return None
    if raw.get("private"):
        # is:public in the query should keep these away; this guard also covers
        # cached or drifted responses, so private data never reaches the output.
        return None
    full = sanitize(raw.get("full_name") or "", 120)
    if "/" not in full or not repo_url(full):
        return None
    license_spdx = ""
    lic = raw.get("license")
    if isinstance(lic, dict):
        license_spdx = sanitize(lic.get("spdx_id") or "", 40)
        if license_spdx.upper() == "NOASSERTION":
            license_spdx = sanitize(lic.get("key") or "", 40)
    topics = [sanitize(t, 40) for t in (raw.get("topics") or []) if isinstance(t, str)]
    return {
        "full_name": full,
        "description": sanitize(raw.get("description") or "", DEFAULTS["desc_max"]),
        "stars": int(raw.get("stargazers_count") or 0),
        "language": sanitize(raw.get("language") or "", 30) or "",
        "topics": [t for t in topics if t][: DEFAULTS["topics_max"]],
        "pushed_at": (parse_date(raw.get("pushed_at")) or datetime(1970, 1, 1, tzinfo=timezone.utc)).strftime("%Y-%m"),
        "_pushed": parse_date(raw.get("pushed_at")),
        "license": license_spdx,
        "size": int(raw.get("size") or 0),
        "html_url": repo_url(full),
        "archived": bool(raw.get("archived")),
        "fork": bool(raw.get("fork")),
    }


def passes_filters(rep):
    if rep["archived"] or rep["fork"]:
        return False
    if rep["size"] <= 0:
        return False
    if rep["stars"] == 0 and not rep["description"].strip():
        return False
    return True


# ---------------------------------------------------------------- scoring

def tokenize(text):
    return [t for t in re.split(r"[^a-z0-9+#._-]+", (text or "").lower()) if len(t) > 1]


def keyword_score(rep, keywords):
    name = rep["full_name"].lower()
    desc = rep["description"].lower()
    topics = [t.lower() for t in rep["topics"]]
    total = 0.0
    for kw in keywords:
        if kw in name:
            total += DEFAULTS["w_name"]
        if any(kw in t for t in topics):
            total += DEFAULTS["w_topic"]
        if kw in desc:
            total += DEFAULTS["w_desc"]
    return total


def recency_score(rep, now):
    pushed = rep.get("_pushed")
    if not pushed:
        return 0.0
    months = max(0.0, (now - pushed).days / 30.44)
    return DEFAULTS["w_recency"] * (0.5 ** (months / DEFAULTS["half_life_months"]))


def score_repo(rep, keywords, must, now):
    score = keyword_score(rep, keywords)
    score += recency_score(rep, now)
    if rep["license"]:
        score += DEFAULTS["w_license"]
    score += DEFAULTS["w_log_stars"] * math.log1p(max(0, rep["stars"]))
    blob = (rep["full_name"] + " " + rep["description"] + " " + " ".join(rep["topics"])).lower()
    for m in must:
        if m and m not in blob:
            score -= DEFAULTS["penalty_missing_must"]
    return round(score, 3)


def apply_low_star_quota(cands, max_items, slots=DEFAULTS["low_star_slots"], d=DEFAULTS):
    """Keep >= `slots` repos with stars <= low_star_max when any survived filters."""
    ordered = sorted(cands, key=lambda c: -c["score"])
    low = [c for c in ordered if c["stars"] <= d["low_star_max"]]
    high = [c for c in ordered if c["stars"] > d["low_star_max"]]
    take = low[:slots]
    rest = (low[slots:] + high)[: max(0, max_items - len(take))]
    out = take + rest
    if len(out) < max_items:
        seen = {c["full_name"] for c in out}
        out += [c for c in ordered if c["full_name"] not in seen][: max_items - len(out)]
    return sorted(out, key=lambda c: -c["score"])


# ---------------------------------------------------------------- cache

def cache_dir():
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME")
    if not base:
        base = os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "repo-scout")


class Cache(object):
    """Public API responses only, keyed by normalised URL. No tokens ever written."""

    def __init__(self, enabled=True, root=None, cap=DEFAULTS["cache_cap_bytes"]):
        self.enabled = enabled
        self.root = root or cache_dir()
        self.cap = cap
        self.hits = 0

    def _path(self, url):
        digest = hashlib.sha256(normalise_url(url).encode("utf-8")).hexdigest()
        return os.path.join(self.root, digest[:2], digest + ".json")

    def get(self, url, ttl):
        if not self.enabled:
            return None
        try:
            path = self._path(url)
            if not os.path.exists(path):
                return None
            if time.time() - os.path.getmtime(path) > ttl:
                return None
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data.get("b")
        except (OSError, ValueError):
            return None

    def put(self, url, body):
        if not self.enabled:
            return
        try:
            path = self._path(url)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"t": int(time.time()), "b": body}, fh)
            os.replace(tmp, path)
            self._prune()
        except OSError:
            pass

    def _prune(self):
        try:
            entries = []
            total = 0
            for dirpath, _, names in os.walk(self.root):
                for n in names:
                    p = os.path.join(dirpath, n)
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    total += st.st_size
                    entries.append((st.st_mtime, p))
            if total <= self.cap:
                return
            for _, p in sorted(entries):
                try:
                    total -= os.path.getsize(p)
                    os.remove(p)
                except OSError:
                    pass
                if total <= self.cap:
                    return
        except OSError:
            pass


# ---------------------------------------------------------------- transport

class Result(object):
    def __init__(self, status=0, headers=None, body="", error=None):
        self.status = status
        self.headers = headers or {}
        self.body = body
        self.error = error


def gh_available(timeout=8):
    try:
        return subprocess.run(
            ["gh", "auth", "status"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout
        ).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


class Transport(object):
    """Three auth modes, in order: `gh api`, env token, unauthenticated."""

    def __init__(self, timeout=DEFAULTS["timeout"]):
        self.timeout = timeout
        self.mode = "anon"
        env = (os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or "").strip()
        self._env_token = env or None
        if gh_available():
            self.mode = "gh"
        elif env:
            self.mode = "token"
        self.requests = 0
        self._lock = threading.Lock()

    def get(self, url, accept=JSON_ACCEPT):
        with self._lock:
            self.requests += 1
        try:
            if self.mode == "gh":
                return self._gh(url, accept)
            return self._urllib(url, accept)
        except Exception as exc:  # network layer never crashes the run
            return Result(error=redact("%s: %s" % (type(exc).__name__, exc)))

    def _gh(self, url, accept):
        proc = subprocess.run(
            ["gh", "api", "--include", "-H", "Accept: " + accept, url],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=self.timeout,
        )
        out = proc.stdout.decode("utf-8", "replace")
        if proc.returncode != 0:
            err = redact((proc.stderr.decode("utf-8", "replace") or out)[:400])
            if "rate limit" in err.lower() or "403" in err or "429" in err:
                return Result(status=403, headers={"retry-after": "2"}, body="", error=err)
            return Result(error=err)
        return _parse_http(out)

    def _urllib(self, url, accept):
        headers = {"User-Agent": "repo-scout/%s" % VERSION, "Accept": accept}
        if self.mode == "token":
            headers["Authorization"] = "Bearer " + self._env_token
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8", "replace")
                # urllib title-cases header names; callers look them up lowercase
                return Result(resp.status, {k.lower(): v for k, v in resp.headers.items()}, body)
        except urllib.error.HTTPError as exc:
            body = ""
            try:
                body = exc.read().decode("utf-8", "replace")
            except Exception:
                pass
            norm = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            return Result(exc.code, norm, body)
        except urllib.error.URLError as exc:
            return Result(error=redact("URLError: %s" % exc.reason))


def _parse_http(raw):
    head, _, body = raw.partition("\r\n\r\n")
    if not _:
        head, _, body = raw.partition("\n\n")
    lines = head.splitlines()
    status = 0
    headers = {}
    for line in lines:
        if line.upper().startswith("HTTP/") and " " in line:
            try:
                status = int(line.split()[1])
            except (IndexError, ValueError):
                status = 0
        elif ":" in line:
            k, _, v = line.partition(":")
            headers[k.strip().lower()] = v.strip()
    return Result(status, headers, body)


class OfflineTransport(object):
    """Reads tests/fixtures only. Used by --offline."""

    def __init__(self, fixture_path):
        self.mode = "offline"
        self.requests = 0
        with open(fixture_path, "r", encoding="utf-8") as fh:
            self.data = json.load(fh)

    def get(self, url, accept=JSON_ACCEPT):
        self.requests += 1
        if "/readme" in url:
            name = url.split("/repos/")[1].split("/readme")[0]
            body = self.data.get("readme", {}).get(name)
            return Result(404, {}, "", error="no fixture readme") if body is None else Result(200, {}, body)
        q = urllib.parse.parse_qs(urllib.parse.urlsplit(url).query).get("q", [""])[0]
        # a key present with [] must serve an empty page (the fallback tests
        # need zero-result searches); only an absent key falls to _default
        items = self.data.get("search", {}).get(q)
        if items is None:
            items = self.data.get("search", {}).get("_default", [])
        return Result(200, {}, json.dumps({"items": items, "total_count": len(items)}))


# ---------------------------------------------------------------- redaction

def redact(text):
    if not isinstance(text, str):
        return text
    for var in ("GH_TOKEN", "GITHUB_TOKEN"):
        val = (os.environ.get(var) or "").strip()
        if len(val) > 7:
            text = text.replace(val, "***")
    text = re.sub(r"(?i)(authorization[\"'\s:=]+)[^\r\n,;'\"]+", r"\1***", text)
    text = re.sub(r"(?i)\b(gh[pousr]_[A-Za-z0-9]{8,})", "***", text)
    text = re.sub(r"github_pat_[A-Za-z0-9_]+", "***", text)
    return text


# ---------------------------------------------------------------- rate budget

def probe_search_budget(transport, d=DEFAULTS):
    """Remaining search requests this minute. 0 when the probe itself was
    rate limited (plan nothing rather than hammer), None when the probe
    failed (the caller then assumes the smaller anonymous budget)."""
    res = transport.get(API_ROOT + "/rate_limit")
    if res.status in (403, 429):
        return 0
    try:
        payload = json.loads(res.body or "{}")
        return int(payload["resources"]["search"]["remaining"])
    except (ValueError, KeyError, TypeError):
        pass
    hdr = res.headers.get("x-ratelimit-remaining")
    if hdr and hdr.isdigit():
        return int(hdr)
    return None


def fit_budget(query_count, tiers, remaining, d=DEFAULTS):
    """Drop tiers B, then A, then per-query count. Never drop C."""
    warnings = []
    kept = list(tiers)
    count = query_count
    while kept and count * len(kept) > remaining:
        drop = "B" if "B" in kept else ("A" if "A" in kept else None)
        if drop is None:
            break
        kept.remove(drop)
        warnings.append("search budget %d: dropped tier %s" % (remaining, drop))
    while count and count * max(1, len(kept)) > remaining:
        count -= 1
        warnings.append("search budget %d: dropped one query" % remaining)
    return count, kept, warnings


def broadened_query(queries):
    """First 3 words of the longest keyword list, minus language/topic.
    GitHub search needs every word to match, so 4-6 word queries can
    honestly find nothing; "" = nothing to broaden."""
    pq = max(queries, key=lambda q: len(tokenize(q.get("keywords") or "")))
    words = tokenize(pq.get("keywords") or "")
    if len(words) <= 3 and not (pq.get("language") or pq.get("topic")):
        return ""
    return " ".join(words[:3])[:60]


def maybe_fallback(queries, tiers, search_ok, repos, remaining):
    """One broadened retry when every planned search returned nothing.
    Returns (query, fallback_tiers, warnings); query "" = no retry."""
    if not search_ok or repos:
        return "", [], []
    fb = broadened_query(queries)
    if not fb:
        return "", [], []
    # shortcut: estimates one request per planned search; retried 403s can
    # leave the real budget lower, so this guard is a hint, not a guarantee
    spare = (remaining if remaining is not None else DEFAULTS["search_limit_unauth"]) - len(queries) * len(tiers)
    if spare < 1:
        return "", [], ["search budget %d left: broadened fallback skipped" % spare]
    count, fb_tiers, warns = fit_budget(1, tiers, spare)
    if count == 0:
        return "", [], ["search budget %d left: broadened fallback skipped" % spare]
    return fb, fb_tiers, warns


def final_exit(selected, search_ok, budget_zero, warnings):
    """SKILL.md contract: a search that ran and found nothing is exit 0 (BUILD).
    Exit 4 only when no search succeeded; a budget that shrank the plan to
    nothing is rate limiting (3), never a network failure."""
    partial = any("budget" in w or "failed" in w or "bad JSON" in w for w in warnings)
    if selected or search_ok:
        return EXIT_RATE if partial else EXIT_OK
    if budget_zero:
        return EXIT_RATE
    return EXIT_NETWORK


# ---------------------------------------------------------------- pipeline

def load_plan(source):
    """Plan bytes -> dict. PowerShell 5.1 pipes ('|') and redirects ('>') send
    UTF-16 LE with a BOM, and 'Set-Content -Encoding utf8' adds a UTF-8 BOM;
    both are detected and decoded, everything else behaves as before."""
    if source in ("-", None, ""):
        data = sys.stdin.buffer.read()
        fallback = getattr(sys.stdin, "encoding", None) or "utf-8"
    else:
        with open(source, "rb") as fh:
            data = fh.read()
        fallback = "utf-8"
    if data.startswith(b"\xef\xbb\xbf"):
        text = data.decode("utf-8-sig")
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        text = data.decode(fallback)
    try:
        plan = json.loads(text)
    except ValueError as exc:
        raise ValueError("plan is not valid JSON: %s" % exc)
    if not isinstance(plan, dict):
        raise ValueError("plan must be a JSON object")
    return plan


def plan_queries(plan, max_queries):
    out = []
    for item in (plan.get("queries") or [])[:max_queries]:
        if isinstance(item, str):
            out.append({"keywords": item})
        elif isinstance(item, dict):
            kw = sanitize(item.get("keywords") or "", 200).strip()
            if kw:
                out.append({"keywords": kw, "language": item.get("language"), "topic": item.get("topic")})
    return out


def _sleep_backoff(headers, attempt):
    wait = min(DEFAULTS["max_backoff"], float(headers.get("retry-after") or 0) or (2 ** attempt))
    wait += random.uniform(0, 0.4)
    time.sleep(wait)


def fetch(url, transport, cache, ttl, accept=JSON_ACCEPT, retries=DEFAULTS["retries"]):
    cached = cache.get(url, ttl)
    if cached is not None:
        cache.hits += 1
        return Result(200, {}, cached), True
    res = transport.get(url, accept)
    attempt = 0
    while res.status in (403, 429) and attempt < retries:
        _sleep_backoff(res.headers, attempt)
        attempt += 1
        res = transport.get(url, accept)
    if res.status == 200:
        cache.put(url, res.body)
    return res, False


def collect(queries, tiers, transport, cache, now, d=DEFAULTS):
    """One page per (query, tier). Returns repos, per-request records, warnings."""
    jobs = []
    for qi, pq in enumerate(queries):
        for tier in tiers:
            q = build_query(pq, tier, now, d)
            if q:
                jobs.append((qi, tier, q, search_url(q, d["per_page"])))

    warnings, raw_items, search_ok = [], [], False

    def run(job):
        qi, tier, q, url = job
        res, hit = fetch(url, transport, cache, d["cache_ttl_search"])
        if res.status != 200:
            return job, None, "query %d tier %s failed (%s)" % (qi, tier, res.status or (res.error or "error")[:60])
        try:
            payload = json.loads(res.body or "{}")
        except ValueError:
            return job, None, "query %d tier %s: bad JSON" % (qi, tier)
        return job, payload.get("items") or [], None

    with ThreadPoolExecutor(max_workers=d["workers"]) as pool:
        for job, items, err in pool.map(run, jobs):
            if err:
                warnings.append(redact(err))
                continue
            search_ok = True
            qi, tier, q, _ = job
            for raw in items:
                raw_items.append((tokenize(queries[qi]["keywords"]) or tokenize(q), tier, raw))

    repos = {}
    for keywords, tier, raw in raw_items:
        rep = normalise_repo(raw)
        if not rep or not passes_filters(rep):
            continue
        key = rep["full_name"]
        if key in repos:
            rep = repos[key]
        else:
            rep["tier"] = tier
            rep["_kw"] = []
            repos[key] = rep
        for kw in keywords:
            if kw not in rep["_kw"]:
                rep["_kw"].append(kw)
    return list(repos.values()), warnings, search_ok


def enrich_readmes(repos, transport, cache, d=DEFAULTS):
    """README for the top candidates only. Text is data, nothing else."""
    top = repos[: d["readme_top"]]

    def run(rep):
        url = readme_url(rep["full_name"])
        res, _ = fetch(url, transport, cache, d["cache_ttl_readme"], accept=README_RAW)
        if res.status != 200:
            return None
        return rep["full_name"], res.body[: d["readme_bytes"]]

    with ThreadPoolExecutor(max_workers=d["workers"]) as pool:
        for out in pool.map(run, top):
            if not out:
                continue
            name, body = out
            for rep in repos:
                if rep["full_name"] == name:
                    rep["rm"] = readme_summary(body)
                    break
    return repos


def build_output(intent, cands, meta, max_chars=DEFAULTS["output_max_chars"]):
    def render(items, meta_extra):
        payload = {"intent": sanitize(intent, 200), "cands": items, "meta": dict(meta, **meta_extra)}
        # ensure_ascii=True: the output stays pure ASCII, so a console with any
        # code page can print it without mangling or crashing.
        return payload, json.dumps(payload, separators=(",", ":"), sort_keys=True)

    items = [dict(c) for c in cands]
    payload, text = render(items, {"truncated": False})
    if len(text) <= max_chars:
        return payload, text, False

    order = sorted(range(len(items)), key=lambda i: items[i].get("score", 0))
    for strip_field in ("rm", "t", "d"):
        for i in order:
            if len(text) <= max_chars:
                break
            if strip_field == "rm" and items[i].get("rm") is not None:
                items[i].pop("rm", None)
            elif strip_field == "t" and items[i].get("t"):
                items[i].pop("t", None)
            elif strip_field == "d" and items[i].get("d"):
                items[i].pop("d", None)
            payload, text = render(items, {"truncated": True})
        if len(text) <= max_chars:
            break
    while len(text) > max_chars and items:
        items.pop(order[0] if order and order[0] < len(items) else -1)
        order = sorted(range(len(items)), key=lambda i: items[i].get("score", 0))
        payload, text = render(items, {"truncated": True})
    return payload, text, True


def to_candidate(rep):
    cand = {
        "r": rep["full_name"],
        "s": rep["stars"],
        "l": rep["language"],
        "p": rep["pushed_at"],
        "lic": rep["license"],
        "t": rep["topics"],
        "d": rep["description"],
        "u": rep["html_url"],
        "tier": "A" if rep["stars"] >= DEFAULTS["tier_a_min"] else ("B" if rep["stars"] >= 1 else "C"),
        "sc": rep.get("score", 0.0),
    }
    if rep.get("rm"):
        cand["rm"] = rep["rm"]
    return cand


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="scout.py", description="Search GitHub for repositories that already solve a need.")
    ap.add_argument("--plan", help="plan JSON file, or '-' for stdin (default stdin)")
    ap.add_argument("--depth", choices=("quick", "deep"), default="quick")
    ap.add_argument("--offline", action="store_true", help="read tests/fixtures instead of the network")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--max-chars", type=int, default=DEFAULTS["output_max_chars"])
    ap.add_argument("--version", action="version", version="repo-scout %s" % VERSION)
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError, OSError):
        pass
    started = time.time()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        plan = load_plan(args.plan)
    except (ValueError, OSError) as exc:
        sys.stderr.write(redact(str(exc)) + "\n")
        return EXIT_BAD_INPUT

    intent = sanitize(plan.get("intent") or "", 200)
    max_q = DEFAULTS["quick_queries"] if args.depth == "quick" else DEFAULTS["deep_queries"]
    queries = plan_queries(plan, max_q)
    if not queries:
        sys.stderr.write("bad input: plan has no usable queries\n")
        return EXIT_BAD_INPUT
    must = [k.lower() for k in (plan.get("must") or []) if isinstance(k, str)][:6]
    avoid = [k.lower() for k in (plan.get("avoid") or []) if isinstance(k, str)][:6]

    # offline mode must never read or write the real cache: synthetic fixture
    # responses landing there could be served to a later live run
    cache = Cache(enabled=not (args.no_cache or args.offline))
    warnings = []
    tiers = ["A", "B", "C"]
    # frozen clock offline: fixture keys in tests/fixtures/offline.json embed
    # the pushed:> window dates, so --offline must always build the same ones
    now = (datetime(2026, 11, 19, tzinfo=timezone.utc) if args.offline
           else datetime.now(timezone.utc))
    budget_zero = False

    if args.offline:
        fixture = os.path.join(root, "tests", "fixtures", "offline.json")
        if not os.path.isfile(fixture):
            # exit 2 = caller/usage error, like argparse's own: --offline is a
            # development/test-only flag, so missing fixtures is not a search
            # outcome (0/3/4 would report a search that never ran)
            sys.stderr.write("--offline: tests/fixtures/offline.json not found; the flag is for development and tests only\n")
            return EXIT_BAD_INPUT
        transport = OfflineTransport(fixture)
        remaining = 999
    else:
        transport = Transport()
        remaining = probe_search_budget(transport)
        if transport.requests and remaining is None:
            warnings.append("rate probe failed; assuming anonymous budget")
        budget = remaining if remaining is not None else DEFAULTS["search_limit_unauth"]
        count, tiers, budget_warnings = fit_budget(len(queries), tiers, budget)
        warnings.extend(budget_warnings)
        budget_zero = bool(queries) and count == 0
        queries = queries[:count]

    repos, collect_warnings, search_ok = collect(queries, tiers, transport, cache, now)
    warnings.extend(collect_warnings)

    fb_query, fb_tiers, fb_warnings = maybe_fallback(queries, tiers, search_ok, repos, remaining)
    warnings.extend(fb_warnings)
    if fb_query:
        # every planned query came back empty; results below are broadened,
        # and meta.fb says so, so the answer can caveat them honestly
        fb_repos, fb_collect_warnings, _ = collect(
            [{"keywords": fb_query}], fb_tiers, transport, cache, now)
        warnings.extend(fb_collect_warnings)
        if fb_repos:
            repos = fb_repos

    for rep in repos:
        blob = (rep["full_name"] + " " + rep["description"] + " " + " ".join(rep["topics"])).lower()
        if any(a and a in blob for a in avoid):
            rep["_drop"] = True
    repos = [r for r in repos if not r.get("_drop")]

    for rep in repos:
        rep["score"] = score_repo(rep, rep.get("_kw") or [], must, now)

    selected = apply_low_star_quota(repos, DEFAULTS["readme_top"])
    selected = enrich_readmes(selected, transport, cache)
    selected = apply_low_star_quota(selected, DEFAULTS["max_candidates"])

    meta = {
        "q": len(queries),
        "req": transport.requests,
        "rr": remaining if remaining is not None else -1,
        "ch": cache.hits,
        "ms": int((time.time() - started) * 1000),
        "depth": args.depth,
        "auth": transport.mode,
        "tiers": "".join(tiers),
        "w": [redact(w) for w in warnings][:8],
    }
    if fb_query:
        meta["fb"] = fb_query
    _, text, _ = build_output(intent, [to_candidate(r) for r in selected], meta, args.max_chars)
    sys.stdout.write(redact(text) + "\n")

    return final_exit(selected, search_ok, budget_zero, warnings)


if __name__ == "__main__":
    sys.exit(main())
