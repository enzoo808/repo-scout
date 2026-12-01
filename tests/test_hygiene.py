#!/usr/bin/env python3
"""Repository hygiene: guards the phantom-owner URL fix (B1).

The repo once pointed at a "repo-scout" owner on github.com that does not
exist (404). Every URL must carry the real owner account instead.
"""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_skill  # noqa: E402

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


class SkillAsciiTest(unittest.TestCase):
    """The shipped skill files must be pure ASCII with no \\u escapes.

    Prophylactic portability: the files travel through pipelines, consoles
    and editors whose encodings we cannot control, and one \\u2022 escape
    was turned into a literal character when an agent copied the script
    (Agensi delivery test, 2026-11-20). Pure ASCII makes every layer
    agree on the bytes.
    """

    def _run(self, skill_dir):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_skill.main(["check_skill.py", skill_dir])
        return rc, buf.getvalue()

    def test_real_skill_tree_passes(self):
        rc, out = self._run(os.path.join(ROOT, "skill"))
        self.assertEqual(rc, 0, out)

    def test_non_ascii_byte_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, "skill")
            shutil.copytree(os.path.join(ROOT, "skill"), dst)
            with open(os.path.join(dst, "SKILL.md"), "ab") as fh:
                fh.write(b"\n<!-- \xe2\x80\x94 -->\n")
            rc, out = self._run(dst)
            self.assertNotEqual(rc, 0, out)
            self.assertIn("non-ASCII", out)

    def test_u_escape_in_scout_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = os.path.join(tmp, "skill")
            shutil.copytree(os.path.join(ROOT, "skill"), dst)
            path = os.path.join(dst, "scout.py")
            with open(path, "rb") as fh:
                data = fh.read()
            self.assertIn(b"chr(0x2022)", data)  # mutation anchor
            with open(path, "wb") as fh:
                fh.write(data.replace(b"chr(0x2022)", b'"\\u2022"'))
            rc, out = self._run(dst)
            self.assertNotEqual(rc, 0, out)
            self.assertIn("escape", out)


if __name__ == "__main__":
    unittest.main()
