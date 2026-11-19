# GitHub API notes (verified facts)

Recorded: 2026-11-19. Read once, kept here so we never re-fetch. Only
`docs.github.com` and `api.github.com/rate_limit` were contacted, read-only.

## Sources

- <https://docs.github.com/en/rest/search/search?apiVersion=2022-11-28> ("Search repositories")
- <https://docs.github.com/en/search-github/searching-on-github/searching-for-repositories>
- <https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api?apiVersion=2022-11-28>
- <https://docs.github.com/en/rest/repos/contents?apiVersion=2022-11-28>
- Live check: `GET https://api.github.com/rate_limit` (authenticated and unauthenticated)

## Search rate limits (verified, both live and documented)

| Resource | Authenticated | Unauthenticated |
|---|---|---|
| `search` | **30 requests / minute** | **10 requests / minute** |
| `core` | 5,000 / hour | 60 / hour |
| `code_search` | 10 / minute (auth required) | 60 / hour |

Live measurement 2026-11-19: authenticated `search` limit 30, unauthenticated
`search` limit 10, read from `GET /rate_limit`. Docs state the same numbers.

The `x-ratelimit-*` **response headers** are authoritative; docs warn that a
value seen in one response can differ from another and must not be relied on
exactly. We therefore treat `remaining` as a *budget hint*, not a guarantee.

## Behaviour on limit

- Primary limit exceeded -> **403 or 429** with `x-ratelimit-remaining: 0`. Do
  not retry before `x-ratelimit-reset` (UTC epoch seconds).
- Secondary limit exceeded -> **403 or 429** with an explanatory message and
  often a `retry-after` header (seconds). Docs: retry with exponentially
  increasing waits, give up after a fixed number of retries; hammering while
  limited can get the integration banned.
- Concurrency counts as a secondary-limit trigger ("too many concurrent
  requests") - hence the small 4-thread pool.

## Search repositories

`GET /search/repositories?q=...&per_page=...&page=...`

- **At most 1,000 results per query** (hard cap). One page (30) per query tier
  is therefore never a coverage loss for ranking purposes.
- Default sort is best-match. `forks` are **excluded by default** unless
  `fork:true`/`fork:only` is given (see surprises below).

## Qualifiers (verified syntax)

| Qualifier | Verified form |
|---|---|
| stars | `stars:>=50`, `stars:10..20`, `stars:0` |
| pushed | `pushed:>YYYY-MM-DD` (also `>=`) |
| visibility | `is:public`, `is:private` (private matches only what the caller can access) |
| fork | `fork:false`, `fork:true`, `fork:only` |
| archived | `archived:false` |
| in | `in:name`, `in:description`, `in:topics`, `in:readme` (combinable: `in:name,description`) |
| topic | `topic:jekyll` |
| language | `language:php` |
| size | `size:1000`, `size:>=30000`, `size:<50` (KB) |
| license | `license:KEYWORD` |

Free-text keywords are combined with qualifiers in one `q` string, e.g.
`markdown pdf font is:public stars:>=50 fork:false archived:false pushed:>2024-11-19`.
Every scout.py query sends `is:public`, so private repositories are never
fetched, scored or cached, even when the caller is authenticated.

## Surprises that changed the design

1. **Forks are already excluded** unless `fork:true`/`fork:only` appears. We
   still send `fork:false` explicitly so behaviour cannot silently change, and
   keep our own `fork` field check in the normaliser.
2. **`stars:0` matching needs care**: a 0-star repo usually has no description
   at all, so tier-C results are noisy. Added a hard filter dropping 0-star
   repos with an empty description.
3. **Authenticated search is only 30/min, not per-hour.** A deep run (6 queries
   x 3 tiers = 18) fits; quick (12) fits. Unauthenticated (10/min) does *not*
   fit a 12-request quick run, so unauth budgets auto-shrink and tiers drop in
   order B, A - never C.
4. **`x-ratelimit-remaining` can move between regions**, so budget planning
   happens once from the first response, and any later 403/429 is handled by
   retry/backoff rather than by trusting the counter.

## README endpoint

`GET /repos/{owner}/{repo}/readme` - raw variant uses media type
**`application/vnd.github.raw+json`** and returns the raw file contents (not a
base64 envelope). Docs note the normal contents endpoint only returns files up
to 1 MB and to use the raw media type for those; we cap at the first 2,000
bytes ourselves.
