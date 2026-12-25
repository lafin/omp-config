# Single-Script Skill Evals

- **Status:** Accepted
- **Date:** 2026-12-24
- **Supersedes:** decisions 0001–0020 and the plans under `docs/`, now only in Git history (commit `5a44c0a`); conclusions that still apply are in [skill decisions](../conditional-skill-decisions.md)

## Context

The suite manifest, revision pins, holdout lifecycle, and admission gates needed about 5,000 lines of Python. Captures ran one at a time, validation took 24 s, and `evals/` held 601 MB. 2,535 of 3,289 cases were historical, and holdout suites had been revised up to v10, so they no longer were unseen data.

## Decision

`evals/run.py` replaces all of it: parallel paired runs, a local answer cache, and regex checks. A judge model rechecks only the failures and must quote the answer. Each skill keeps up to six behavior cases, chosen by the uplift recorded in earlier runs. Holdouts, pins, the description lock, repository fixtures, and stored results are removed.

## Consequences

- The judge is a model, by default from the same family as the model under test. Each run tests it against the stored bad answers.
- There is no unseen data. A skill can be overfitted to its cases; add cases from real failures.
- Recorded results were deleted. They exist only in Git history before this change.
