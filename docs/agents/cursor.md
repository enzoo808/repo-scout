# Cursor

Cursor loads Agent Skills from its own skill directories and from the
Claude Code / Codex compatibility locations. repo-scout installs as a skill
folder.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install

Project scope - committed with the repository:

```bash
# bash / zsh
mkdir -p .cursor/skills
cp -r <path-to-clone>/skill .cursor/skills/repo-scout
```

```powershell
# PowerShell
New-Item -ItemType Directory -Force -Path ".cursor\skills" | Out-Null
Copy-Item -Recurse -Force <path-to-clone>\skill .cursor\skills\repo-scout
```

User scope: `~/.cursor/skills/repo-scout/SKILL.md`. `.agents/skills/`
(project) and `~/.agents/skills/` (user) work too, and Cursor additionally
reads `.claude/skills/`, `.codex/skills/`, `~/.claude/skills/` and
`~/.codex/skills/` for compatibility. `SKILL.md` needs `name` (matching
the folder) and `description` frontmatter.

## How it runs

In Agent chat, ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Cursor presents available skills to the agent and it decides when they are
relevant; you can also type `/repo-scout` to attach the skill to one
message. The agent writes the plan JSON, runs `scout.py`, and answers per
the contract in [`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- Open **Customize** in the sidebar and go to **Skills**: `repo-scout`
  should be listed next to the rules.
- Ask the question above; the python command and its compact JSON should
  appear before the answer.

## Troubleshooting

- **Skill not shown** - check the folder is `.cursor/skills/repo-scout/`
  with `SKILL.md` inside (nested grouping folders are allowed; the skill
  identity comes from the folder holding `SKILL.md`).
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.
- **Cloud Agents** - only project skills from the repo are used there;
  personal skills need the "Sync Skills for Cloud Agents" setting.

## Uninstall

Delete `.cursor/skills/repo-scout/` (or `~/.cursor/skills/repo-scout/`).

## Limitations

Document-based: Cursor is not installed on the machine these docs were
verified on, and no Cursor session with the skill was run. The `scout.py`
commands themselves were executed on Windows 11, Python 3.13 (see
[generic.md](generic.md)). Cursor's `AGENTS.md` support was not verified
and is not claimed here - if you rely on `AGENTS.md`, use the skill folder
install above.

Sources: https://cursor.com/docs/context/skills (skill directories,
`SKILL.md` frontmatter, invocation, compatibility locations, Cloud Agent
sync), read: 2026-11-19.
Status: document-based (not run here).
