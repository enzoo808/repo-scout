# Claude Code

Claude Code follows the open [Agent Skills](https://agentskills.io)
standard, so repo-scout installs as a skill folder. Claude Code reads the
folder's `SKILL.md`, and when your request matches its description it writes
the search plan, runs `scout.py`, and answers in 12 lines or fewer.

## Prerequisites

- Python 3.9 or newer on PATH (`python`, or `py` on Windows).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install

Personal scope - available in all your projects:

```bash
# bash / zsh
git clone https://github.com/enzoo808/repo-scout.git
mkdir -p ~/.claude/skills/repo-scout
cp -r repo-scout/skill/. ~/.claude/skills/repo-scout/
```

```powershell
# PowerShell
git clone https://github.com/enzoo808/repo-scout.git
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills\repo-scout" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill\* "$env:USERPROFILE\.claude\skills\repo-scout"
```

No git? Use the green **Code** button > **Download ZIP** and copy its skill folder.

Re-running either block replaces the files in place; it never creates
`~/.claude/skills/repo-scout/repo-scout`.

Project scope - shared with everyone working in one repository: copy the
same folder to `<your-project>/.claude/skills/repo-scout/` and commit it.

## How it runs

In a Claude Code session, describe what you are about to build:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Claude Code loads the skill (you can also invoke `/repo-scout` directly),
then you should see it run a `python .../scout.py --plan ...` command, read
the compact JSON, and answer with a `REUSE`, `ADAPT` or `BUILD` verdict plus
real repository lines and a coverage caveat. The full contract is in
[`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- `claude --version` prints a version (2.1.258 was present on the machine
  these docs were verified on).
- Ask the question above in any project. The python call and its compact
  JSON result should appear before the answer.
- Skill not loading? Check the layout is exactly
  `~/.claude/skills/repo-scout/SKILL.md` (or `.claude/skills/...` in a
  project) and that `SKILL.md` starts with the `---` frontmatter.

## Troubleshooting

- **Permission prompt for the python command** - expected in Manual mode.
  Approve once, choose "Yes, and don't ask again", or pre-allow a narrow
  prefix in `.claude/settings.json`, adjusting the path to what you see in
  the prompt (Bash and PowerShell rules use the same shape):

```json
{ "permissions": { "allow": ["Bash(python *repo-scout/scout.py *)"] } }
```

- **python not found** - install Python 3.9+ or use `py`.
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **PowerShell 5.1** - piping a plan (`--plan -`) or writing it with
  `Set-Content -Encoding utf8` adds a UTF-8 or UTF-16 BOM; `scout.py`
  detects and strips it, so both paths work.
- **`gh` not logged in** - run `gh auth login`, or export `GH_TOKEN`.

## Uninstall

Delete `~/.claude/skills/repo-scout/` (or the project's
`.claude/skills/repo-scout/`).

## Limitations

No Claude Code session with repo-scout installed has been evaluated end to
end (`evals/RESULTS.md`). These steps are from the official documentation;
the `scout.py` commands themselves were executed on Windows 11, Python 3.13
(see [generic.md](generic.md)).

Sources: https://github.com/anthropics/claude-code (README, links to the
docs domain), https://code.claude.com/docs/en/skills,
https://code.claude.com/docs/en/memory (AGENTS.md and `@AGENTS.md` import),
https://code.claude.com/docs/en/permissions, read: 2026-11-19.
Status: document-based (not run here); the only local check was
`claude --version`.
