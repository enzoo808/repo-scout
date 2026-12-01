#!/usr/bin/env python3
"""Checks an answer text against the repo-scout answer contract.

Contract (see skill/SKILL.md and docs/how-it-works.md):
  * at most 12 non-empty lines
  * no markdown tables - the shape is verdict line + repository lines + caveat
  * line 1 = REUSE / ADAPT / BUILD + reason
  * every owner/name mentioned exists in the result JSON the script printed
  * a repository line in the pipe format starts with the full
    https://github.com/<owner>/<repo> link (old dot/star lines stay valid)
  * the "why it fits" tail after the dash (em dash or " - ") is <= 14 words
  * last line carries the coverage caveat
  * the answer is in the language of the prompt (naive stopword check)

Usage:
  python tools/check_answer.py                 # self-test on every case
  python tools/check_answer.py --id 3 --answer my_answer.txt
Exit 0 = pass, 1 = fail.
"""
import argparse
import json
import os
import re
import sys

MAX_LINES = 12
MAX_WHY_WORDS = 14
VERDICTS = ("REUSE", "ADAPT", "BUILD")
NAME_RE = re.compile(r"\b[A-Za-z0-9._-]{1,39}/[A-Za-z0-9._-]{1,100}\b")
# a repository slug almost always carries a dash, dot or digit; prose pairs
# like "markdown/PDF" or "input/output" do not and must not be flagged
SLUG_RE = re.compile(r"[-._0-9]")
TR_WORDS = ("için", "var mı", "veya", "ancak", "bir", "olarak", "ile", "yok", "gibi")
TR_RE = re.compile(r"\b(?:%s)\b" % "|".join(TR_WORDS))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(answer, case, allowed_names):
    problems = []
    lines = [l.strip() for l in answer.replace("\r\n", "\n").splitlines() if l.strip()]
    if not lines:
        return ["answer is empty"]
    if len(lines) > MAX_LINES:
        problems.append("%d lines (limit %d)" % (len(lines), MAX_LINES))
    if not lines[0].upper().startswith(VERDICTS):
        problems.append("line 1 must start with REUSE, ADAPT or BUILD")
    if any(l.startswith("|") for l in lines):
        problems.append("markdown tables are not part of the answer shape")

    mentioned = set()
    for i, line in enumerate(lines):
        # line 1 included: a repository name is only valid anywhere if the
        # result JSON actually returned it. A full github.com link carries
        # its own owner/name, so the prefix is stripped before scanning.
        for name in NAME_RE.findall(line.replace("https://github.com/", "")):
            mentioned.add(name)
            if name not in allowed_names and SLUG_RE.search(name):
                problems.append("invented or unknown repository: %s" % name)
        # pipe format (0.1.3+): the repository line must lead with the link
        if 0 < i < len(lines) - 1 and " | " in line and not line.startswith("https://github.com/"):
            problems.append("pipe-format repository line must start with the full https://github.com/<owner>/<repo> link")
        if i:
            for sep in ("\u2014", " - "):
                if sep in line:
                    tail = line.split(sep, 1)[1]
                    if len(tail.split()) > MAX_WHY_WORDS:
                        problems.append("why-it-fits too long (%d words > %d)" % (len(tail.split()), MAX_WHY_WORDS))
                    break

    if len(lines) > 1 and "caveat" not in lines[-1].lower():
        problems.append("last line must carry the coverage caveat")

    has_tr = bool(TR_RE.search(answer.lower()))
    if case.get("lang") == "tr" and not has_tr:
        problems.append("answer does not look Turkish but the prompt is Turkish")
    if case.get("lang") == "en" and has_tr:
        problems.append("answer looks Turkish but the prompt is English")
    return problems


def load_case(case):
    with open(os.path.join(ROOT, case["result"]), "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return {c["r"] for c in data.get("cands", [])}


def read_answer(path):
    """Answer-file bytes -> text. Windows PowerShell 5.1 redirects ('>') send
    UTF-16 LE with a BOM, and 'Out-File -Encoding utf8' adds a UTF-8 BOM;
    both are detected and decoded, everything else behaves as before."""
    with open(path, "rb") as fh:
        data = fh.read()
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    return data.decode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--id", type=int, help="only check this case id")
    ap.add_argument("--answer", help="answer text file (default: self-test)")
    args = ap.parse_args(argv)

    with open(os.path.join(ROOT, "evals", "answer_cases.json"), "r", encoding="utf-8") as fh:
        cases = json.load(fh)["cases"]

    failures = 0
    for case in cases:
        if args.id and case["id"] != args.id:
            continue
        allowed = load_case(case)
        if args.answer:
            text = read_answer(args.answer)
            problems = check(text, case, allowed)
            print("case %d %s: %s" % (case["id"], case["lang"], "PASS" if not problems else "FAIL"))
            for p in problems:
                print("  - %s" % p)
            failures += bool(problems)
            continue

        ok = check(case["good_answer"], case, allowed)
        if ok:
            failures += 1
            print("case %d: FAIL good_answer does not pass" % case["id"])
            for p in ok:
                print("  - %s" % p)
        else:
            print("case %d: good_answer OK" % case["id"])
        for label in ("bad_invented", "bad_too_long", "bad_table", "bad_linkless"):
            bad = case.get(label)
            if not bad:
                continue
            if check(bad, case, allowed):
                print("case %d: %s correctly rejected" % (case["id"], label))
            else:
                failures += 1
                print("case %d: FAIL %s was accepted" % (case["id"], label))

    print("FAIL" if failures else "OK: all answer checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
