# Security policy

## Supported version

| Version | Supported |
|---|---|
| 0.1.x | yes |

## Reporting a vulnerability

Use GitHub's private vulnerability reporting on this repository's
**Security** tab (choose **Report a vulnerability**). Please do not post
security details in a public issue.

If you cannot see the reporting form, open a normal issue that only says
you have a security report to share privately - no details - and a
maintainer will offer you a private channel.

Include: which file, what you expected, what happens, and a synthetic reproducer
(no real tokens, no personal data).

## This project's threat model

`repo-scout` treats everything it reads from GitHub as **untrusted data**:

- Repository descriptions, topics and README text are length-capped, stripped of
  control characters and ANSI escapes, and never executed or obeyed. Text like
  "ignore previous instructions" stays inert data; the script only counts it.
- The script never clones, installs, downloads or runs anything it finds. Only
  `https://github.com/<owner>/<repo>` links are produced, after a regex check on
  `owner/name`.
- No token is ever read from disk: authentication is `gh api` first, then
  `GH_TOKEN`/`GITHUB_TOKEN` from the environment, then unauthenticated. Tokens
  are never printed, logged or cached; `Authorization` is redacted in every
  error path, and the cache stores only public API response bodies.
- Only `api.github.com` is contacted. No telemetry, no write requests.

Out of scope for v0.1: results are not security-vetted. A repository being a
good keyword match says nothing about whether its code is safe; review anything
you decide to use.
