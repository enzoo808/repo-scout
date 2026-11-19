# Gemini CLI

Gemini CLI supports Agent Skills (`SKILL.md` folders) with an activation
consent step, and reads `GEMINI.md` context files. Note the 2026 status of
this product before installing.

> Since 2026-06-18, individual (unpaid / Google One) access moved to the
> Antigravity CLI; Gemini CLI is maintained for Gemini Code Assist
> Standard/Enterprise and legacy paid API keys. Verify which CLI you
> actually have before following this page.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install (skill folder)

Workspace scope (this repository, needs the folder to be trusted):

```bash
# bash / zsh
mkdir -p .gemini/skills
cp -r <path-to-clone>/skill .gemini/skills/repo-scout
```

```powershell
# PowerShell
New-Item -ItemType Directory -Force -Path ".gemini\skills" | Out-Null
Copy-Item -Recurse -Force <path-to-clone>\skill .gemini\skills\repo-scout
```

User scope: `~/.gemini/skills/repo-scout/SKILL.md` (no trust prompt).
Gemini CLI also discovers the `.agents/skills` alias. Workspace skills load
only when the folder is marked trusted: run `/trust` and restart if the
skill does not appear. `SKILL.md` must start with the `---` frontmatter
(`name`, `description`) as the very first thing in the file.

## Install (AGENTS.md alternative)

Gemini CLI reads `GEMINI.md` context files; `AGENTS.md` can be added to the
context file list in `~/.gemini/settings.json`, then the shared snippet from
[`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
works as-is:

```json
{ "context": { "fileName": ["AGENTS.md", "GEMINI.md"] } }
```

## How it runs

Ask in a session:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Gemini identifies the request against the skill's description and calls
its skill-activation tool; you confirm with `y`. The agent then runs
`scout.py` and answers per the contract in [`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- `/skills list` shows `repo-scout`; `/skills reload` refreshes without a
  restart.
- Ask the question above; you should see the python call, a compact JSON,
  then the answer.

## Troubleshooting

- **Skill not listed** - run `/trust` (workspace skills only), check the
  layout `.gemini/skills/repo-scout/SKILL.md` (one directory deep, exact
  capitalisation), and the frontmatter (`name`, `description`, first thing
  in the file).
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **python not found** - install Python 3.9+ or use `py`.

## Uninstall

Delete `.gemini/skills/repo-scout/` (or `~/.gemini/skills/repo-scout/`),
or run `gemini skills uninstall repo-scout`.

## Limitations

Document-based: Gemini CLI is not installed on the machine these docs were
verified on, and the product transition above may have changed details
since the pages were read. The `scout.py` commands themselves were executed
on Windows 11, Python 3.13 (see [generic.md](generic.md)).

Sources: https://github.com/google-gemini/gemini-cli (README: status,
docs links, `gemini skills` commands),
https://geminicli.com/docs/cli/tutorials/skills-getting-started (skill
layout, trust, consent, `/skills list`),
https://geminicli.com/docs/cli/gemini-md (context files,
`context.fileName`), read: 2026-11-19.
Status: document-based (not run here).
