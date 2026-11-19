# Windsurf (Cascade / Devin Local)

Windsurf's agent docs have moved under the Devin Local documentation
(Windsurf is a Cognition product). The agent reads Agent Skills folders,
root `AGENTS.md`, and rule files; legacy `.windsurf/` rule files are still
imported by default. repo-scout can be taught all three ways - the skill
folder is the recommended one.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install (skill folder)

```bash
# bash / zsh - workspace scope (committed with the repository)
mkdir -p .agents/skills
cp -r <path-to-clone>/skill .agents/skills/repo-scout
```

```powershell
# PowerShell
New-Item -ItemType Directory -Force -Path ".agents\skills" | Out-Null
Copy-Item -Recurse -Force <path-to-clone>\skill .agents\skills\repo-scout
```

`.devin/skills/repo-scout/` is the current native location and legacy
`.windsurf/skills/` is still read. Global scope:
`~/.config/devin/skills/repo-scout/` (or `~/.agents/skills/repo-scout/`).
`SKILL.md` needs `name` and `description` frontmatter; the skill is invoked
by the agent when relevant, or explicitly with `/repo-scout`.

## Install (AGENTS.md or rule file)

A root `AGENTS.md` is an always-on rule; the ready-made snippet is
[`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md).
Prefer a manual rule so the instructions cost context only when used:
copy [`integrations/windsurf/repo-scout.md`](../../integrations/windsurf/repo-scout.md)
to `.devin/rules/repo-scout.md` (legacy `.windsurf/rules/` files are
imported by default) and invoke it with `@repo-scout`.

## How it runs

Ask in the agent:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

The agent loads the skill (or the `@repo-scout` rule), writes the plan
JSON, runs `scout.py`, and answers per the contract in
[`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- Open **Customize** in the Agents window: the **Skills** (or **Rules**)
  tab should list `repo-scout`.
- Ask the question above; the python command and its compact JSON should
  appear before the answer.

## Troubleshooting

- **Nothing loads** - check the folder is `.agents/skills/repo-scout/` or
  `.devin/skills/repo-scout/` with `SKILL.md` inside, and restart the
  session after moving files.
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.

## Uninstall

Delete the skill folder, or the rule file, or remove the `AGENTS.md`
snippet.

## Limitations

Document-based: Windsurf is not installed on the machine these docs were
verified on, and the product's documentation location is itself in
transition (this page was written from the official Windsurf docs page,
which now serves the Devin Local customisation guide). The `scout.py`
commands themselves were executed on Windows 11, Python 3.13 (see
[generic.md](generic.md)).

Sources: https://docs.windsurf.com/windsurf/cascade/memories (serves the
Devin Local customisation guide: AGENTS.md always-on, rule `trigger`
values, skill locations, legacy `.windsurf/` imports), read: 2026-11-19.
Status: document-based (not run here).
