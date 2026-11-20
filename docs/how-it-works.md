# How repo-scout works

[Back to the README](../README.md)

```mermaid
flowchart LR
    you["You describe what<br/>you want to build"] --> plan["Your agent writes a<br/>plan JSON (2-6 queries)"]
    plan --> search["scout.py searches GitHub:<br/>3 star tiers per query,<br/>public repositories only"]
    search --> pick["filter + deterministic score,<br/>3 slots for low-star repos,<br/>README gist for the top ones"]
    pick --> json["one compact JSON<br/>(cap: 8,000 characters)"]
    json --> answer["answer in 12 lines or fewer:<br/>REUSE / ADAPT / BUILD"]
```

*One search, start to finish. Every request is a read-only `GET` to
`api.github.com`, restricted to public repositories (`is:public`).*

Nothing in the middle is decided by a network call you cannot see: scoring
is deterministic, so the same plan gives the same ranking, and the answer
may only name repositories that came back in the JSON - copied verbatim,
never invented, never filled in from memory.

## Why

Somebody probably already built the thing you are about to build - maybe
exactly right, maybe as a small repository nobody noticed yet. GitHub's
search sorts by best match, which quietly favours popular repositories, so
the long tail stays invisible. repo-scout is built to see that long tail:

- Every query runs **three star tiers** - `stars:>=50`, `stars:1..49` and
  `stars:0` - so unstarred repositories are always searched, and at least 3
  result slots are reserved for repositories with 5 stars or fewer.
- One script call returns **one compact JSON** (capped at 8,000
  characters), so an AI agent reads the answer without burning tokens on
  raw GitHub pages, asking questions back, or browsing.
- **Safe by construction:** nothing found is cloned, installed or run.
  Everything read from GitHub is treated as untrusted data.

## What is a "skill"?

Claude Code, Anthropic's terminal coding agent, loads small instruction
folders from `~/.claude/skills/`. repo-scout is one: the instructions in
`skill/SKILL.md` plus one Python script, `skill/scout.py`. The same folder
follows the open [Agent Skills](https://agentskills.io) standard, so other
agents can load it too - see [Agent setup guides](agents/README.md).

## Features

- Three star tiers per query (`stars:>=50`, `stars:1..49`, `stars:0`); the
  0-star sweep is never dropped, even when the rate budget shrinks.
- Public repositories only (`is:public` in every query); forks and archived
  repositories excluded.
- Rate-limit budgeting from `x-ratelimit-*` headers; tiers drop in order
  B, then A, and the run says so; retries honour `Retry-After` with
  jittered backoff.
- If every query comes back empty, one broadened retry (first 3 words of
  the longest query, no language/topic) runs on as many star tiers as the
  budget allows (B, then A dropped, never C); its results are marked
  `meta.fb` so the answer can caveat them, and a skipped retry says so
  in the warnings.
- Deterministic scoring (name, topics, description, recency, licence,
  small star bonus) with at least 3 slots reserved for repositories with
  5 stars or fewer.
- A README gist for the top candidates, stripped of HTML, badges, links,
  ANSI escapes and control characters.
- 24 h search / 7 d README cache in your OS user cache directory (20 MB
  cap); a cache hit spends 0 search requests. `--no-cache` disables it.
- Exit codes with a documented meaning, so the answer can be honest about
  what actually happened.
- Standard library only, one file to install, no dependencies, no
  telemetry - only `api.github.com`.

## CLI

```bash
echo '{"intent":"CLI that converts markdown to PDF with custom fonts","queries":[{"keywords":"markdown pdf converter font","language":"python"}]}' \
  | python repo-scout/skill/scout.py --plan - --depth quick
```

Flags: `--depth quick|deep`, `--offline` (fixtures only; run it from a
clone, which contains `tests/fixtures/`), `--no-cache`,
`--max-chars N`, `--version`, `--help`. Exit codes: `0` ok (an empty
result is still ok - the answer is then `BUILD`), `2` bad input, `3`
rate-limited with partial results, `4` no search request succeeded (the
answer then says the search could not run; it never guesses).

Windows PowerShell 5.1 note: piping a plan (`--plan -`) or writing it with
`Set-Content -Encoding utf8` adds a UTF-8/UTF-16 BOM; `scout.py` detects and
strips it, so both input paths work.

## Example: one real search

Prompt: *"a CLI that converts markdown to PDF with custom fonts"*, run as
above on 2026-11-19. The skill answers (answer text written by hand to show
the format; no Claude Code session has been evaluated - see
`evals/RESULTS.md`; every repository below came from the live output):

```text
REUSE - maintained CLIs already render Markdown to PDF; one matches the VS Code extension look.
onsen-ai/markdown-pdf-skill · ★0 · JavaScript · pushed 2026-07 · MIT — same parser and CSS as the yzane extension, your Chrome
AmirYunus/Convert-Markdown-Files-to-PDF-Format · ★0 · Python · pushed 2026-03 · MIT — single and batch conversion, WeasyPrint with fallback
jy02140251/markdown-to-pdf · ★2 · pushed 2026-02 — custom themes, code highlighting and a table of contents
nathannncurtis/md-pdf-cli · ★0 · Python · pushed 2026-10 · GPL-3.0 — CLI conversion with Windows right-click menu
caveat: 2 queries x 3 star tiers, 6 search requests, search budget 30 left.
```

<details>
<summary><strong>Real script output</strong> - live run 2026-11-19, shortened</summary>

The script prints one compact JSON. Shortened here: 2 of the 10
candidates, the README-gist blocks (`rm`) removed; everything else exactly
as printed. Fields: `r` repository, `s` stars, `sc` score, `tier` the star
band that found it, `d` description, `l` language, `lic` licence, `p` last
push, `t` topics, `u` link; `meta` reports what happened.

```json
{"cands":[{"d":"Render Markdown to PDF matching the yzane Markdown-PDF VS Code extension \u2014 with Mermaid diagrams and embedded charts. CLI + AI-agent skill.","l":"JavaScript","lic":"MIT","p":"2026-07","r":"onsen-ai/markdown-pdf-skill","s":0,"sc":20.644,"t":["ai-skill","claude-code","cli","markdown","markdown-to-pdf"],"tier":"C","u":"https://github.com/onsen-ai/markdown-pdf-skill"},{"d":"Markdown to PDF from the command line. Right-click context menu integration.","l":"Python","lic":"GPL-3.0","p":"2026-10","r":"nathannncurtis/md-pdf-cli","s":0,"sc":18.722,"t":["cli","markdown","pdf","python","windows"],"tier":"C","u":"https://github.com/nathannncurtis/md-pdf-cli"}],"intent":"CLI that converts markdown to PDF with custom fonts","meta":{"auth":"gh","ch":0,"depth":"quick","ms":6392,"q":2,"req":19,"rr":30,"tiers":"ABC","truncated":false,"w":[]}}
```

The full output was 5,319 characters (cap 8,000), took 6.6 s cold with 19
requests, and exited `0`.

</details>

## Other agents

The CLI is agent-agnostic - one command, one compact JSON - so it also runs
under any agent that can execute a shell command. The `skill/` folder
follows the open [Agent Skills](https://agentskills.io) standard, and
per-tool setup guides - each citing the vendor's own documentation with the
date it was read - cover **Claude Code, Codex, OpenCode, Gemini CLI,
Cursor, GitHub Copilot, Windsurf, Cline and Aider**, plus a generic page
whose every command was executed on Windows 11 (PowerShell and bash):
[Agent setup guides](agents/README.md).
