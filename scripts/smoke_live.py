#!/usr/bin/env python3
"""Live smoke run: 3 real prompts against api.github.com. NOT part of CI.

Prints requests used, elapsed seconds, output chars and how many results have
<= 5 stars. Only reads api.github.com; nothing is cloned, installed or run.
Optional: --out FILE writes the same summary as JSON.
"""
import argparse
import json
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

PROMPTS = [
    ("markdown to PDF converter with custom fonts",
     {"intent": "CLI that converts markdown to PDF with custom fonts",
      "queries": [{"keywords": "markdown pdf converter font", "language": "python"},
                  {"keywords": "markdown to pdf cli", "topic": "markdown"},
                  {"keywords": "md2pdf weasyprint wrapper"}]}),
    ("self-hosted RSS reader with a web UI",
     {"intent": "self-hosted RSS reader with a web UI",
      "queries": [{"keywords": "rss reader self hosted web", "language": "python"},
                  {"keywords": "feed aggregator minimal", "topic": "rss"},
                  {"keywords": "newsboat alternative web ui"}]}),
    ("convert Excel sheets to JSON",
     {"intent": "library that converts Excel sheets to JSON",
      "queries": [{"keywords": "excel to json converter", "language": "python"},
                  {"keywords": "xlsx json parser library"},
                  {"keywords": "spreadsheet json export cli", "topic": "excel"}]}),
]

PAUSE = 65  # seconds between runs, to sit inside the 30/min search limit


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--depth", choices=("quick", "deep"), default="quick")
    ap.add_argument("--pause", type=int, default=PAUSE)
    ap.add_argument("--no-cache", action="store_true", help="cold run: cache fully disabled (nothing is written)")
    ap.add_argument("--out", help="write the summary as JSON to this file")
    args = ap.parse_args(argv)

    rows = []
    for i, (label, plan) in enumerate(PROMPTS):
        if i and args.pause:
            time.sleep(args.pause)
        started = time.time()
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--depth", args.depth, "--plan", "-"]
            + (["--no-cache"] if args.no_cache else []),
            input=json.dumps(plan).encode("utf-8"), capture_output=True,
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
        )
        elapsed = time.time() - started
        out = (proc.stdout or b"").decode("utf-8", "replace").strip()
        err = (proc.stderr or b"").decode("utf-8", "replace").strip()
        if proc.returncode not in (0, 3) or not out:
            print("prompt %d FAILED (exit %d): %s" % (i + 1, proc.returncode, err[:300]))
            rows.append({"prompt": label, "ok": False, "exit": proc.returncode})
            continue
        data = json.loads(out)
        meta = data.get("meta", {})
        cands = data.get("cands", [])
        low = [c for c in cands if c.get("s", 0) <= 5]
        rows.append({
            "prompt": label, "ok": True, "exit": proc.returncode,
            "requests": meta.get("req"), "search_queries": meta.get("q"), "tiers": meta.get("tiers"),
            "elapsed_s": round(elapsed, 1), "elapsed_ms_internal": meta.get("ms"),
            "output_chars": len(out), "candidates": len(cands),
            "low_star": len(low), "rate_remaining": meta.get("rr"),
            "warnings": meta.get("w", []), "auth": meta.get("auth"),
        })
        print("prompt %d: %r" % (i + 1, label))
        print("  requests=%s queries=%s tiers=%s elapsed=%.1fs chars=%d cands=%d low_star=%d exit=%d"
              % (meta.get("req"), meta.get("q"), meta.get("tiers"), elapsed,
                 len(out), len(cands), len(low), proc.returncode))
        for w in meta.get("w", []):
            print("  warning: %s" % w)
        for c in cands[:5]:
            print("    %s star=%d tier=%s" % (c.get("r"), c.get("s", 0), c.get("tier")))

    summary = {"date": time.strftime("%Y-%m-%d"), "depth": args.depth, "rows": rows}
    print(json.dumps(summary, separators=(",", ":")))
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(summary, fh, indent=1)
        print("wrote %s" % args.out)
    return 0 if all(r.get("ok") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
