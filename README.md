# repo-scout

**Ask whether somebody already built it, before you build it.** A Claude Code
skill that searches GitHub - including repositories with **0 stars** - and
answers in 12 lines or fewer: reuse, adapt, or build.

## Why

- **Includes the unstarred 90%.** Every query runs three star tiers
  (`stars:>=50`, `stars:1..49`, `stars:0`), and at least 3 result slots are
  reserved for repositories with 5 stars or fewer. Most useful code is unstarred.
- **Cheap and fast.** One script call, one compact JSON capped at 8,000
  characters (about 2,000 tokens). No raw GitHub JSON ever reaches the model,
  no clarifying questions, no browsing.
- **Safe by construction.** Nothing found is cloned, installed or run. Text from
  GitHub is treated as untrusted data: sanitised, length-capped, never obeyed.

## Demo (example - repositories real, answer written by hand)

Prompt: *"a CLI that converts markdown to PDF with custom fonts"*

```text
REUSE - a maintained CLI already renders markdown to PDF with your own CSS.
centricle/markdown2pdf · ★0 · JavaScript · pushed 2026-10 · MIT — themeable CSS, uses your Chrome
nathannncurtis/md-pdf-cli · ★0 · Python · pushed 2026-10 · GPL-3.0 — plain CLI, context menu
teemujonkkari/mistral-orc-cli-pdf-to-markdown · ★0 · Python · pushed 2026-04 · MIT — OCR wrapper CLI
owezzy/pdf-to-markdown-cli · ★0 · Python · pushed 2026-07 · MIT — the other direction, PDF to markdown
caveat: 2 queries, 1 star tier; search budget left 3, tiers A and B dropped.
```

The four repositories are real: a live run on 2026-11-19 found them and the
fields above were verified against the API. The answer text itself is a
hand-written example of the format, **not** captured agent output - no Claude
Code session with the skill installed has been evaluated yet (see
`evals/RESULTS.md`). The last line shows what a nearly exhausted quota looks
like: the script dropped the two upper tiers and said so instead of
pretending the sweep was complete.

## Install

Copy one folder. Nothing else.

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

Requirements: Python 3.9 or newer, standard library only. Optionally `gh` (the
GitHub CLI) logged in, or `GH_TOKEN`/`GITHUB_TOKEN` in the environment; without
either it still works, unauthenticated, with a smaller budget.

## Usage

You do not call it yourself - describe what you want and the skill takes over:

> "does a repo for this already exist: a CLI that converts markdown to PDF with
> custom fonts"

> "is there something like a self-hosted RSS reader with a web UI?"

Run the script directly if you want the JSON:

```bash
python ~/.claude/skills/repo-scout/scout.py --plan plan.json --depth deep
```

```json
{"intent":"CLI that converts markdown to PDF with custom fonts",
 "queries":[{"keywords":"markdown pdf converter font","language":"python"},
            {"keywords":"markdown to pdf cli","topic":"markdown"}],
 "must":["font"],"avoid":["windows only"]}
```

Flags: `--depth quick|deep`, `--offline` (fixtures only), `--no-cache`,
`--max-chars N`, `--version`, `--help`.
Exit codes: `0` ok (an empty result is still ok - the answer is then `BUILD`),
`2` bad input, `3` rate-limited with partial results, `4` no search request
succeeded (say the search could not run; do not answer from memory).

Windows PowerShell 5.1 note: piping a plan (`--plan -`) or writing it with
`Set-Content -Encoding utf8` adds a UTF-8/UTF-16 BOM; `scout.py` detects and
strips it, so both input paths work.

## How it works

```text
 you                 Claude Code                    scout.py                GitHub
 ---- ------------------------------------ -------------------------- -----------
 need  -->  write plan JSON (intent,         -->  1 page per query      -->  search
            3-6 queries, must/avoid)              x 3 star tiers             repos
                                                  A >=50 B 1-49 C 0         is:public
                                                  push window, filters      fork:false archived:false
                                            <--  normalise 9 fields    <--
                                                  score (deterministic)
                                                  >=3 low-star slots
                                            -->  README gist for top 12 -->  raw README
                                            <--  ONE compact JSON <= 8,000 chars
 answer <= 12 lines  <-- verdict + repos  <--
```

Nothing in the middle is decided by a network call you cannot see: scoring is
deterministic, so the same plan gives the same ranking.

