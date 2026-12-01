# Answer evaluation results

The checker is `tools/check_answer.py`; the cases live in `evals/answer_cases.json`
(6 prompts: 3 English, 3 Turkish). A case passes when the answer is at most 12
lines, starts with `REUSE`/`ADAPT`/`BUILD`, carries no markdown tables, names no
repository that is absent from the result JSON, leads every pipe-format
repository line with the full `https://github.com/<owner>/<repo>` link (the
old dot/star line format stays valid), keeps each "why it fits" tail to 14
words or fewer, ends with a coverage caveat, and answers in the language of
the prompt.

## Automated self-test results

Run: `python tools/check_answer.py`
Date: 2026-12-01
Result: **6/6 good answers pass** (3 in the link-first pipe format, 3 kept in
the old dot/star format as compatibility cases), every negative case (invented
repository, 13-line answer, markdown table, pipe line without its link)
correctly rejected.

Note: the result JSONs in `evals/results/` were produced **offline** from the
synthetic fixture pool (`evals/make_results.py`), so the repository names in them
are synthetic. They validate the answer contract, not real search quality.

## Manual Claude Code run

**not run** - no Claude Code session with the skill installed was used in this
environment. Nothing is claimed here that did not happen. To reproduce, install
the skill, ask the six prompts from `evals/answer_cases.json`, save each answer
to a file and run:

```bash
python tools/check_answer.py --id 1 --answer answer1.txt
```
