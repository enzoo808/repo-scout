# Cline

Cline has no `SKILL.md` skill layer; it reads rules - and among them
`AGENTS.md` natively. The shared AGENTS.md snippet is all repo-scout needs.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install

Paste the content of
[`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
into your project's `AGENTS.md` (Cline detects it automatically), or into
`~/.agents/AGENTS.md` for cross-project global rules.

Prefer Cline's own rule format? Save the same content as
`.clinerules/repo-scout.md` (or `.cline/rules/repo-scout.md`) instead -
plain markdown, one concern per file, toggleable in the Rules panel. Rule
files can be scoped with a `paths:` frontmatter, but repo-scout answers
any "does this exist" question, so leave the frontmatter out.

## How it runs

In a Cline session, ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Cline follows the rule: it writes the plan JSON, runs `scout.py`, and
answers per the contract in [`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- Open the Rules panel (the scale icon at the bottom of the Cline panel):
  `AGENTS.md` (or your rule file) should be listed and toggled on.
- Ask the question above; the python command and its compact JSON should
  appear before the answer.

## Troubleshooting

- **Rule inactive** - toggle it on in the Rules panel; check the file is
  plain markdown and, if you used `paths:` frontmatter, that the YAML is
  valid (invalid YAML makes the rule fail open with raw content visible).
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.

## Uninstall

Remove the snippet from `AGENTS.md` (or delete the rule file).

## Limitations

Document-based: Cline is not installed on the machine these docs were
verified on, and no Cline session was run. The `scout.py` commands
themselves were executed on Windows 11, Python 3.13 (see
[generic.md](generic.md)).

Sources: https://docs.cline.bot/customization/cline-rules (rule locations,
AGENTS.md detection, `paths` conditionals, Rules panel, global rules
directory), read: 2026-11-19.
Status: document-based (not run here).