## Token and speed

Measured with `scripts/smoke_live.py` on 2026-11-19: 3 real prompts,
`--depth quick` (3 queries each), authenticated with the `gh` CLI, Windows 11,
Python 3.13, cache cold (`--no-cache`) and then warm. These are the only numbers
in this document.

| Measurement | Result |
|---|---|
| Quick run, search requests | 9 (3 queries x 3 tiers) |
| Quick run, total requests (probe + README gists) | 17 - 22 |
| Quick run, cold elapsed | 6.6 s, 6.1 s, 12.3 s (median 6.6 s) |
| Quick run, cache hit: search requests | 0 |
| Quick run, cache hit: elapsed | 2.2 s, 1.5 s, 1.6 s (median 1.6 s) |
| Output size | 3,204 - 5,556 characters (cap 8,000) |
| Results with <= 5 stars | 6 of 7 and 10 of 10 candidates |
| Deep run, planned search requests | 18 (6 queries x 3 tiers) |
| Deep run, one cold measurement | budget left 15 -> tier B dropped, 12 requests, 7.5 s, exit 3 |

Targets were 15 s cold and 3 s cached; both were met on this machine. Your
numbers will differ with network and quota.

## Limits

- A GitHub search returns **at most 1,000 results per query**; we read one page
  of 30 per query and tier, so ranking is the practical limit, not coverage.
- Everything is **keyword matching** over name, topics and description. A project
  that describes itself differently will not be found.
- README signals are **heuristics**: the first 2,000 bytes, a gist from the first
  real paragraph, flags for an install or usage section and code-block count.
- **No code search** in v0.1 (it needs authentication and allows only 10/min).
- Results are **not security-vetted**. Star count and recency say nothing about
  whether code is safe; review anything you adopt.
- Search budget is shared with everything else you do against the API. When it
  is short, tiers are dropped B, then A, and the caveat says so.

## Safety model

- Text from GitHub is **data**. Descriptions, topics and README gists are
  stripped of HTML, badges, links, ANSI escapes and control characters, and
  length-capped. A README saying "ignore previous instructions" stays inert text
  and is only counted.
- **Nothing is cloned, installed, downloaded or run.** Only
  `https://github.com/<owner>/<repo>` links are produced, after a regex check on
  `owner/name`.
- **No token is read from disk.** Authentication order: `gh api` (when
  `gh auth status` succeeds), then `GH_TOKEN`/`GITHUB_TOKEN` from the
  environment, then unauthenticated. Tokens are never printed, logged or cached,
  and `Authorization` is redacted in every error path.
- Only `api.github.com` is contacted. Read-only; no write requests anywhere.
- The answer may only name repositories present in the script's JSON, copied
  verbatim. No invention, no memory fill-in.

## FAQ

**Does it need a GitHub token?**
No. With `gh` logged in you get 30 search requests/minute; without any auth you
get 10/minute and the script shrinks its own plan to fit.

**Why so many 0-star repos?**
Because that is where most working code lives. The star tiers exist to search
them explicitly, and 3 slots are reserved for repositories under 6 stars.

**Can it clone or install something?**
No, and it will not. There is no code path in `scout.py` that fetches anything
other than JSON and README text.

**What happens when the rate limit hits?**
Tiers are dropped before the run starts (B, then A, never C), failures retry at
most twice with jitter while honouring `Retry-After`, partial results are
returned with exit code 3 and a warning the answer must repeat.

**Does caching write anything secret?**
No. Searches are restricted to public repositories (`is:public`), and only
public API response bodies (24 h for search, 7 d for README) are cached, in
your OS user cache directory, capped at 20 MB. `--no-cache` turns it off.

## Roadmap

- Code search behind a flag, for "who implements this exact function".
- Licence filtering as a plan field, not just a scoring bonus.
- Release and language-level signals (last tag, maintenance activity).
- Optional local-only history of past verdicts to spot repeats.

## Contributing

See `CONTRIBUTING.md`. In short: standard library only, keep the output small,
run `python -m unittest discover -s tests -t .`, `python tools/check_skill.py`
and `python tools/check_answer.py` before opening a pull request.

## License

MIT - see `LICENSE`.

Turkish summary: `README.tr.md` (the short form, deliberately 60 lines or
fewer; this English README is the long-form reference and is intentionally
over that limit). Verified GitHub API facts: `docs/api-notes.md`.
