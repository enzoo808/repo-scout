# Compared with `gh search repos`

[Back to the README](../README.md)

GitHub's own CLI can search repositories too, and for a human at a
terminal it is excellent. The differences that matter for an agent:

| | `gh search repos` | repo-scout |
|---|---|---|
| 0-star coverage | one best-match query | every query also runs a `stars:0` tier; >= 3 slots reserved for <= 5-star repos |
| Output for an agent | wide table or full raw JSON | compact JSON capped at 8,000 chars: a few normalised fields per candidate plus a README gist |
| Rate limits | stops at the limit | budget from `x-ratelimit-*`; tiers dropped B then A (never C); exit `3` with a warning the answer repeats |
| Errors and retries | non-zero exit | retries honour `Retry-After` (jittered, max 2); exit codes `0`/`2`/`3`/`4` with a documented meaning |
| Repeat searches | hits the API every time | 24 h / 7 d cache - a warm run spends 0 search requests |
| Every query empty | — | one broadened retry (first 3 words, no language/topic) on the tiers the budget allows; results marked `meta.fb`, a skipped retry says so and exits `3` |

Both call the same GitHub search API and inherit its limits - 30 search
requests/minute authenticated, 10/minute anonymous, at most 1,000 results
per query (see [`api-notes.md`](api-notes.md)).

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
measured numbers in this document; nothing is extrapolated. Answer quality
was not evaluated with a live agent session (`evals/RESULTS.md`).

</details>
