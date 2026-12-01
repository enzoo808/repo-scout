# Generic: any agent with shell access (or no agent at all)

repo-scout is a plain Python CLI. Your agent needs exactly one capability:
run a shell command and read its output. If it can do that - or if you are
the one typing - this page is all you need.

Everything below was executed on this machine (Windows 11, Python 3.13,
`gh` authenticated) in a fresh clone of this repository on 2026-11-19;
PowerShell 5.1 and bash (Git Bash) variants were both run.

## Prerequisites

- Python 3.9 or newer: `python` on Windows (or the `py` launcher),
  `python3` on Linux and macOS. Standard library only.
- Optional: `gh` logged in or `GH_TOKEN`/`GITHUB_TOKEN` in the
  environment. With it, 30 search requests per minute; without it 10 per
  minute and the plan shrinks to fit. Nothing else is needed - no install
  step, no dependencies.

## Run a search

1. Get the script (any location works; this is also the `skill/` folder
   from the repository):

```bash
# bash / zsh
git clone https://github.com/enzoo808/repo-scout.git
cd repo-scout
python skill/scout.py --version
```

```powershell
# PowerShell
git clone https://github.com/enzoo808/repo-scout.git
cd repo-scout
python skill\scout.py --version
```

2. Write a small plan JSON - what you are looking for, up to 6 varied
   queries, optional must/avoid keywords - and pipe it in:

```bash
# bash / zsh
echo '{"intent":"CLI that converts markdown to PDF with custom fonts","queries":[{"keywords":"markdown pdf converter font","language":"python"},{"keywords":"markdown to pdf cli","topic":"markdown"}],"must":["font"],"avoid":["windows only"]}' \
  | python skill/scout.py --plan - --depth quick
```

```powershell
# PowerShell
'{"intent":"CLI that converts markdown to PDF with custom fonts","queries":[{"keywords":"markdown pdf converter font","language":"python"},{"keywords":"markdown to pdf cli","topic":"markdown"}],"must":["font"],"avoid":["windows only"]}' |
  python skill\scout.py --plan - --depth quick
```

   Or save it to a file and pass `--plan plan.json`. One compact JSON
   comes out: `meta` (what happened) and `cands` (the candidates, already
   filtered, scored and capped at 8,000 characters). A live run of exactly
   the command above on 2026-11-19 finished in 6.6 s with 19 requests, 2
   queries x 3 star tiers, 10 candidates, exit code 0.

3. Turn the JSON into the answer (this is the step your agent does): line 1
   `REUSE`, `ADAPT` or `BUILD` plus a one-sentence reason; then up to 8
   repositories copied verbatim from the JSON, one per line, each starting
   with its full `https://github.com/<owner>/<repo>` link
   (`stars | language | last push | licence - why it fits`); last line the
   coverage caveat from `meta`. The full contract, including the
   no-invention rule, is [`skill/SKILL.md`](../../skill/SKILL.md).

## Teach any agent in one paragraph

Point your agent at
[`integrations/agents-md/AGENTS.snippet.md`](../../integrations/agents-md/AGENTS.snippet.md),
or paste it into whatever instruction file your tool reads. Tools with a
native Agent Skills layer do not even need that - see the
[index](README.md) for the per-tool pages.

## Flags

`--depth quick|deep` (quick keeps the first 4 queries, deep runs all 6),
`--offline` (synthetic fixtures, for tests), `--no-cache` (cache fully
disabled), `--max-chars N`, `--version`, `--help`.

## Exit codes

`0` ok - an empty result is still ok, the answer is then `BUILD`.
`2` bad plan JSON (fix it and rerun once).
`3` rate-limited, partial results - repeat the warning from `meta.w`.
`4` no search request succeeded - say the search could not run; do not
answer from memory.

## Troubleshooting

- **python not found** - try `py` (Windows) or `python3` (Linux/macOS);
  Python 3.9 or newer is required.
- **Rate limits** - GitHub search allows 30 requests/minute authenticated
  and 10/minute anonymous ([`docs/api-notes.md`](../api-notes.md)). The
  script reads `x-ratelimit-*` and drops tiers before the run starts
  (B, then A, never the lowest-star tier).
- **Partial results** - see exit code 3 above; the dropped tiers are named
  in the warning and must appear in the answer's caveat line.
- **PowerShell 5.1** - piping a plan (`--plan -`) or writing it with
  `Set-Content -Encoding utf8` adds a UTF-8 or UTF-16 BOM; the script
  detects and strips it (both were tested here).
- **`gh` not logged in** - `gh auth login`, or export `GH_TOKEN`; without
  either it still works, unauthenticated.
- **No network at all** - the script exits with the no-search code above;
  `--offline` runs the same pipeline on synthetic fixtures.

## Uninstall

Delete the folder. There is no install: no packages, no registry, no
config. The cache lives in your OS user cache directory
(`repo-scout` under `%LOCALAPPDATA%`, `XDG_CACHE_HOME` or `~/.cache`) and
can be deleted at any time.

## Limitations

Search quality was not evaluated end to end with a live agent session
(`evals/RESULTS.md`); what was verified here is the CLI itself, on one
machine. Linux and macOS paths use the same commands but were not executed
on this machine - only the bash variants above were, under Git Bash.

Sources: this repository - [`skill/SKILL.md`](../../skill/SKILL.md),
[`docs/api-notes.md`](../api-notes.md), https://github.com/enzoo808/repo-scout -
read: 2026-11-19.
Status: tried - every command in the PowerShell and bash blocks above was
run on this machine on 2026-11-19 and returned exit code 0.
