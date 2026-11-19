# Synthetic fixtures

Everything in this folder is **hand-written synthetic data**. It is shaped like
GitHub API responses so tests can run offline and deterministically.

- No repository, organisation, person or number here is real.
- Never present this data as real GitHub results.
- `offline.json` is what `scout.py --offline` reads.
- `search_response.json` and `readme_raw.txt` are inputs for unit tests.
