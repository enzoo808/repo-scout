# Codex (OpenAI Codex CLI)

Codex supports the same open [Agent Skills](https://agentskills.io) format
and also reads `AGENTS.md` for project guidance. Two ways to teach it
repo-scout: copy the skill folder (recommended) or paste the AGENTS.md
snippet.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install (skill folder)

User scope - available in every repository you open:

```bash
# bash / zsh
git clone https://github.com/enzoo808/repo-scout.git
mkdir -p ~/.agents/skills
cp -r repo-scout/skill ~/.agents/skills/repo-scout
```

```powershell
# PowerShell
git clone https://github.com/enzoo808/repo-scout.git
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.agents\skills" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill "$env:USERPROFILE\.agents\skills\repo-scout"
```

Repository scope: put the folder at `.agents/skills/repo-scout/` inside the
repository; Codex scans `.agents/skills` from your working directory up to
the repository root. Restart Codex if a newly installed skill does not show
up.

## Install (AGENTS.md alternative)

Append [`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
to `~/.codex/AGENTS.md` (global guidance, `$CODEX_HOME` if you set it) or to
your project's `AGENTS.md`. Codex concatenates both levels.

## How it runs

In the Codex TUI, run `/skills` to list skills, mention the skill with
`$repo-scout`, or simply ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Codex decides from the skill's description, loads `SKILL.md`, writes the
plan JSON and runs the script. `scout.py` is read-only, so the default
sandbox already covers it; commands outside the sandbox ask for approval
first.

## Verify

- `codex --version` prints a version (not installed on the machine these
  docs were verified on, so this step is from the vendor docs).
- Run `/skills`: `repo-scout` should be listed with its path.
- Ask the trigger question: you should see the python call and a compact
  JSON result before the answer.

## Troubleshooting

- **Skill not listed** - restart Codex (skill changes are detected
  automatically, but the docs recommend a restart when one does not appear);
  check the folder is `repo-scout/SKILL.md` with `name` and `description`
  frontmatter.
- **Approval prompts** - the TUI's "add to allow list" writes a saved rule
  to `~/.codex/rules/default.rules`. Rules are experimental and may change;
  a rule file can also be written by hand. Patterns match literal argument
  prefixes, so the narrow form depends on how your path is spelled:

```python
# ~/.codex/rules/default.rules
prefix_rule(
    pattern = ["python"],
    decision = "prompt",
    justification = "repo-scout search: read-only GitHub GETs",
)
```

  (decisions: `allow`, `prompt`, `forbidden`; the most restrictive wins.
  `codex execpolicy check` tests a rule against a command.)
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **PowerShell 5.1 plan files** - BOMs are detected and stripped, so piping
  or `Set-Content -Encoding utf8` both work.

## Uninstall

Delete `~/.agents/skills/repo-scout/` (or `.agents/skills/repo-scout/` in
the repository) and remove the AGENTS.md snippet if you pasted it. A skill
can also be disabled without deleting it via `[[skills.config]]` in
`~/.codex/config.toml`.

## Limitations

Document-based: no Codex session was run (the CLI is not installed on the
machine these docs were verified on). The `scout.py` commands themselves
were executed on Windows 11, Python 3.13 (see [generic.md](generic.md)).

Sources: https://github.com/openai/codex (README, install),
https://developers.openai.com/codex/build-skills (skill locations and
invocation),
https://learn.chatgpt.com/docs/agent-configuration/agents-md.md (AGENTS.md
discovery),
https://learn.chatgpt.com/docs/agent-configuration/rules.md (rules),
read: 2026-11-19.
Status: document-based (not run here).
