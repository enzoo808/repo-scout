# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
