# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.3] - 2026-12-01

A maintenance release after the first end-to-end delivery test of the
Agensi listing (2026-11-20): make the shipped files encoding-proof and
give every repository line its full link.

### Fixed

- `skill/SKILL.md` and `skill/scout.py` are now pure ASCII - a
  prophylactic portability measure: the files travel through delivery
  pipelines, consoles and editors with unknown encodings, and one
  `\u2022` escape was turned into a literal character when an agent
  copied the script. The bullet in `scout.py`'s README-gist strip set is
  now built with `chr(0x2022)`. `tools/check_skill.py` fails on any non-ASCII byte in
  `skill/*.md` / `skill/*.py` and on any `\uXXXX` escape in `scout.py`.
- Repository answer lines now start with the full link:
  `https://github.com/owner/name | stars n | lang | pushed YYYY-MM |
  license - why it fits (<= 14 words)`. `tools/check_answer.py` still
  accepts the old dot/star separators and requires the link on
  pipe-format lines.

### Changed

- `evals/answer_cases.json`: good answers in the new line format, the
  old format kept as compatibility cases, new `bad_linkless` negative
  case.
- Version bump to 0.1.3 (issue template placeholder).

## [0.1.2] - 2026-11-20

A maintenance release driven by one real two-problem run: narrow plans
returned nothing, a same-turn retry burned the per-minute budget, and the
final reply drifted from the answer contract.

### Added

- One broadened fallback in `scout.py`: when every planned query returns
  zero candidates and at least one request of budget remains, the run
  retries once with the first 3 words of the longest keyword list (no
  `language`/`topic`) on as many star tiers as the budget allows (B, then
  A dropped, never C). Results are marked `meta.fb` so the answer can
  caveat them; a skipped retry reports the reason (exit `3`). Worst case
  is now 28 requests quick / 34 deep (probe + searches + 3 broadened
  retry + 12 README).
- `tools/check_answer.py` rejects markdown tables: the answer shape is
  the verdict line, repository lines and the caveat. New negative case
  in `evals/answer_cases.json`, two unit tests, and the `evals/RESULTS.md`
  self-test refreshed.

### Changed

- `skill/SKILL.md` contract wording: plans ask for 2-3 broad words per
  query (at least two queries broad); exactly one script call per answer,
  never a same-turn retry - on exit 3 or a budget warning, say the budget
  refills each minute and `gh auth login` / `GH_TOKEN`/`GITHUB_TOKEN`
  raises it from 10 to 30 requests/minute; and the reply is only the
  verdict line, up to 8 repository lines and the caveat line - no tables,
  no extra commentary.
- `--offline` freezes its clock at the fixture vintage so fixture keys
  stay deterministic, and the fixture transport serves an explicit empty
  entry instead of falling back to the default pool, so zero-result
  searches are representable in the offline tests.
- Docs describe the fallback (`how-it-works`, `limits-and-privacy`,
  `faq`, `comparison`), and the AGENTS.md snippet asks for 2-3 broad
  words like SKILL.md. Recorded runs and dated measurements unchanged.

## [0.1.1] - 2026-11-20

Small fixes and documentation; no behaviour change in normal (online) use.

### Fixed

- `redact()` now also masks `github_pat_...` fine-grained tokens in error
  text; the existing `gh[pousr]_` pattern and behaviour are unchanged.
- `--offline` without the fixtures file now prints one clear line to stderr
  (the flag is for development and tests only) and exits 2 instead of
  crashing with a traceback. Online runs and `--offline` with fixtures are
  unchanged.

### Changed

- READMEs are a short showcase; the long-form material moved to
  `docs/how-it-works.md`, `docs/comparison.md`, `docs/limits-and-privacy.md`
  and `docs/faq.md`.
- New `docs/assets/hero.svg`, `docs/assets/terminal.svg` and
  `docs/assets/social-preview.png` for the README and the GitHub social
  preview.
- Claude Code install commands copy the skill folder's contents, so
  re-running them no longer nests `repo-scout/repo-scout`.
- `skill/SKILL.md` words the low-star angle as "lesser-known repositories"
  in the frontmatter description and the intro, and gains the
  `## Requirements` section the distributed package already carries
  (Python 3.9+, `api.github.com`, optional `gh`/`GH_TOKEN`), so the
  repository and the package share one SKILL.md. The "keep low-star
  results visible" rule is unchanged.

## [0.1.0] - 2026-11-19

First release. Python standard library only, one file to install.

### Added

- `skill/SKILL.md` + `skill/scout.py`: a Claude Code skill that answers
  "does a repository for this already exist?" in 12 lines or fewer.
- Three star tiers per query (A `stars:>=50`, B `stars:1..49`, C `stars:0`),
  so unstarred repositories always get searched.
- Deterministic scoring (name x3, topics x2, description x1.5, recency decay,
  licence bonus, small `log(stars)` bonus) with >= 3 slots reserved for
  repositories with 5 stars or fewer.
- Rate-limit budgeting from `x-ratelimit-*` headers, jittered retries honouring
  `Retry-After`, partial results with explicit exit codes.
- 24 h search / 7 d README cache in the OS user cache dir, 20 MB cap,
  `--no-cache`.
- Hard filters (archived, fork, empty repo, 0-star with no description),
  README gist with HTML, badge, link and control-character stripping.
- Offline test suite (unittest), `tools/check_skill.py`,
  `tools/check_answer.py` with 6 answer cases (English and Turkish).

### Fixed (before the first public release)

- `tools/check_answer.py` checks repository names on every line, including
  the verdict line, where an invented name used to slip through (prose
  pairs like "markdown/PDF" are not flagged).
- Response headers from the unauthenticated transport are lower-cased, so
  `Retry-After` and `x-ratelimit-*` are honoured as documented. A rate
  probe that itself gets a 403/429 plans zero search requests instead of
  hammering, and a failed probe means the smaller anonymous budget.
  `--offline` never reads or writes the real cache, so synthetic fixtures
  cannot leak into a later live run.
- Plan input is read as bytes and a UTF-8 or UTF-16 BOM is detected and
  stripped, so `--plan -` and `--plan <file>` work from Windows PowerShell
  5.1 (its pipes, redirects and `Set-Content -Encoding utf8` all add a BOM).
- A successful search that finds nothing exits `0` (the `BUILD` path in
  `SKILL.md`); exit `4` is only returned when no search request succeeded,
  and a rate budget that shrinks the plan to zero queries exits `3`.
- Repository searches are restricted to public repositories (`is:public`
  in every query); a `private` item that somehow reaches the pipeline is
  dropped, so private repositories are never fetched, cached or answered
  with.
