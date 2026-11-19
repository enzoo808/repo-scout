#!/usr/bin/env python3
"""Regression tests for tools/check_integrations.py (the docs-consistency
checker): the real tree must pass, and every violation class must be caught
on a fixture - so these tests fail if the checker goes blind."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_integrations  # noqa: E402

# frozen copies of the canonical sets so the fixture tests stay offline
# and independent of the real scout.py / SKILL.md (the RealTreeTest below
# re-derives them from the real files on every run)
FLAGS = {"--plan", "--depth", "--offline", "--no-cache", "--max-chars",
         "--version", "--help", "-h"}
EXITS = {0, 2, 3, 4}

DOC = (
    "# Page\n"
    "\n"
    "Use `python x/scout.py --plan - --offline`.\n"
    "\n"
    "Exit codes: 0 ok, 2 bad plan, 3 partial, 4 no search.\n"
    "\n"
    "Sources: https://example.com/docs, read: 2026-11-19.\n"
    "Status: document-based (not run here).\n"
)
ADAPTER = (
    "---\n"
    "trigger: manual\n"
    "---\n"
    "\n"
    "# Adapter\n"
    "\n"
    "Run `python <R>/scout.py --plan -` and answer per SKILL.md.\n"
    "Exit codes: 0 ok, 2 bad plan, 3 partial, 4 no search.\n"
)


class RealTreeTest(unittest.TestCase):
    def test_real_docs_and_adapters_pass(self):
        self.assertEqual(check_integrations.check_tree(ROOT), [])


class FixtureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="rs_ci_")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.makedirs(os.path.join(self.tmp, "docs", "agents"))
        os.makedirs(os.path.join(self.tmp, "integrations", "w"))

    def write(self, rel, text):
        path = os.path.join(self.tmp, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)

    def problems(self):
        return check_integrations.check_tree(self.tmp, flags=FLAGS, exits=EXITS)

    def test_valid_fixture_passes(self):
        self.write("docs/agents/page.md", DOC)
        self.write("integrations/w/adapter.md", ADAPTER)
        self.assertEqual(self.problems(), [])

    def test_unknown_flag_is_rejected(self):
        self.write("docs/agents/page.md", DOC.replace("--offline", "--definitely-fake"))
        self.assertTrue(any("unknown scout.py flag" in p for p in self.problems()),
                        self.problems())

    def test_exit_code_outside_contract_is_rejected(self):
        # the enumeration line must be checked as a whole, not just the
        # first digit after "Exit codes:"
        self.write("docs/agents/page.md", DOC.replace("4 no search", "7 no search"))
        self.assertTrue(any("not in the SKILL.md contract" in p for p in self.problems()),
                        self.problems())

    def test_missing_sources_footer_is_rejected(self):
        self.write("docs/agents/page.md", DOC.split("Sources:")[0])
        self.assertTrue(any("Sources footer" in p for p in self.problems()),
                        self.problems())

    def test_long_adapter_is_rejected(self):
        self.write("integrations/w/adapter.md", ADAPTER + "\nrule\n" * 45)
        self.assertTrue(any("more than" in p and "non-empty lines" in p
                            for p in self.problems()), self.problems())

    def test_personal_path_is_rejected(self):
        self.write("integrations/w/adapter.md",
                   ADAPTER + "\ninstalled at C:\\Users\\someone\\repo-scout\n")
        self.assertTrue(any("personal-data pattern" in p for p in self.problems()),
                        self.problems())

    def test_docs_page_with_frontmatter_is_rejected(self):
        self.write("docs/agents/page.md", "---\nname: x\n---\n\n" + DOC)
        self.assertTrue(any("must not open with frontmatter" in p for p in self.problems()),
                        self.problems())

    def test_matrix_row_without_status_is_rejected(self):
        self.write("docs/agents/README.md",
                   "# Hub\n\n| Tool | OK | Source |\n|---|---|---|\n"
                   "| Claude Code | yes | https://example.com (2026-11-19) |\n\n"
                   "Sources: https://example.com, read: 2026-11-19.\n"
                   "Status: document-based (not run here).\n")
        self.assertTrue(any("matrix row without status" in p for p in self.problems()),
                        self.problems())

    def test_matrix_row_without_url_is_rejected(self):
        self.write("docs/agents/README.md",
                   "# Hub\n\n| Tool | Status | Source |\n|---|---|---|\n"
                   "| Claude Code | document-based | see the docs (2026-11-19) |\n\n"
                   "Sources: https://example.com, read: 2026-11-19.\n"
                   "Status: document-based (not run here).\n")
        self.assertTrue(any("matrix row without source URL" in p for p in self.problems()),
                        self.problems())

    def test_checker_catches_drift_in_a_real_page(self):
        # mutation guard: the checker must also fire on a real docs page
        # with an injected fake flag, not only on synthetic minimal files
        with open(os.path.join(ROOT, "docs", "agents", "generic.md"),
                  "r", encoding="utf-8") as fh:
            text = fh.read()
        self.write("docs/agents/generic.md",
                   text.replace("--depth quick", "--depth quick --made-up-flag", 1))
        self.assertTrue(any("unknown scout.py flag" in p for p in self.problems()),
                        self.problems())


if __name__ == "__main__":
    unittest.main()
