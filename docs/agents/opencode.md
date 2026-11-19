# OpenCode

OpenCode (V2) reads Agent Skills from its own directories and from the
Claude Code / `.agents` compatibility locations, and loads `AGENTS.md` as
project instructions. Either path teaches it repo-scout.

## Prerequisites

- Python 3.9 or newer (`python` on Windows, `python3` on Linux/macOS).
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment
  (30 instead of 10 search requests per minute).

## Install (skill folder)

Project scope - lives in the repository, shared with everyone who opens it:

```bash
# bash / zsh
mkdir -p .opencode/skills
cp -r <path-to-clone>/skill .opencode/skills/repo-scout
```

```powershell
# PowerShell
New-Item -ItemType Directory -Force -Path ".opencode\skills" | Out-Null
Copy-Item -Recurse -Force <path-to-clone>\skill .opencode\skills\repo-scout
```

Global scope - every project for your user:
`~/.config/opencode/skills/repo-scout/SKILL.md`. Compatibility locations
are also read, so `~/.claude/skills/repo-scout/` or
`~/.agents/skills/repo-scout/` work too. Config changes apply without a
restart; OpenCode watches the files.

## Install (AGENTS.md alternative)

Paste [`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
into your project's `AGENTS.md`, or into `~/.config/opencode/AGENTS.md` for
global guidance. OpenCode loads the global file first, then every
`AGENTS.md` from the current directory toward the project root, and falls
back to `CLAUDE.md` only where no `AGENTS.md` exists.

## How it runs

In an OpenCode session, ask:

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

OpenCode lists skills with a description to the model, so it can load the
`repo-scout` skill on its own; you can also mention `@repo-scout` in the
prompt. The agent then writes the plan JSON, runs `scout.py` and answers
per the contract in [`skill/SKILL.md`](../../skill/SKILL.md).

## Verify

- Start a session in the project and ask the question above; you should see
  the python command and its compact JSON result before the answer.
- If nothing loads: confirm the file sits at
  `.opencode/skills/repo-scout/SKILL.md` (the skill ID comes from the
  folder name), that the frontmatter has a `description`, and that no
  later source defines the same ID.

## Troubleshooting

- **Shell approval prompts** - to pre-allow only the search command, add a
  narrow rule to `opencode.json(c)` (last matching rule wins; wildcards are
  `*` and `?` over the raw command text):

```jsonc
{
  "permissions": [
    { "action": "shell", "resource": "python *scout.py *", "effect": "allow" }
  ]
}
```

- **python not found** - install Python 3.9+ or use `py`.
- **Rate limits** - 30 per minute authenticated, 10 anonymous. Exit code 3
  means partial results; the answer repeats the warning.
- **PowerShell 5.1 plan files** - BOMs are detected and stripped, so piping
  or `Set-Content -Encoding utf8` both work.

## Uninstall

Delete the skill folder (`.opencode/skills/repo-scout/`,
`~/.config/opencode/skills/repo-scout/`, or the compatibility location you
used) or remove the AGENTS.md snippet.

## Limitations

Document-based: no OpenCode session with repo-scout installed was run
while writing this page. The `scout.py` commands themselves were executed
on Windows 11, Python 3.13 (see [generic.md](generic.md)). These notes are
for OpenCode V2; V1 uses different config names.

Sources: https://opencode.ai/docs/skills/ (locations, frontmatter, IDs,
permissions),
https://opencode.ai/docs/instructions/ (AGENTS.md, CLAUDE.md fallback),
https://opencode.ai/docs/permissions/ (shell rules), read: 2026-11-19.
Status: document-based (not run here).
