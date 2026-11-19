# GitHub Copilot

GitHub Copilot supports the open [Agent Skills](https://agentskills.io)
standard across its surfaces: the Copilot app, Copilot CLI, the cloud
coding agent and code review on GitHub.com, and agent mode in VS Code,
Visual Studio and JetBrains IDEs. repo-scout installs as a skill folder.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
  Local surfaces run the script on your machine; check what your surface
  actually executes before relying on it.
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install

Repository scope - `.github/skills/` is a supported project location:

```bash
# bash / zsh
mkdir -p .github/skills
cp -r <path-to-clone>/skill .github/skills/repo-scout
```

```powershell
# PowerShell
New-Item -ItemType Directory -Force -Path ".github\skills" | Out-Null
Copy-Item -Recurse -Force <path-to-clone>\skill .github\skills\repo-scout
```

`.claude/skills/` and `.agents/skills/` are also read as project locations.
Personal scope: `~/.copilot/skills/repo-scout/` or `~/.agents/skills/repo-scout/`,
shared across your projects.

## How it runs

In a Copilot agent session, ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

The agent matches the request against the skill's `description`, loads the
`SKILL.md` instructions, runs `scout.py`, and answers per the contract in
[`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- Commit `.github/skills/repo-scout/` and start a Copilot agent session in
  the repository; ask the question above and watch for the python call and
  its compact JSON result.

## Troubleshooting

- **Skill not picked up** - supported locations depend on the surface: use
  the setup guide for your surface rather than assuming a personal skill
  reaches a cloud session (cloud sandbox personal skills come from
  `.copilot/skills` in your dotfiles repository).
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.

## Uninstall

Delete `.github/skills/repo-scout/` (or `~/.copilot/skills/repo-scout/`)
and commit the removal.

## Limitations

Document-based: no Copilot surface was driven with repo-scout while
writing this page. IDE support depends on the IDE version. The `scout.py`
commands themselves were executed on Windows 11, Python 3.13 (see
[generic.md](generic.md)).

Sources: https://docs.github.com/en/copilot/concepts/agents/about-agent-skills
(surfaces, project and personal locations, cloud sandbox note, `gh skill`),
https://agentskills.io/specification, read: 2026-11-19.
Status: document-based (not run here).
