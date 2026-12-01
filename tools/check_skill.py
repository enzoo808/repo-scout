#!/usr/bin/env python3
"""Checks skill/SKILL.md: frontmatter, name == folder, description length, size limits.

Usage: python tools/check_skill.py [skill_dir]   (default: skill/)
Exit 0 = ok, 1 = problems found.
"""
import os
import re
import sys

MAX_LINES = 120
MAX_TOKENS = 1500
MIN_DESC = 40
MAX_DESC = 1024  # Claude Code's own cap


def main(argv):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    skill_dir = os.path.join(root, argv[1] if len(argv) > 1 else "skill")
    path = os.path.join(skill_dir, "SKILL.md")
    problems = []

    if not os.path.isfile(path):
        print("FAIL: no SKILL.md in %s" % skill_dir)
        return 1
    raw = open(path, "r", encoding="utf-8").read()
    text = raw.replace("\r\n", "\n")
    lines = text.splitlines()

    fm = None
    if lines and lines[0].strip() == "---":
        end = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"), None)
        fm = lines[1:end] if end else None
    if fm is None:
        problems.append("frontmatter missing (file must start and delimit with ---)")

    name = None
    description = None
    if fm:
        for line in fm:
            m = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
            if m and m.group(1) == "name":
                name = m.group(2).strip()
            elif m and m.group(1) == "description":
                description = m.group(2).strip()

    folder = os.path.basename(os.path.normpath(skill_dir))
    if not name:
        problems.append("frontmatter has no name")
    elif folder == "skill":
        # source layout: the install unit is copied to ~/.claude/skills/<name>
        if not re.match(r"^[a-z][a-z0-9-]{2,63}$", name):
            problems.append("name %r is not a valid skill folder name" % name)
    elif name != folder:
        problems.append("name %r != folder name %r" % (name, folder))

    if not description:
        problems.append("frontmatter has no description")
    else:
        if len(description) < MIN_DESC:
            problems.append("description too short (%d < %d chars)" % (len(description), MIN_DESC))
        if len(description) > MAX_DESC:
            problems.append("description too long (%d > %d chars)" % (len(description), MAX_DESC))
        lowered = description.lower()
        for trigger in ("does a repo for this already exist", "find existing projects for", "is there something like"):
            if trigger not in lowered:
                problems.append("description missing trigger phrase: %r" % trigger)

    if len(lines) > MAX_LINES:
        problems.append("SKILL.md has %d lines (limit %d)" % (len(lines), MAX_LINES))
    tokens = len(raw) // 4
    if tokens > MAX_TOKENS:
        problems.append("SKILL.md ~%d tokens (limit %d, estimated chars/4)" % (tokens, MAX_TOKENS))

    # prophylactic: shipped files pass through delivery pipelines, consoles
    # and editors with unknown encodings; pure ASCII survives them all
    # (one \uXXXX escape was turned into a literal character when an agent
    # copied the script, so scout.py carries none)
    for fname in sorted(os.listdir(skill_dir)):
        if not fname.endswith((".md", ".py")):
            continue
        with open(os.path.join(skill_dir, fname), "rb") as fh:
            data = fh.read()
        bad = [i for i, b in enumerate(data) if b >= 128]
        if bad:
            problems.append("%s: %d non-ASCII byte(s), first 0x%02X at offset %d"
                            % (fname, len(bad), data[bad[0]], bad[0]))
        if fname == "scout.py":
            hit = re.search(rb"\\u[0-9a-fA-F]{4}", data)
            if hit:
                problems.append("scout.py: %s escape stands for a non-ASCII "
                                "character; use chr(0x....) instead"
                                % hit.group(0).decode("ascii"))

    if problems:
        for p in problems:
            print("FAIL: %s" % p)
        return 1
    print("OK: SKILL.md - name=%s, %d lines, ~%d tokens (est. chars/4), description %d chars"
          % (name, len(lines), tokens, len(description)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
