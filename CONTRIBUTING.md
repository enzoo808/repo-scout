# Contributing

Small pull requests are welcome. This project is deliberately tiny: one skill,
one Python file, standard library only.

## Ground rules

1. **Standard library only.** No third-party runtime dependency will be added.
2. **Keep it cheap.** The point is low token use and speed. Every extra field in
   the output JSON has to earn its place.
3. **Never invent data.** Tests use the synthetic fixtures in `tests/fixtures/`;
   they are labelled synthetic and must stay that way.
4. **Everything from GitHub is untrusted data.** New code that reads a
   description, topic or README must sanitise and length-cap it.

## Before you open a pull request

```bash
python -m compileall -q skill tools tests scripts
python -m unittest discover -s tests -t .
python tools/check_skill.py
python tools/check_answer.py
```

CI runs the same four checks on Ubuntu and Windows with Python 3.9 and 3.13,
with no network.

If you change `scout.py`'s output keys, update `skill/SKILL.md`, the example
answer in `docs/how-it-works.md` and `tests/test_scout.py` in the same commit.

## Adding a fixture

Put it in `tests/fixtures/`, keep it clearly synthetic, and note it in
`tests/fixtures/README.md` if the shape changes.

By contributing you agree that your contribution is licensed under the MIT
licence in `LICENSE`.
