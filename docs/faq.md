# Frequently asked questions

[Back to the README](../README.md)

**Does it need a GitHub token?**
No. With `gh` logged in you get 30 search requests/minute; without any
auth you get 10/minute and the script shrinks its own plan to fit.

**Why focus on lesser-known repositories?**
Because that is where most working code lives. The star tiers exist to
search it explicitly, and slots are reserved for low-star results.

**Can it clone or install something?**
No, and it will not. No code path in `scout.py` fetches anything other than
JSON and README text.

**What happens when the rate limit hits?**
Tiers are dropped before the run starts (B, then A, never C), failures
retry at most twice with jitter while honouring `Retry-After`, and partial
results return exit code `3` with a warning the answer must repeat. A run
where every query returned nothing skips its broadened retry when no
request of budget is left and also returns exit `3` with the reason.

**Does the cache write anything secret?**
No. Searches are restricted to public repositories, and only public API
response bodies are cached (24 h for search, 7 d for README), in your OS
user cache directory. `--no-cache` turns it off.
