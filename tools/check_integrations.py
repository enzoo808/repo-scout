#!/usr/bin/env python3
"""Checks docs/agents/ + integrations/ against skill/scout.py and SKILL.md.

For every markdown file under docs/agents/ and integrations/:
  * flags on lines that mention scout.py must be real flags of
    `skill/scout.py --help` (so a new flag updates the check automatically)
  * every exit code mentioned must be in SKILL.md's failure contract
  * pages start with exactly one h1 and end with Sources / read date /
    status; adapter files may open with a `---` frontmatter block instead
  * adapter files stay within the line budget
  * no personal-data patterns (local user paths, OneDrive, mail hosts,
    token prefixes) appear anywhere in these files
  * every matrix row in docs/agents/README.md carries a source URL, a read
    date and a status word

Usage: python tools/check_integrations.py [root]   (default: repo root)
Exit 0 = ok, 1 = problems found.
"""
import os
import re
import subprocess
import sys

MAX_ADAPTER_LINES = 40
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
URL_RE = re.compile(r"https?://")
FLAG_RE = re.compile(r"--[A-Za-z][A-Za-z0-9-]*")
EXIT_RE = re.compile(r"\bexit(?:\s+code)?\s*:?\s*(\d+)\b", re.IGNORECASE)
EXIT_ENUM_RE = re.compile(r"\bexit\s+codes\b", re.IGNORECASE)
H1_RE = re.compile(r"^#(?!#)\s?\S")
STATUS = ("tried", "document-based", "unverified")
PERSONAL = (
    "C:\\Users\\", "D:\\Users\\", "OneDrive", "@gmail", "@outlook",
    "@hotmail", "ghp_", "gho_", "ghu_", "ghs_", "ghr_", "github_pat_",
    "AKIA",
)


def scout_flags(root):
    """Canonical flags, straight from the tool's own --help output."""
    path = os.path.join(root, "skill", "scout.py")
    proc = subprocess.run(
        [sys.executable, path, "--help"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
    )
    if proc.returncode != 0:
        raise SystemExit("FAIL: cannot run %s --help (exit %d)" % (path, proc.returncode))
    return set(FLAG_RE.findall(proc.stdout)) | {"-h"}


def skill_exits(root):
    """The exit-code contract, straight from SKILL.md's failure section.
    The bullet wraps over several indented lines, so scan it as one."""
    path = os.path.join(root, "skill", "SKILL.md")
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    exits = set()
    in_bullet = False
    for line in text.replace("\r\n", "\n").split("\n"):
        if line.lstrip().startswith("- Exit code"):
            in_bullet = True
        elif in_bullet and line.strip() and not line[0].isspace():
            in_bullet = False  # the next top-level item ends the bullet
        if in_bullet and line.strip():
            exits.update(int(d) for d in re.findall(r"(?<![0-9])([0-9])\s*=", line))
    if not exits:
        raise SystemExit("FAIL: no exit contract found in %s" % path)
    return exits


def strip_frontmatter(lines):
    """Return (body_lines, had_frontmatter). A rule file may open with a
    `---` block; a docs page must not."""
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[i + 1:], True
        return lines, False  # unterminated: treat the whole file as body
    return lines, False


def check_table_rows(text, rel, problems):
    """Every matrix row (excluding header and separator) needs URL, status
    and a read date; otherwise a row could silently lose its provenance."""
    blocks, block = [], []
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            block.append(line)
        elif block:
            blocks.append(block)
            block = []
    if block:
        blocks.append(block)
    for rows in blocks:
        for row in rows[2:]:
            if not any(s in row for s in STATUS):
                problems.append("%s: matrix row without status: %s" % (rel, row[:60]))
            elif not URL_RE.search(row):
                problems.append("%s: matrix row without source URL: %s" % (rel, row[:60]))
            elif not DATE_RE.search(row):
                problems.append("%s: matrix row without read date: %s" % (rel, row[:60]))


def count_h1(body):
    """h1 headings outside fenced code blocks (a '# bash' comment inside a
    fence is not a heading)."""
    in_fence = False
    count = 0
    for line in body:
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue
        if not in_fence and H1_RE.match(line):
            count += 1
    return count


def check_file(path, rel, is_doc, flags, exits, problems):
    with open(path, "r", encoding="utf-8") as fh:
        text = fh.read()
    lines = text.replace("\r\n", "\n").split("\n")

    body, had_fm = strip_frontmatter(lines)
    if is_doc and had_fm:
        problems.append("%s: docs page must not open with frontmatter" % rel)
    h1_count = count_h1(body)
    if h1_count != 1:
        problems.append("%s: needs exactly one h1 heading (found %d)" % (rel, h1_count))

    for i, line in enumerate(lines):
        if "scout.py" in line:
            for flag in FLAG_RE.findall(line):
                if flag not in flags:
                    problems.append("%s:%d: unknown scout.py flag %s" % (rel, i + 1, flag))
        # an "Exit codes" line is an enumeration: every digit on it is a
        # claim about the contract; a lone "exit code 3" claims just the 3
        if EXIT_ENUM_RE.search(line):
            for code in re.findall(r"\d+", line):
                if int(code) not in exits:
                    problems.append("%s:%d: exit code %s is not in the SKILL.md contract" % (rel, i + 1, code))
        for code in EXIT_RE.findall(line):
            if int(code) not in exits:
                problems.append("%s:%d: exit code %s is not in the SKILL.md contract" % (rel, i + 1, code))

    for needle in PERSONAL:
        if needle in text:
            problems.append("%s: personal-data pattern %r" % (rel, needle))

    if not is_doc:
        if len([l for l in lines if l.strip()]) > MAX_ADAPTER_LINES:
            problems.append("%s: adapter has more than %d non-empty lines" % (rel, MAX_ADAPTER_LINES))
    else:
        if "Sources:" not in text:
            problems.append("%s: missing Sources footer" % rel)
        if "Status:" not in text:
            problems.append("%s: missing Status footer" % rel)
        if not any(s in text for s in STATUS):
            problems.append("%s: Status footer has no known status word" % rel)
        if not DATE_RE.search(text):
            problems.append("%s: missing read date" % rel)
        if os.path.basename(rel) == "README.md":
            check_table_rows(text, rel, problems)


def check_tree(root, flags=None, exits=None):
    """Check docs/agents/ + integrations/ under root; return problem list."""
    problems = []
    if flags is None:
        flags = scout_flags(root)
    if exits is None:
        exits = skill_exits(root)
    for base, is_doc in ((os.path.join("docs", "agents"), True), ("integrations", False)):
        for dirpath, dirnames, names in os.walk(os.path.join(root, base)):
            dirnames.sort()
            for name in sorted(names):
                if not name.endswith(".md"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, name), root)
                check_file(os.path.join(dirpath, name), rel, is_doc, flags, exits, problems)
    return problems


def main(argv):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if len(argv) > 1:
        root = os.path.abspath(argv[1])
    problems = check_tree(root)
    for p in problems:
        print("FAIL: %s" % p)
    if problems:
        print("FAIL: %d problem(s) in docs/agents/ or integrations/" % len(problems))
        return 1
    print("OK: docs/agents/ and integrations/ consistent with scout.py and SKILL.md")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
