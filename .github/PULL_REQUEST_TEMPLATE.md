# Pull request

Keep it small: this project is one skill, one Python file, standard library only.

## What changes and why

<!-- One or two sentences. -->

## Checklist

- [ ] `python -m unittest discover -s tests -t .` passes
- [ ] `python tools/check_skill.py` passes (SKILL.md <= 120 lines, ~<= 1,500 tokens)
- [ ] `python tools/check_answer.py` passes
- [ ] No new third-party dependency; standard library only
- [ ] No new field in the output JSON unless it earns its tokens (output stays <= 8,000 chars)
- [ ] Anything read from GitHub is still treated as untrusted data and length-capped
- [ ] No token, account name or personal detail appears in any file
- [ ] `CHANGELOG.md` updated if behaviour visible to users changed

## Measured cost

<!-- Requests per run before/after, output chars before/after, or "no change". -->
