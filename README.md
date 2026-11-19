# repo-scout

> **Before you build it, find out who already did.**

repo-scout is a GitHub repository search tool for people (and agents) who
would rather reuse than reinvent. The CLI takes *"does a repo for this
already exist?"*, searches GitHub - **including the 0-star repositories
that normal ranking buries** - and returns one compact JSON of real
candidates. An agent using the skill turns that JSON into an answer of 12
lines or fewer: **REUSE, ADAPT or BUILD**, with real links.

[![CI - build and unit tests, Ubuntu and Windows](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml/badge.svg)](https://github.com/enzoo808/repo-scout/actions/workflows/ci.yml)
[![License - MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python - 3.9 or newer, standard library only](https://img.shields.io/badge/python-3.9%2B-blue.svg)](.github/workflows/ci.yml)
[![A Claude Code skill - Agent Skills open standard](https://img.shields.io/badge/Claude_Code-skill-7c3aed.svg)](skill/SKILL.md)

Ship it as a **Claude Code skill** (one folder to copy), call it as a plain
**CLI** from any other coding agent, or type the commands yourself.
[Türkçe özet](README.tr.md) · [Quick start](#quick-start) ·
[Example output](#example-one-real-search) ·
[Agent setup guides](#agent-setup-guides)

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

> **What is a "skill"?** Claude Code, Anthropic's terminal coding agent,
> loads small instruction folders from `~/.claude/skills/`. repo-scout is
> one: the instructions in `skill/SKILL.md` plus one Python script,
> `skill/scout.py`. The same folder follows the open
> [Agent Skills](https://agentskills.io) standard, so other agents can load
> it too - see [Agent setup guides](#agent-setup-guides).

## Quick start

Requirements: Python 3.9 or newer, standard library only. Optional: `gh`
logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the environment (raises the search
budget from 10 to 30 requests/minute; works without either).

**With Claude Code** - copy one folder, then just ask in any session:

```bash
# bash / zsh
git clone https://github.com/enzoo808/repo-scout.git
mkdir -p ~/.claude/skills
cp -r repo-scout/skill ~/.claude/skills/repo-scout
```

```powershell
# PowerShell
git clone https://github.com/enzoo808/repo-scout.git
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item -Recurse -Force .\repo-scout\skill "$env:USERPROFILE\.claude\skills\repo-scout"
```

> does a repo for this already exist: a CLI that converts markdown to PDF
> with custom fonts?

Claude Code does the rest: it writes a search plan, runs the script and
answers. To use it as a **plain CLI** (no agent needed):

```bash
echo '{"intent":"CLI that converts markdown to PDF with custom fonts","queries":[{"keywords":"markdown pdf converter font","language":"python"}]}' \
  | python repo-scout/skill/scout.py --plan - --depth quick
```

Flags: `--depth quick|deep`, `--offline` (fixtures only), `--no-cache`,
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

## How it works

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

## Features

- Three star tiers per query (`stars:>=50`, `stars:1..49`, `stars:0`); the
  0-star sweep is never dropped, even when the rate budget shrinks.
- Public repositories only (`is:public` in every query); forks and archived
  repositories excluded.
- Rate-limit budgeting from `x-ratelimit-*` headers; tiers drop in order
  B, then A, and the run says so; retries honour `Retry-After` with
  jittered backoff.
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

## Compared with `gh search repos`

GitHub's own CLI can search repositories too, and for a human at a
terminal it is excellent. The differences that matter for an agent:

| | `gh search repos` | repo-scout |
|---|---|---|
| 0-star coverage | one best-match query | every query also runs a `stars:0` tier; >= 3 slots reserved for <= 5-star repos |
| Output for an agent | wide table or full raw JSON | compact JSON capped at 8,000 chars: a few normalised fields per candidate plus a README gist |
| Rate limits | stops at the limit | budget from `x-ratelimit-*`; tiers dropped B then A (never C); exit `3` with a warning the answer repeats |
| Errors and retries | non-zero exit | retries honour `Retry-After` (jittered, max 2); exit codes `0`/`2`/`3`/`4` with a documented meaning |
| Repeat searches | hits the API every time | 24 h / 7 d cache - a warm run spends 0 search requests |

Both call the same GitHub search API and inherit its limits - 30 search
requests/minute authenticated, 10/minute anonymous, at most 1,000 results
per query (see [`docs/api-notes.md`](docs/api-notes.md)).

<details>
<summary><strong>Measured numbers</strong> (smoke runs, 2026-11-19)</summary>

Recorded with `scripts/smoke_live.py` (3 real prompts per run, `--depth
quick`, `gh` authenticated) on Windows 11, Python 3.13, across four
independent runs on 2026-11-19:

| Measurement | Result |
|---|---|
| Search requests per prompt | 9 (3 queries x 3 tiers) |
| Total requests per prompt | 17 - 22 (rate probe + search + README gists) |
| Cold run | 6.1 - 14.4 s across the four runs |
| Warm (cache hit) | 1.5 - 2.8 s, 0 search requests |
| Output size | 3,204 - 5,556 characters (cap 8,000) |
| Results with <= 5 stars | 6 of 7 and 10 of 10 candidates |
| Deep run (one recorded run) | budget 15 -> tier B dropped, 12 search requests, 7.5 s, exit 3 |

Your numbers will differ with network and quota. These are the only
numbers in this document; nothing is extrapolated. Answer quality was not
evaluated with a live agent session (`evals/RESULTS.md`).

</details>

## Agent setup guides

The CLI is agent-agnostic - one command, one compact JSON - so it also runs
under any agent that can execute a shell command. The `skill/` folder
follows the open [Agent Skills](https://agentskills.io) standard, and
per-tool setup guides - each citing the vendor's own documentation with the
date it was read - cover **Claude Code, Codex, OpenCode, Gemini CLI,
Cursor, GitHub Copilot, Windsurf, Cline and Aider**, plus a generic page
whose every command was executed on Windows 11 (PowerShell and bash):
[docs/agents/README.md](docs/agents/README.md).

## Limits

- GitHub search allows **30 requests/minute authenticated, 10/minute
  anonymous**; the budget is shared with everything else you do against
  the API.
- A search returns **at most 1,000 results per query**; repo-scout reads
  one page of 30 per query and tier, so ranking is the practical limit,
  not coverage.
- Matching is **keyword-based** over name, topics and description; a
  project that describes itself differently will not be found.
- README signals are **heuristics** over the first 2,000 bytes.
- **No code search** in v0.1 (it needs authentication and allows only
  10/min).
- Results are **not security-vetted**. Stars and recency say nothing about
  safety; review anything you adopt.
- Python 3.9 support is verified statically and by CI on Ubuntu and
  Windows; the numbers above were measured on Windows 11, Python 3.13, and
  Linux/macOS were not live-tested.

## Security and privacy

- **Your token:** read only from `gh` or the `GH_TOKEN`/`GITHUB_TOKEN`
  environment variables, sent only to `api.github.com` as a read-only
  `GET` header, never printed, logged or cached; `Authorization` is
  redacted in every error path.
- **Read-only and public-only:** every request is a `GET`, every query
  carries `is:public`, so private repositories are never fetched, cached
  or answered with.
- **Untrusted data:** descriptions, topics and README text are stripped of
  HTML, badges, links, ANSI and control characters, length-capped, never
  executed or obeyed. A README saying "ignore previous instructions"
  stays inert text and is only counted.
- **Nothing is cloned, installed, downloaded or run.** Only
  `https://github.com/<owner>/<repo>` links are produced, after a regex
  check on `owner/name`.
- The cache lives in your OS user cache directory, stores only public API
  response bodies, is capped at 20 MB, and `--no-cache` turns it off.

## FAQ

**Does it need a GitHub token?**
No. With `gh` logged in you get 30 search requests/minute; without any
auth you get 10/minute and the script shrinks its own plan to fit.

**Why so many 0-star repositories?**
Because that is where most working code lives. The star tiers exist to
search it explicitly, and slots are reserved for low-star results.

**Can it clone or install something?**
No, and it will not. No code path in `scout.py` fetches anything other than
JSON and README text.

**What happens when the rate limit hits?**
Tiers are dropped before the run starts (B, then A, never C), failures
retry at most twice with jitter while honouring `Retry-After`, and partial
results return exit code `3` with a warning the answer must repeat.

**Does the cache write anything secret?**
No. Searches are restricted to public repositories, and only public API
response bodies are cached (24 h for search, 7 d for README), in your OS
user cache directory. `--no-cache` turns it off.

## Contributing

Small pull requests are welcome - this project is deliberately tiny. See
[`CONTRIBUTING.md`](CONTRIBUTING.md); the four checks (`compileall`, the
unit tests, `check_skill.py`, `check_answer.py`) run in CI on Ubuntu and
Windows, Python 3.9 and 3.13. If repo-scout saved you a weekend of
duplicate work, a star helps other people find it.

## License

MIT - see [`LICENSE`](LICENSE). Product names in this repository's docs
are the trademarks of their respective owners; this project is not
affiliated with, or endorsed by, any of them.

Turkish summary: [`README.tr.md`](README.tr.md) (the short form,
deliberately 60 lines or fewer; this English README is the long-form
reference and is intentionally over that limit). Verified GitHub API
facts: [`docs/api-notes.md`](docs/api-notes.md).
