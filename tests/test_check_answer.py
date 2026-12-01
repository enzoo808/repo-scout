#!/usr/bin/env python3
"""Regression tests for tools/check_answer.py (the answer contract checker)."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_answer  # noqa: E402

GOOD = (
    "REUSE - a maintained CLI already does this.\n"
    "owner/real-one x 0 stars, Python, MIT - it converts\n"
    "owner/real-two x 2 stars, Go, MIT - simple\n"
    "caveat: 2 queries, 12 requests, budget ok."
)
GOOD_NEW = (
    "REUSE - a maintained CLI already does this.\n"
    "https://github.com/owner/real-one | stars 0 | Python | MIT - it converts\n"
    "https://github.com/owner/real-two | stars 2 | Go | MIT - simple\n"
    "caveat: 2 queries, 12 requests, budget ok."
)
ALLOWED = {"owner/real-one", "owner/real-two"}

# the --answer path goes through main(), which validates names against
# case 1's real result JSON (evals/results/case1.json)
FILE_GOOD = (
    "REUSE - a maintained Python CLI already does this.\n"
    "synthetic/md2pdf-fonts \u00b7 \u2605120 \u00b7 Python \u00b7 MIT - renders markdown to PDF\n"
    "caveat: 1 query, budget ok."
)


class AnswerCheckTest(unittest.TestCase):
    def case(self):
        return {"lang": "en"}

    def test_good_answer_passes(self):
        self.assertEqual(check_answer.check(GOOD, self.case(), ALLOWED), [])

    def test_new_format_with_link_passes(self):
        # 0.1.3 contract: pipe-separated repository lines led by the full link
        self.assertEqual(check_answer.check(GOOD_NEW, self.case(), ALLOWED), [])

    def test_pipe_line_without_link_is_rejected(self):
        # a pipe-format repository line must lead with the full github.com
        # link, not a bare owner/name
        bad = GOOD_NEW.replace("https://github.com/", "")
        problems = check_answer.check(bad, self.case(), ALLOWED)
        self.assertTrue(any("full https://github.com" in p for p in problems),
                        "link-less pipe line was accepted: %r" % problems)

    def test_invented_repo_on_verdict_line_is_rejected(self):
        # the repository-name check must cover line 1 too, not only the
        # repository lines (a fake name used to slip through on the verdict)
        bad = GOOD.replace("REUSE -", "REUSE - use fake-owner/fake-repo,")
        problems = check_answer.check(bad, self.case(), ALLOWED)
        self.assertTrue(any("fake-owner/fake-repo" in p for p in problems),
                        "invented repository on line 1 was accepted: %r" % problems)

    def test_prose_pair_on_verdict_line_is_not_flagged(self):
        # "markdown/PDF" reads as a phrase, not a repository slug
        text = GOOD.replace("REUSE -", "REUSE - it converts markdown/PDF,")
        self.assertEqual(check_answer.check(text, self.case(), ALLOWED), [])

    def test_markdown_table_is_rejected(self):
        # a real run answered with a table plus commentary instead of the
        # verdict/repositories/caveat shape; the checker must flag it
        bad = (
            "REUSE - here is a comparison table.\n"
            "| repo | stars | why |\n"
            "|---|---|---|\n"
            "caveat: 2 queries, 12 requests, budget ok."
        )
        problems = check_answer.check(bad, self.case(), ALLOWED)
        self.assertTrue(any("markdown tables" in p for p in problems),
                        "table answer was accepted: %r" % problems)

    def test_pipe_inside_a_line_is_not_a_table(self):
        # only a line that IS a table row (starts with |) is rejected;
        # a stray pipe in prose must not fire the rule
        text = GOOD.replace("it converts", "a|b flags")
        self.assertEqual(check_answer.check(text, self.case(), ALLOWED), [])


class AnswerFileBomTest(unittest.TestCase):
    """--answer file reading must survive Windows PowerShell 5.1 output:
    '>' redirection sends UTF-16 LE with a BOM, 'Out-File -Encoding utf8'
    adds a UTF-8 BOM."""

    def _run(self, raw):
        path = os.path.join(tempfile.gettempdir(), "answer_bom.txt")
        with open(path, "wb") as fh:
            fh.write(raw)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = check_answer.main(["--id", "1", "--answer", path])
        return rc

    def test_utf8_bom_answer_file_is_accepted(self):
        # 'Out-File -Encoding utf8' in Windows PowerShell 5.1 writes a BOM
        self.assertEqual(self._run(FILE_GOOD.encode("utf-8-sig")), 0)

    def test_utf16_bom_answer_file_is_accepted(self):
        # PowerShell 5.1 '>' redirection sends UTF-16 LE with a BOM
        self.assertEqual(self._run(FILE_GOOD.encode("utf-16")), 0)

    def test_plain_utf8_answer_file_still_works(self):
        self.assertEqual(self._run(FILE_GOOD.encode("utf-8")), 0)


if __name__ == "__main__":
    unittest.main()
