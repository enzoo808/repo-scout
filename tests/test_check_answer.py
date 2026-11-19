#!/usr/bin/env python3
"""Regression tests for tools/check_answer.py (the answer contract checker)."""
import os
import sys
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
ALLOWED = {"owner/real-one", "owner/real-two"}


class AnswerCheckTest(unittest.TestCase):
    def case(self):
        return {"lang": "en"}

    def test_good_answer_passes(self):
        self.assertEqual(check_answer.check(GOOD, self.case(), ALLOWED), [])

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


if __name__ == "__main__":
    unittest.main()
