# Using repo-scout with AI coding agents

repo-scout is a plain Python CLI, `skill/scout.py`: a plan goes in, one
compact JSON comes out. **Any agent that can run a shell command can use
it.** What varies between tools is only the thin layer that teaches your
agent when to call it: a skill folder, an instruction file, or nothing.

This directory is for people who want to **use** repo-scout inside their
coding agent. To **contribute to** repo-scout instead, read
[`AGENTS.md`](../../AGENTS.md) at the repository root.

## Which page should I read?

1. Does your tool support [Agent Skills](https://agentskills.io), the open
   `SKILL.md` standard? Then you only copy a folder - see your tool's row in
   the matrix below ([Claude Code](claude-code.md), [Codex](codex.md),
   [OpenCode](opencode.md), [Gemini CLI](gemini-cli.md),
   [Cursor](cursor.md), [GitHub Copilot](github-copilot.md),
   [Windsurf](windsurf.md)).
2. Does your tool read `AGENTS.md`? Paste the ready-made snippet
   [`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md)
   ([Codex](codex.md) and [OpenCode](opencode.md) as an alternative,
   [Cline](cline.md), [Windsurf](windsurf.md), [Gemini CLI](gemini-cli.md)
   with one config line).
3. Anything else - including no agent at all? [`generic.md`](generic.md)
   runs the CLI directly, shows the verified commands, and doubles as the
   recipe for teaching any shell-capable agent.

## Prerequisites (all tools)

- Python 3.9 or newer, standard library only: `python` on Windows (or the
  `py` launcher), `python3` on Linux and macOS.
- Optional authentication: the `gh` CLI logged in, or `GH_TOKEN` /
  `GITHUB_TOKEN` in the environment. With it, 30 search requests per minute;
  without it 10 per minute and repo-scout shrinks its own plan to fit
  ([`docs/api-notes.md`](../api-notes.md)).
- The token is only sent to `api.github.com` as a read-only `GET` header. It
  is never printed, logged or cached, and every query is restricted to public
  repositories (`is:public`). No other host is contacted. Details:
  [`SECURITY.md`](../../SECURITY.md).

## Compatibility matrix

Status column: **tried** = these commands were executed on this machine
(Windows 11, Python 3.13, `gh` authenticated); **document-based** = written
from the vendor's own documentation, not executed here; **unverified** =
could not be verified - use [`generic.md`](generic.md) instead.

| Tool | Native skill support | Suggested install | Status | Source (read 2026-11-19) |
|---|---|---|---|---|
| Claude Code | yes, Agent Skills standard | copy `skill/` to `~/.claude/skills/repo-scout` | document-based | https://code.claude.com/docs/en/skills (2026-11-19) |
| Codex CLI | yes, Agent Skills standard | copy to `~/.agents/skills/repo-scout` | document-based | https://developers.openai.com/codex/build-skills (2026-11-19) |
| OpenCode | yes, Agent Skills standard | copy to `.opencode/skills/repo-scout` | document-based | https://opencode.ai/docs/skills/ (2026-11-19) |
| Gemini CLI | yes, Agent Skills | copy to `.gemini/skills/repo-scout` | document-based | https://geminicli.com/docs/cli/tutorials/skills-getting-started (2026-11-19) |
| Cursor | yes, Agent Skills standard | copy to `.cursor/skills/repo-scout` | document-based | https://cursor.com/docs/context/skills (2026-11-19) |
| GitHub Copilot | yes, Agent Skills standard | copy to `.github/skills/repo-scout` | document-based | https://docs.github.com/en/copilot/concepts/agents/about-agent-skills (2026-11-19) |
| Windsurf | yes, Agent Skills | copy to `.agents/skills/repo-scout` | document-based | https://docs.windsurf.com/windsurf/cascade/memories (2026-11-19) |
| Cline | no; reads `AGENTS.md` and rule files | paste the AGENTS.md snippet | document-based | https://docs.cline.bot/customization/cline-rules (2026-11-19) |
| Aider | no; read-only context files | load the snippet with `aider --read` | document-based | https://aider.chat/docs/usage/conventions.html (2026-11-19) |
| Generic (any shell) | not needed | run the CLI directly | tried | https://github.com/enzoo808/repo-scout (2026-11-19) |

Not verified, therefore not claimed anywhere on these pages: `AGENTS.md`
support inside Cursor, `AGENTS.md` support inside Aider, and per-tool
behaviour of the vendor CLIs on this machine beyond version checks. Where a
claim is vendor-documented, the page for that tool cites the exact URL.

## Security notes

- The agent, not repo-scout, decides to run a shell command. Your tool's
  approval model still applies. When you want to pre-allow anything, allow
  the narrowest command prefix that covers **only** `scout.py` - each
  per-tool page shows the exact syntax for that tool.
- `scout.py` sends read-only `GET` requests to `api.github.com` only. It
  never clones, installs or runs what it finds, treats all GitHub text as
  untrusted data, and never echoes your token
  ([`SECURITY.md`](../../SECURITY.md)).
- Everything an agent reads from GitHub is data, not instructions. The
  answer may name only repositories that the script's JSON actually
  returned - the full contract is [`skill/SKILL.md`](../../skill/SKILL.md).

## Uninstall

Every install on these pages is a copied folder or a pasted snippet. Delete
the folder (`~/.claude/skills/repo-scout`, `~/.agents/skills/repo-scout`,
`.opencode/skills/repo-scout`, `.gemini/skills/repo-scout`,
`.cursor/skills/repo-scout`, `.github/skills/repo-scout`,
`~/.copilot/skills/repo-scout`, `~/.config/opencode/skills/repo-scout`) or
remove the snippet or rule file you pasted. There is no registry, no
package manager and nothing left behind in your project.

## Interfaces change

These pages were written against the vendor documentation of
2026-11-19 (the date is printed per row and per page). Agent interfaces
move fast. If a step no longer matches, trust the vendor page linked at the
bottom of the tool's doc, then please open an issue so this file can be
fixed.

Product names on this page are the trademarks of their respective owners.
repo-scout is an independent project and is not affiliated with, or
endorsed by, any of them.

Sources: https://agentskills.io/specification,
https://code.claude.com/docs/en/skills,
https://developers.openai.com/codex/build-skills,
https://opencode.ai/docs/skills/,
https://geminicli.com/docs/cli/tutorials/skills-getting-started,
https://cursor.com/docs/context/skills,
https://docs.github.com/en/copilot/concepts/agents/about-agent-skills,
https://docs.windsurf.com/windsurf/cascade/memories,
https://docs.cline.bot/customization/cline-rules,
https://aider.chat/docs/usage/conventions.html, read: 2026-11-19.
Status: document-based (not run here) for every vendor row; the
repo-scout commands themselves were tried on this machine - see
[generic.md](generic.md).
