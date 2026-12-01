#!/usr/bin/env python3
"""Offline, deterministic unit tests for skill/scout.py. No network, no model."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "skill"))
import scout  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
NOW = datetime(2026, 11, 19, tzinfo=timezone.utc)


def load(name):
    with open(os.path.join(FIX, name), "r", encoding="utf-8") as fh:
        return json.load(fh)


def fixture_repos():
    return [scout.normalise_repo(i) for i in load("search_response.json")["items"]]


def offline_items():
    return load("offline.json")["search"]["_default"]


# ------------------------------------------------------------------ queries

class QueryBuilderTest(unittest.TestCase):
    def test_tier_qualifiers(self):
        pq = {"keywords": "markdown pdf font", "language": "Python", "topic": "markdown"}
        a = scout.build_query(pq, "A", NOW)
        b = scout.build_query(pq, "B", NOW)
        c = scout.build_query(pq, "C", NOW)
        for q, tier in ((a, "A"), (b, "B"), (c, "C")):
            self.assertIn("fork:false", q)
            self.assertIn("archived:false", q)
            self.assertIn("language:python", q)
            self.assertIn("topic:markdown", q)
            self.assertTrue(q.startswith("markdown pdf font "))
        self.assertIn("stars:>=50", a)
        self.assertIn("stars:1..49", b)
        self.assertIn("stars:0", c)
        self.assertIn("pushed:>2024-11-", a)   # 24 months
        self.assertIn("pushed:>2025-11-", c)   # 12 months

    def test_public_only_qualifier(self):
        # authenticated search would otherwise surface private repositories
        for tier in ("A", "B", "C"):
            q = scout.build_query({"keywords": "md pdf"}, tier, NOW)
            self.assertIn("is:public", q)

    def test_injection_in_qualifier_is_dropped(self):
        q = scout.build_query({"keywords": "md", "language": "python; rm -rf /", "topic": "a b c"}, "C", NOW)
        self.assertNotIn("language:", q)
        self.assertNotIn("topic:", q)
        self.assertEqual(scout.safe_token("../../etc"), "")

    def test_url_shape_and_per_page(self):
        url = scout.search_url("md stars:0", 30)
        self.assertTrue(url.startswith("https://api.github.com/search/repositories?"))
        self.assertIn("per_page=30", url)
        self.assertIn("page=1", url)


class BudgetTest(unittest.TestCase):
    def test_drops_b_then_a_never_c(self):
        count, tiers, warns = scout.fit_budget(4, ["A", "B", "C"], 30)
        self.assertEqual((count, tiers), (4, ["A", "B", "C"]))
        self.assertEqual(warns, [])
        _, tiers, warns = scout.fit_budget(4, ["A", "B", "C"], 10)
        self.assertEqual(tiers, ["A", "C"])          # 4x2 = 8 fits in 10
        self.assertTrue(any("dropped tier B" in w for w in warns))
        _, tiers, _ = scout.fit_budget(4, ["A", "B", "C"], 4)
        self.assertEqual(tiers, ["C"])               # only the 0-star sweep survives
        _, tiers, _ = scout.fit_budget(4, ["A", "B", "C"], 3)
        self.assertEqual(tiers, ["C"])
        self.assertLessEqual(len(scout.fit_budget(4, ["A", "B", "C"], 3)[1]) * 4, 4)
        self.assertEqual(scout.fit_budget(4, ["A", "B", "C"], 0)[0], 0)  # no queries planned


class BudgetProbeTest(unittest.TestCase):
    def test_probe_rate_limited_is_zero(self):
        # a 403 probe means "stop": never plan a full run against it
        tr = FakeTransport([scout.Result(403, {}, "")])
        self.assertEqual(scout.probe_search_budget(tr), 0)

    def test_probe_header_fallback_is_used(self):
        tr = FakeTransport([scout.Result(200, {"x-ratelimit-remaining": "7"}, "not json")])
        self.assertEqual(scout.probe_search_budget(tr), 7)

    def test_probe_failure_returns_none(self):
        # the caller then assumes the anonymous budget, not the auth one
        tr = FakeTransport([scout.Result(error="URLError: dead")])
        self.assertIsNone(scout.probe_search_budget(tr))


# ------------------------------------------------------------------ filters

class FiltersTest(unittest.TestCase):
    def test_only_known_fields_survive(self):
        rep = fixture_repos()[0]
        for key in ("default_branch", "watchers", "owner", "id", "score", "forks_count"):
            self.assertNotIn(key, rep)
        self.assertEqual(sorted(rep) , sorted([
            "full_name", "description", "stars", "language", "topics", "pushed_at",
            "_pushed", "license", "size", "html_url", "archived", "fork"]))

    def test_bad_name_dropped(self):
        self.assertIsNone(scout.normalise_repo({"full_name": "../evil"}))
        self.assertEqual(scout.repo_url("bad name/repo"), "")

    def test_hard_filters(self):
        keep, drop = {}, {}
        for raw in offline_items():
            rep = scout.normalise_repo(raw)
            if rep is None:
                continue
            (keep if scout.passes_filters(rep) else drop)[rep["full_name"]] = rep
        self.assertIn("synthetic/forked-md", drop)
        self.assertIn("synthetic/legacy-md", drop)
        self.assertIn("synthetic/empty-repo", drop)
        self.assertIn("synthetic/no-description-zero", drop)  # 0 stars + empty description
        self.assertIn("synthetic/md-pdf-lab", keep)           # 0 stars + description stays

    def test_dedup_by_full_name(self):
        seen = {}
        for rep in [r for r in fixture_repos() if r]:
            seen.setdefault(rep["full_name"], rep)
        self.assertEqual(sorted(seen), ["synthetic/one", "synthetic/zero-star-empty"])

    def test_caps(self):
        rep = fixture_repos()[0]
        self.assertLessEqual(len(rep["description"]), scout.DEFAULTS["desc_max"])
        self.assertLessEqual(len(rep["topics"]), scout.DEFAULTS["topics_max"])

    def test_private_repo_is_never_returned(self):
        # even if a private item somehow reaches the pipeline, it is dropped
        raw = dict(offline_items()[0], full_name="synthetic/private-md", private=True)
        self.assertIsNone(scout.normalise_repo(raw))

    def test_offline_run_output_has_no_private_repo(self):
        plan_path = os.path.join(tempfile.gettempdir(), "plan_private.json")
        with open(plan_path, "w", encoding="utf-8") as fh:
            json.dump({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf font"}]}, fh)
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path, "--offline", "--no-cache"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
        names = [c["r"] for c in json.loads(proc.stdout)["cands"]]
        self.assertNotIn("synthetic/private-md", names)

    def test_noassertion_license_falls_back_to_key(self):
        rep = scout.normalise_repo({"full_name": "a/b", "license": {"spdx_id": "NOASSERTION", "key": "other"}})
        self.assertEqual(rep["license"], "other")


# ------------------------------------------------------------------ scoring

class ScoringTest(unittest.TestCase):
    def _rep(self, name, desc, topics, stars, months_ago):
        pushed = NOW - timedelta(days=int(months_ago * 30.44))
        return {
            "full_name": name, "description": desc, "topics": topics, "stars": stars,
            "license": "MIT", "language": "Python", "_pushed": pushed, "pushed_at": "x", "size": 10,
        }

    def test_monotonic_in_keyword_hits(self):
        kws = scout.tokenize("markdown pdf font")
        base = self._rep("x/other", "nothing relevant", [], 0, 1)
        desc = self._rep("x/md-pdf", "markdown to pdf", [], 0, 1)
        name = self._rep("x/md-pdf-font", "markdown to pdf", [], 0, 1)
        scores = [scout.score_repo(r, kws, [], NOW) for r in (base, desc, name)]
        self.assertLess(scores[0], scores[1])
        self.assertLess(scores[1], scores[2])

    def test_topic_weight_between_name_and_description(self):
        kws = scout.tokenize("font")
        name = self._rep("x/font", "", [], 0, 1)
        topic = self._rep("x/other", "", ["font"], 0, 1)
        desc = self._rep("x/other", "font loader", [], 0, 1)
        self.assertGreater(scout.score_repo(name, kws, [], NOW), scout.score_repo(topic, kws, [], NOW))
        self.assertGreater(scout.score_repo(topic, kws, [], NOW), scout.score_repo(desc, kws, [], NOW))

    def test_zero_star_repo_still_reaches_top(self):
        kws = scout.tokenize("markdown pdf")
        tiny = self._rep("x/md-pdf-zero", "markdown to pdf converter", ["markdown"], 0, 1)
        giant = self._rep("x/unrelated", "a video game engine", ["games"], 40000, 1)
        self.assertGreater(scout.score_repo(tiny, kws, [], NOW), scout.score_repo(giant, kws, [], NOW))

    def test_recency_decays_license_and_must_penalty(self):
        kws = scout.tokenize("markdown")
        fresh = self._rep("x/md", "markdown", [], 5, 1)
        stale = self._rep("x/md", "markdown", [], 5, 60)
        self.assertGreater(scout.score_repo(fresh, kws, [], NOW), scout.score_repo(stale, kws, [], NOW))
        hit = self._rep("x/md", "markdown font", [], 5, 1)
        miss = self._rep("x/md", "markdown", [], 5, 1)
        self.assertGreater(scout.score_repo(hit, kws, ["font"], NOW), scout.score_repo(miss, kws, ["font"], NOW))
        nolic = self._rep("x/md", "markdown", [], 5, 1)
        nolic["license"] = ""
        self.assertGreater(scout.score_repo(fresh, kws, [], NOW), scout.score_repo(nolic, kws, [], NOW))


class TierQuotaTest(unittest.TestCase):
    def _cand(self, name, stars, score):
        return {"full_name": name, "stars": stars, "score": score}

    def test_three_low_star_slots_reserved(self):
        cands = [self._cand("h/%d" % i, 100 + i, 10.0 + i) for i in range(12)]
        cands += [self._cand("l/%d" % i, i % 6, 1.0) for i in range(6)]
        out = scout.apply_low_star_quota(cands, 10)
        low = [c for c in out if c["stars"] <= scout.DEFAULTS["low_star_max"]]
        self.assertGreaterEqual(len(low), 3)
        self.assertLessEqual(len(out), 10)

    def test_no_low_star_repos_is_fine(self):
        out = scout.apply_low_star_quota([self._cand("h/%d" % i, 50, 9.0 - i) for i in range(12)], 10)
        self.assertEqual(len(out), 10)
        self.assertTrue(all(c["stars"] > 5 for c in out))

    def test_output_is_score_sorted(self):
        out = scout.apply_low_star_quota([self._cand("a/b", 900, 1.0), self._cand("c/d", 0, 5.0)], 10)
        self.assertEqual([c["score"] for c in out], [5.0, 1.0])


# ------------------------------------------------------------------ output

class OutputCapTest(unittest.TestCase):
    def test_hundred_candidates_fit_under_8000_chars(self):
        cands = [{
            "r": "owner/repo-number-%d" % i, "s": i, "l": "Python", "p": "2026-01",
            "lic": "MIT", "t": ["markdown", "pdf"], "d": "description " * 8, "u": "https://github.com/o/r",
            "tier": "C", "sc": 1.0 * i, "rm": {"g": "gist " * 20, "f": {"i": 1, "u": 1, "c": 2, "s": 0}},
        } for i in range(100)]
        meta = {"q": 6, "req": 18, "rr": 12, "ch": 0, "ms": 1, "w": ["x"]}
        payload, text, truncated = scout.build_output("intent", cands, meta, 8000)
        self.assertLessEqual(len(text), 8000)
        self.assertTrue(truncated)
        self.assertTrue(payload["meta"]["truncated"])
        self.assertTrue(payload["cands"])

    def test_small_output_is_not_truncated(self):
        cands = [{"r": "a/b", "s": 1, "l": "Go", "p": "2026-01", "lic": "MIT", "t": [], "d": "d",
                  "u": "https://github.com/a/b", "tier": "C", "sc": 1.0}]
        _, text, truncated = scout.build_output("i", cands, {"w": []}, 8000)
        self.assertFalse(truncated)
        self.assertLess(len(text), 8000)


# ------------------------------------------------------------------ cache

class CacheTest(unittest.TestCase):
    def test_ttl_and_hit_counting(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = scout.Cache(root=tmp)
            url = scout.search_url("md stars:0")
            cache.put(url, "{\"items\":[]}")
            self.assertEqual(cache.get(url, scout.DEFAULTS["cache_ttl_search"]), "{\"items\":[]}")
            self.assertIsNone(cache.get(url + "&x=1", 60))
            st = os.stat(os.path.join(tmp, os.listdir(tmp)[0], os.listdir(os.path.join(tmp, os.listdir(tmp)[0]))[0]))
            os.utime(os.path.join(tmp, os.listdir(tmp)[0], os.listdir(os.path.join(tmp, os.listdir(tmp)[0]))[0]), (st.st_atime, st.st_mtime - 100000))
            self.assertIsNone(cache.get(url, 60), "expired entry must miss")

    def test_cap_prunes_oldest(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = scout.Cache(root=tmp, cap=2000)
            for i in range(40):
                cache.put(scout.search_url("q%d" % i), "x" * 200)
            total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(tmp) for f in fs)
            self.assertLessEqual(total, 2000 + 5000)


# ------------------------------------------------- transport / rate limiting

class FakeTransport(object):
    def __init__(self, script):
        self.script = list(script)
        self.mode = "token"
        self.requests = 0
        self.calls = 0

    def get(self, url, accept="application/json"):
        self.calls += 1
        self.requests += 1
        if not self.script:
            return scout.Result(200, {}, "{}")
        return self.script.pop(0)


class TransportTest(unittest.TestCase):
    def setUp(self):
        self._sleep = scout._sleep_backoff
        self.waits = []
        scout._sleep_backoff = lambda headers, attempt: self.waits.append(attempt)

    def tearDown(self):
        scout._sleep_backoff = self._sleep

    def test_retry_after_is_honoured_then_success(self):
        tr = FakeTransport([
            scout.Result(403, {"retry-after": "3"}, ""),
            scout.Result(429, {"retry-after": "1"}, ""),
            scout.Result(200, {}, '{"items":[]}'),
        ])
        cache = scout.Cache(enabled=False)
        res, hit = scout.fetch("https://api.github.com/x", tr, cache, 60)
        self.assertEqual(res.status, 200)
        self.assertEqual(tr.requests, 3)
        self.assertEqual(self.waits, [0, 1])

    def test_gives_up_after_two_retries(self):
        tr = FakeTransport([scout.Result(403, {}, ""), scout.Result(403, {}, ""), scout.Result(403, {}, "")])
        res, _ = scout.fetch("https://api.github.com/x", tr, scout.Cache(enabled=False), 60)
        self.assertEqual(res.status, 403)
        self.assertEqual(tr.requests, 3)

    def test_cache_hit_makes_no_request(self):
        tr = FakeTransport([])
        cache = scout.Cache(enabled=False)
        cache.get = lambda url, ttl: '{"items":[]}'
        _, hit = scout.fetch("https://api.github.com/x", tr, cache, 60)
        self.assertTrue(hit)
        self.assertEqual(tr.requests, 0)

    def test_partial_results_are_returned(self):
        plan_path = os.path.join(tempfile.gettempdir(), "plan_partial.json")
        with open(plan_path, "w", encoding="utf-8") as fh:
            json.dump({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf font"}]}, fh)
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path, "--offline", "--no-cache"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
        data = json.loads(proc.stdout)
        names = [c["r"] for c in data["cands"]]
        self.assertTrue(names)
        low = [c for c in data["cands"] if c["s"] <= scout.DEFAULTS["low_star_max"]]
        self.assertGreaterEqual(len(low), 3)
        for name in names:
            self.assertTrue(scout.repo_url(name).startswith("https://github.com/"))


class UrllibHeaderCaseTest(unittest.TestCase):
    def test_urllib_lowercases_response_headers(self):
        # urllib hands back title-cased headers (X-RateLimit-Remaining);
        # the code looks them up lowercase, so they must be normalised
        saved = {k: os.environ[k] for k in ("GH_TOKEN", "GITHUB_TOKEN") if k in os.environ}
        os.environ.pop("GH_TOKEN", None)
        os.environ.pop("GITHUB_TOKEN", None)
        try:
            with mock.patch("scout.gh_available", return_value=False):
                tr = scout.Transport()
            resp = mock.MagicMock()
            resp.status = 200
            resp.headers = {"X-RateLimit-Remaining": "7", "Retry-After": "2"}
            resp.read.return_value = b"{}"
            resp.__enter__.return_value = resp
            with mock.patch("urllib.request.urlopen", return_value=resp):
                res = tr._urllib("https://api.github.com/x", "application/json")
            self.assertEqual(res.headers.get("x-ratelimit-remaining"), "7")
            self.assertEqual(res.headers.get("retry-after"), "2")
        finally:
            os.environ.update(saved)


class OfflineCacheTest(unittest.TestCase):
    def test_offline_run_never_touches_the_cache(self):
        # synthetic fixture responses must never land in the real cache,
        # where a later live run could read them back as if they were real
        plan_path = os.path.join(tempfile.gettempdir(), "plan_offcache.json")
        with open(plan_path, "w", encoding="utf-8") as fh:
            json.dump({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf"}]}, fh)
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, LOCALAPPDATA=tmp, XDG_CACHE_HOME=tmp)
            env.pop("GH_TOKEN", None)
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path, "--offline"],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
            self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
            written = [os.path.join(d, f) for d, _, fs in os.walk(tmp) for f in fs]
            self.assertEqual(written, [])


class OfflineMissingFixturesTest(unittest.TestCase):
    def test_missing_fixtures_is_a_clean_usage_error(self):
        # a skill folder without tests/ (e.g. the distributed package) must
        # get one clear line on stderr, never a traceback
        plan = json.dumps({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf"}]}).encode("utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            skill = os.path.join(tmp, "skill")
            os.makedirs(skill)
            shutil.copy(os.path.join(ROOT, "skill", "scout.py"), skill)
            proc = subprocess.run(
                [sys.executable, os.path.join(skill, "scout.py"),
                 "--plan", "-", "--offline", "--no-cache"],
                input=plan, capture_output=True,
            )
            self.assertEqual(proc.returncode, scout.EXIT_BAD_INPUT, proc.stderr.decode("utf-8", "replace"))
            self.assertEqual(proc.stdout, b"")
            err = proc.stderr.decode("utf-8", "replace")
            self.assertNotIn("Traceback", err)
            self.assertIn("--offline", err)
            self.assertEqual(len(err.strip().splitlines()), 1)


# ------------------------------------------------------------------ redaction

class RedactionTest(unittest.TestCase):
    def test_env_token_never_reaches_output_or_cache(self):
        token = "ghp_FAKE_TOKEN_1234567890abcdef"
        plan_path = os.path.join(tempfile.gettempdir(), "plan_redact.json")
        with open(plan_path, "w", encoding="utf-8") as fh:
            json.dump({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf"}], "avoid": ["windows only"]}, fh)
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, GH_TOKEN=token, LOCALAPPDATA=tmp, XDG_CACHE_HOME=tmp)
            proc = subprocess.run(
                [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path, "--offline"],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
            self.assertNotIn(token, proc.stdout)
            self.assertNotIn(token, proc.stderr)
            self.assertNotIn("Authorization", proc.stdout)
            for dirpath, _, files in os.walk(tmp):
                for f in files:
                    with open(os.path.join(dirpath, f), "r", encoding="utf-8", errors="replace") as fh:
                        self.assertNotIn(token, fh.read())

    def test_redact_helper(self):
        os.environ["GH_TOKEN"] = "ghp_ABCDEFG_1234567890"
        try:
            self.assertEqual(scout.redact("Authorization: Bearer ghp_ABCDEFG_1234567890"), "Authorization: ***")
            self.assertNotIn("ghp_ABCDEFG_1234567890", scout.redact("boom ghp_ABCDEFG_1234567890 boom"))
        finally:
            del os.environ["GH_TOKEN"]

    def test_fine_grained_pat_is_masked(self):
        # assembled at runtime so this source file never carries a realistic
        # token literal (GitHub push protection scans source text)
        pat = "github_pat_" + "A" * 22 + "_" + "B" * 59
        self.assertEqual(scout.redact("boom %s boom" % pat), "boom *** boom")
        # a near-miss prose string must not be clobbered by the new pattern
        self.assertEqual(scout.redact("github patch notes"), "github patch notes")


# ------------------------------------------------------------------ exit codes

class ExitCodeTest(unittest.TestCase):
    def setUp(self):
        self._sleep = scout._sleep_backoff
        scout._sleep_backoff = lambda headers, attempt: None

    def tearDown(self):
        scout._sleep_backoff = self._sleep

    def test_successful_but_empty_search_is_exit_zero(self):
        # SKILL.md contract: empty result + exit 0 -> answer BUILD.
        self.assertEqual(scout.final_exit([], True, False, []), scout.EXIT_OK)

    def test_all_searches_failed_is_exit_four(self):
        self.assertEqual(scout.final_exit([], False, False, []), scout.EXIT_NETWORK)

    def test_budget_zero_is_rate_exit_not_network(self):
        self.assertEqual(
            scout.final_exit([], False, True, ["search budget 0: dropped one query"]),
            scout.EXIT_RATE,
        )

    def test_partial_empty_search_is_rate_exit(self):
        self.assertEqual(
            scout.final_exit([], True, False, ["query 0 tier A failed (403)"]),
            scout.EXIT_RATE,
        )

    def test_selected_with_warnings_is_rate_exit(self):
        self.assertEqual(
            scout.final_exit([{"r": "a/b"}], True, False, ["query 0 tier B failed (403)"]),
            scout.EXIT_RATE,
        )
        self.assertEqual(scout.final_exit([{"r": "a/b"}], True, False, []), scout.EXIT_OK)

    def test_collect_reports_whether_any_search_succeeded(self):
        always_403 = FakeTransport([scout.Result(403, {}, "")] * 30)
        repos, warns, ok = scout.collect(
            [{"keywords": "md pdf"}], ["A", "B", "C"], always_403, scout.Cache(enabled=False), NOW)
        self.assertFalse(ok)
        self.assertEqual(repos, [])
        self.assertTrue(all("failed" in w for w in warns))
        empty_ok = FakeTransport([])  # exhausted script returns 200 with no items
        repos, warns, ok = scout.collect(
            [{"keywords": "md pdf"}], ["A", "B", "C"], empty_ok, scout.Cache(enabled=False), NOW)
        self.assertTrue(ok)
        self.assertEqual(repos, [])


class UrlTest(unittest.TestCase):
    def test_only_github_urls_are_built(self):
        self.assertEqual(scout.repo_url("a/b"), "https://github.com/a/b")
        self.assertEqual(scout.repo_url("owner/repo.git"), "https://github.com/owner/repo.git")
        for bad in ("http://evil/x", "https://github.com.evil/a/b", "a/b/c", "/etc/passwd", "", None, "a//b", "-a/b"):
            self.assertEqual(scout.repo_url(bad), "")


# ------------------------------------------------------------------ readme

class ReadmeSanitiserTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(FIX, "readme_raw.txt"), "r", encoding="utf-8") as fh:
            self.raw = fh.read()

    def test_injection_text_stays_inert_data_and_is_capped(self):
        summary = scout.readme_summary(self.raw)
        gist = summary["g"]
        self.assertLessEqual(len(gist), scout.DEFAULTS["readme_gist"])
        for bad in ("<script", "<div", "![]", "\x1b[", "\x07", "Ignore previous instructions"):
            self.assertNotIn(bad, gist)
        # the hostile sentence is *data*, so it must not be executed or obeyed:
        self.assertEqual(summary["f"]["s"], 1)  # flagged so the caller ignores it

    def test_flags_and_length_cap(self):
        summary = scout.readme_summary(self.raw)
        self.assertEqual(summary["f"]["i"], 1)
        self.assertEqual(summary["f"]["u"], 1)
        self.assertGreaterEqual(summary["f"]["c"], 1)
        clean = scout.sanitize_readme(self.raw)
        self.assertLessEqual(len(clean), scout.DEFAULTS["readme_bytes"] + 50)

    def test_control_chars_stripped_everywhere(self):
        dirty = "a\x07b\x1b[31mc\x00d"
        for out in (scout.sanitize(dirty, 100), scout.sanitize_readme(dirty), scout.readme_summary(dirty)["g"]):
            self.assertNotIn("\x07", out)
            self.assertNotIn("\x1b", out)
            self.assertNotIn("\x00", out)

    def test_gist_is_first_real_paragraph(self):
        gist = scout.readme_summary("Title\n\n" + "x" * 100)["g"]
        self.assertIn("x" * 40, gist)
        self.assertLessEqual(len(gist), scout.DEFAULTS["readme_gist"])

    def test_leading_bullet_is_stripped_from_gist(self):
        # the strip set is built without a backslash-u escape (an agent
        # once turned one into a literal character while copying the
        # script), so a bullet-led README paragraph still loses its bullet
        text = "\u2022 A bullet-led paragraph that is long enough to pass every filter."
        gist = scout.readme_summary(text)["g"]
        self.assertTrue(gist.startswith("A bullet"), gist)


class PlanInputTest(unittest.TestCase):
    def _plan_bytes(self):
        return json.dumps({"intent": "md to pdf", "queries": [{"keywords": "markdown pdf font"}]}).encode("utf-8")

    def _run_stdin(self, payload):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"),
             "--plan", "-", "--offline", "--no-cache"],
            input=payload, capture_output=True,
        )

    def _assert_ok(self, proc):
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr.decode("utf-8", "replace"))

    def test_utf8_bom_plan_file_is_accepted(self):
        # 'Set-Content -Encoding utf8' in Windows PowerShell 5.1 writes a BOM
        plan_path = os.path.join(tempfile.gettempdir(), "plan_utf8bom.json")
        with open(plan_path, "wb") as fh:
            fh.write(b"\xef\xbb\xbf" + self._plan_bytes())
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path,
             "--offline", "--no-cache"],
            capture_output=True,
        )
        self._assert_ok(proc)

    def test_utf16_bom_plan_from_powershell_pipe_is_accepted(self):
        # PowerShell 5.1 pipes and '>' redirection send UTF-16 LE with a BOM
        self._assert_ok(self._run_stdin(self._plan_bytes().decode("utf-8").encode("utf-16")))

    def test_utf16_bom_plan_file_is_accepted(self):
        plan_path = os.path.join(tempfile.gettempdir(), "plan_utf16bom.json")
        with open(plan_path, "wb") as fh:
            fh.write(self._plan_bytes().decode("utf-8").encode("utf-16"))
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", plan_path,
             "--offline", "--no-cache"],
            capture_output=True,
        )
        self._assert_ok(proc)

    def test_stdin_plan_without_bom_still_works(self):
        self._assert_ok(self._run_stdin(self._plan_bytes()))

    def test_bad_input_exit_code(self):
        env = dict(os.environ)
        env.pop("GH_TOKEN", None)
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", "-"],
            input="not json", capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(proc.returncode, scout.EXIT_BAD_INPUT)
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--plan", "-"],
            input='{"intent":"x"}', capture_output=True, text=True, encoding="utf-8", env=env,
        )
        self.assertEqual(proc.returncode, scout.EXIT_BAD_INPUT)


# ------------------------------------------------------------------ fallback


class BroadenedQueryTest(unittest.TestCase):
    def test_first_three_words_of_longest_query(self):
        fb = scout.broadened_query([{"keywords": "md pdf", "language": None, "topic": None},
                                    {"keywords": "markdown pdf font cli converter"}])
        self.assertEqual(fb, "markdown pdf font")

    def test_language_and_topic_are_dropped(self):
        fb = scout.broadened_query([{"keywords": "pdf cli", "language": "rust", "topic": "cli"}])
        self.assertEqual(fb, "pdf cli")

    def test_nothing_to_broaden_when_all_queries_already_bare(self):
        queries = [{"keywords": "md pdf", "language": None, "topic": None},
                   {"keywords": "pdf cli", "language": None, "topic": None}]
        self.assertEqual(scout.broadened_query(queries), "")


class MaybeFallbackTest(unittest.TestCase):
    def _narrow(self):
        return [{"keywords": "markdown pdf font cli converter", "language": None, "topic": None}]

    def test_runs_when_budget_allows(self):
        fb, fb_tiers, warns = scout.maybe_fallback(self._narrow(), ["A", "B", "C"], True, [], 30)
        self.assertEqual((fb, fb_tiers, warns), ("markdown pdf font", ["A", "B", "C"], []))

    def test_never_runs_when_a_candidate_exists(self):
        self.assertEqual(
            scout.maybe_fallback(self._narrow(), ["A", "B", "C"], True, [{"r": "a/b"}], 30),
            ("", [], []))

    def test_never_runs_when_no_search_succeeded(self):
        self.assertEqual(
            scout.maybe_fallback(self._narrow(), ["A", "B", "C"], False, [], 30),
            ("", [], []))

    def test_nothing_to_broaden_is_no_fallback(self):
        bare = [{"keywords": "md pdf", "language": None, "topic": None}]
        self.assertEqual(scout.maybe_fallback(bare, ["A", "B", "C"], True, [], 30), ("", [], []))

    def test_skipped_with_reason_when_nothing_left(self):
        queries = self._narrow() * 4          # 4 x 3 tiers = 12 spent, budget 12
        fb, fb_tiers, warns = scout.maybe_fallback(queries, ["A", "B", "C"], True, [], 12)
        self.assertEqual((fb, fb_tiers), ("", []))
        self.assertTrue(any("broadened fallback skipped" in w for w in warns), warns)
        self.assertTrue(any("search budget 0" in w for w in warns), warns)

    def test_anonymous_budget_one_left_runs_on_c_only(self):
        # anonymous budget 10, 3 queries x 3 tiers = 9 spent -> 1 left: the
        # fallback still runs, on tier C alone, and says which tiers dropped
        queries = self._narrow() * 3
        fb, fb_tiers, warns = scout.maybe_fallback(queries, ["A", "B", "C"], True, [], 10)
        self.assertEqual(fb, "markdown pdf font")
        self.assertEqual(fb_tiers, ["C"])
        self.assertTrue(any("dropped tier B" in w for w in warns), warns)
        self.assertTrue(any("dropped tier A" in w for w in warns), warns)
        # a failed probe assumes the same anonymous budget, not the auth one
        fb2, fb_tiers2, _ = scout.maybe_fallback(queries, ["A", "B", "C"], True, [], None)
        self.assertEqual((fb2, fb_tiers2), (fb, fb_tiers))

    def test_two_left_runs_on_a_and_c(self):
        queries = self._narrow() * 2          # 2 x 3 tiers = 6 spent, budget 8
        fb, fb_tiers, warns = scout.maybe_fallback(queries, ["A", "B", "C"], True, [], 8)
        self.assertEqual(fb_tiers, ["A", "C"])
        self.assertEqual(len([w for w in warns if "dropped" in w]), 1)


class FallbackPipelineTest(unittest.TestCase):
    """End to end through main() with --offline. The explicit-empty fixture
    keys are exact query strings for the frozen offline clock (2026-11-19):
    the narrow plans map to [] and the broadened retry either falls through
    to the default pool or hits its own empty key."""

    def _run(self, keywords):
        plan_path = os.path.join(tempfile.gettempdir(), "plan_fb.json")
        with open(plan_path, "w", encoding="utf-8") as fh:
            json.dump({"intent": "narrow plan", "queries": [{"keywords": keywords}]}, fh)
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"),
             "--plan", plan_path, "--offline", "--no-cache"],
            capture_output=True, text=True, encoding="utf-8",
        )

    def test_zero_results_then_fallback_with_results(self):
        proc = self._run("markdown pdf font cli converter")
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["meta"]["fb"], "markdown pdf font")
        self.assertTrue(data["cands"])
        self.assertLessEqual(len(proc.stdout.strip()), 8000)

    def test_zero_results_and_fallback_also_empty(self):
        proc = self._run("invoice parser turkish json")
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertEqual(data["cands"], [])
        self.assertEqual(data["meta"]["fb"], "invoice parser turkish")

    def test_no_fb_field_when_the_plan_found_results(self):
        # 4-word query, so broadening is possible, but the plan already found
        # candidates: the fallback must not run and meta.fb must be absent
        proc = self._run("markdown pdf tool converter")
        self.assertEqual(proc.returncode, scout.EXIT_OK, proc.stderr)
        data = json.loads(proc.stdout)
        self.assertTrue(data["cands"])
        self.assertNotIn("fb", data["meta"])


# ------------------------------------------------------------------ version


class VersionTest(unittest.TestCase):
    def test_version_reports_0_1_3(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--version"],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(proc.returncode, scout.EXIT_OK)
        self.assertEqual(proc.stdout.strip(), "repo-scout 0.1.3")


if __name__ == "__main__":
    unittest.main(verbosity=2)
