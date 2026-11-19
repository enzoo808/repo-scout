#!/usr/bin/env python3
"""Generates evals/results/caseN.json from the offline fixture pool (no network)."""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CASES = [
    (1, "a CLI that converts markdown to PDF with custom fonts", "markdown pdf font cli", "python", "markdown"),
    (2, "lightweight self-hosted RSS reader with a web UI", "rss reader selfhosted", "python", "rss"),
    (3, "parse Turkish invoice PDFs into JSON", "invoice pdf parser json", "python", "invoice"),
    (4, "Excel dosyasini JSON'a ceviren kucuk bir kutuphane", "excel json converter", "python", "excel"),
    (5, "sqlite icin otomatik migration ureten arac", "sqlite migration generator", "python", "migration"),
    (6, "docker compose dosyalarini Kubernetes manifestine ceviren arac", "docker compose kubernetes", "go", "kubernetes"),
]


def main():
    out_dir = os.path.join(ROOT, "evals", "results")
    os.makedirs(out_dir, exist_ok=True)
    for cid, prompt, kw, lang, topic in CASES:
        plan = {"intent": prompt, "queries": [{"keywords": kw, "language": lang, "topic": topic}], "must": [], "avoid": []}
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "skill", "scout.py"), "--offline", "--no-cache", "--plan", "-"],
            input=json.dumps(plan), capture_output=True, text=True, encoding="utf-8",
        )
        if proc.returncode not in (0, 3):
            print("case %d failed: %s" % (cid, proc.stderr), file=sys.stderr)
            return 1
        path = os.path.join(out_dir, "case%d.json" % cid)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(proc.stdout)
        names = [c["r"] for c in json.loads(proc.stdout)["cands"]]
        print("case %d -> %s (%d cands)" % (cid, os.path.relpath(path, ROOT), len(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
