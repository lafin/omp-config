# Skill evaluation

`run.py` answers one question: does a skill make the model's answers better? It
runs each case through `omp` with and without the skill, in parallel, and
compares pass rates. Regex checks grade every answer; a judge model rechecks only
the answers they fail.

```sh
python3 evals/run.py rust sqlite        # the skills you changed
python3 evals/run.py rust --ref HEAD    # also compare with the committed version
python3 evals/run.py                    # every skill
python3 evals/run.py --check            # offline: validate the case files (CI runs this)
```

Useful flags: `--model`, `--judge`, `--thinking`, `--attempts` (default 3), `--jobs` (default 12).

## Reading the output

| Column | Meaning |
| --- | --- |
| `off` | pass rate without the skill |
| `ref` | pass rate with `SKILL.md` as of `--ref` |
| `on` | pass rate with the working-tree `SKILL.md` |
| `route` | how often the model picks this skill from the full list of descriptions |

A row is marked `WORSE` when `on` is below `off` or `ref` by more than two
standard errors, or when fewer than half of the routing attempts are right.
Smaller differences are noise at this sample size; raise `--attempts` to
resolve them. A skill whose `off` equals its `on` adds nothing on these cases.

Exit codes: 0 no regression, 1 regression, invalid cases, or a judge that accepted
a stored bad answer, 2 some attempts failed to run (rerun the same command to
retry only those).

Every failed attempt prints the failed check names and a file in `evals/.cache`
with the prompt and the full response. Read it before changing the skill: the
check may be wrong.

Answers are cached by model, thinking level, system prompt, prompt, skill text,
and attempt number, so an edit to one skill reruns only that skill's `on`
column, plus routing when a description changed. The cache is ignored by Git;
delete `evals/.cache` to sample again, for example after a model update.

Only `SKILL.md` is loaded, and tools are off. Changes to `references/` or
`scripts/` are not measured.

## The judge

A regex often misses an idea stated in other words, and that hits answers written
without the skill hardest. For each failed `regex` check the judge must quote the
words that state the idea, and the quote must occur in the answer. It cannot clear
a format failure or any other `op`, and it never sees answers that pass, so a
regex that is too loose goes unnoticed.

Each run also gives the judge the `bad` answer of every selected case. If it accepts
one, either the judge is too lenient or that `bad` answer is not really wrong.

The default judge is from the same model family as the default `--model`. Pass a
`--judge` from another family to check for bias.

## Cases

`cases/<skill>.jsonl`, one case per line, about six per skill:

- `prompt`, and `fields`: the answer must be every `NAME: value` in order, with no preamble; a value may span lines;
- `checks`: `{name, op, value}` plus an optional `field`; `op` is `contains`,
  `not_contains`, `equals`, `regex`, or `not_regex`;
- `good` and `bad`: one answer that must pass and one that must fail, so
  `--check` catches a broken check without a model call. Make `bad` wrong in
  substance, not in wording or layout.

`cases/_routing.jsonl` holds `{id, skill, prompt}`, up to two per skill.

Check only what the prompt asks for, not house terms or formats. Add a case when a
skill fails in real use. Replace a case that passes without
the skill rather than adding another beside it.

## Leancode modes

`mode_smoke.py` checks the `lite`, `full`, `ultra`, and `off` modes of the
production hook through OMP RPC: persistence across reload, reset in a new
process, and that reminders are only appended.

```sh
python3 evals/mode_smoke.py --model "$MODEL" --profile "$PROFILE" --output /tmp/mode-smoke.json
```
