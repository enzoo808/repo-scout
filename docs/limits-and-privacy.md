# Limits and privacy

[Back to the README](../README.md)

## Limits

- GitHub search allows **30 requests/minute authenticated, 10/minute
  anonymous**; the budget is shared with everything else you do against
  the API.
- A search returns **at most 1,000 results per query**; repo-scout reads
  one page of 30 per query and tier, so ranking is the practical limit,
  not coverage.
- Matching is **keyword-based** over name, topics and description; a
  project that describes itself differently will not be found. Every
  keyword must match, so over-specific queries find nothing; when a whole
  run finds nothing, scout.py retries once with a broadened query if the
  budget allows (results marked `meta.fb`).
- README signals are **heuristics** over the first 2,000 bytes.
- **No code search** in v0.1 (it needs authentication and allows only
  10/min).
- Results are **not security-vetted**. Stars and recency say nothing about
  safety; review anything you adopt.
- Python 3.9 support is verified statically and by CI on Ubuntu and
  Windows; the live numbers in [the comparison](comparison.md) were
  measured on Windows 11, Python 3.13, and Linux/macOS were not
  live-tested.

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
- **Nothing is cloned, installed or run.** Only
  `https://github.com/<owner>/<repo>` links are produced, after a regex
  check on `owner/name`.
- The cache lives in your OS user cache directory, stores only public API
  response bodies, is capped at 20 MB, and `--no-cache` turns it off.

The security policy, including private vulnerability reporting, is in
[`SECURITY.md`](../SECURITY.md). Verified GitHub API facts - rate limits,
qualifiers and the 1,000-result cap - are in [`api-notes.md`](api-notes.md).
