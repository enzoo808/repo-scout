#!/usr/bin/env python3
"""Repository hygiene: guards the phantom-owner URL fix (B1).

The repo once pointed at a "repo-scout" owner on github.com that does not
exist (404). Every URL must carry the real owner account instead.
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# assembled from parts so this file itself cannot contain the full string
PHANTOM = "github.com/" + "repo-scout/"
SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "tmp"}
READ_EXTS = (".md", ".yml", ".yaml", ".py", ".json", ".txt")


class PhantomOwnerUrlTest(unittest.TestCase):
    def test_no_file_points_at_the_phantom_owner(self):
        seen = 0
        for dirpath, dirnames, names in os.walk(ROOT):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
            for name in names:
                if not name.endswith(READ_EXTS):
                    continue
                path = os.path.join(dirpath, name)
                with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                    text = fh.read()
                rel = os.path.relpath(path, ROOT)
                self.assertNotIn(PHANTOM, text, "phantom owner URL in %s" % rel)
                seen += 1
        self.assertGreater(seen, 10)  # the walk really read files


class SkillRequirementsTest(unittest.TestCase):
    def test_skill_md_keeps_the_requirements_section(self):
        # the distributed package copies SKILL.md byte-for-byte; dropping
        # this section would fork the two files again
        with open(os.path.join(ROOT, "skill", "SKILL.md"), "r", encoding="utf-8") as fh:
            self.assertRegex(fh.read(), r"(?m)^## Requirements\s*$")


if __name__ == "__main__":
    unittest.main()
