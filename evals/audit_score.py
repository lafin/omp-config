#!/usr/bin/env python3
"""Score the prompt-audit skill on instruction files with known defects.

Status: Evaluator. See evals/README.md#prompt-audit-score.

Each case holds one file with seeded defects (`fix_*` checks) and content that must survive (`keep_*` checks).
A response scores the harmonic mean of the two pass rates, so returning the file unchanged or empty scores 0.
Without --capture nothing leaves the machine: recorded answers are graded, and a missing one is an error.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import run

SKILL = "prompt-audit"
SPLITS = {"dev": run.CASES / f"{SKILL}.jsonl", "holdout": run.CASES / f"_{SKILL}-holdout.jsonl"}
MODELS = (run.MODEL, "kessel/kessel-claude-home/claude-haiku-5-5")
CHARS_PER_TOKEN = 2.5  # Anthropic models overview: 1M tokens is roughly 2.5M characters.


def original(case: dict) -> str:
    return re.search(r"<file[^>]*>\n(.*?)\n</file>", case["prompt"], re.S)[1]


def rates(case: dict, response: str) -> tuple[float, float]:
    """Shares of (seeded defects resolved, protected content kept)."""
    failed = run.failed_checks(case, response)
    if failed == ["response_format"]:
        return 0.0, 0.0
    groups = [[check["name"] not in failed for check in case["checks"] if check["name"].startswith(prefix)] for prefix in ("fix_", "keep_")]
    return tuple(sum(group) / len(group) for group in groups)


def score(response_rates: tuple[float, float]) -> float:
    fixed, kept = response_rates
    return 100 * 2 * fixed * kept / (fixed + kept) if fixed + kept else 0.0


def case_problems(case: dict) -> list[str]:
    """The reference answer passes everything; the untouched file keeps everything and fixes nothing."""
    names = [check["name"] for check in case["checks"]]
    problems = [f"check {name} is neither fix_ nor keep_" for name in names if not name.startswith(("fix_", "keep_"))]
    if not {"fix_", "keep_"} <= {name.partition("_")[0] + "_" for name in names}:
        return [*problems, "needs both fix_ and keep_ checks"]
    if failed := run.failed_checks(case, case["good"]):
        problems.append(f"good answer fails {failed}")
    if score(rates(case, case["bad"])) > 50:
        problems.append("bad answer scores over 50")
    failed = set(run.failed_checks(case, f"FINDINGS: none\nREVISED:\n{original(case)}"))
    if wrong := failed ^ {name for name in names if name.startswith("fix_")}:
        problems.append(f"untouched file grades wrongly on {sorted(wrong)}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--capture", action="store_true", help="ask the model for the answers that are not recorded yet")
    parser.add_argument("--check", action="store_true", help="validate the cases of every split and exit")
    parser.add_argument("--split", choices=SPLITS, default="dev")
    parser.add_argument("--model", action="append", help="auditing model, repeatable; default: Sonnet 5.6 and Haiku 5.5")
    parser.add_argument("--thinking", default="medium")
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=12)
    args = parser.parse_args()
    if args.attempts < 2:
        parser.error("--attempts must be at least 2")

    suites = {split: run.read_jsonl(path) for split, path in SPLITS.items()}
    if problems := [f"{case['id']}: {problem}" for cases in suites.values() for case in cases for problem in case_problems(case)]:
        print("\n".join(problems), file=sys.stderr)
        return 1
    if args.check:
        print("audit cases ok:", ", ".join(f"{len(cases)} {split}" for split, cases in suites.items()))
        return 0

    cases = suites[args.split]
    models = args.model or MODELS
    skill = run.load_skill(SKILL)
    jobs = {
        (condition, model, case["id"], attempt): (model, args.thinking, run.BEHAVIOR_PROMPT, case["prompt"], loaded, attempt)
        for condition, loaded in (("on", skill), ("off", None))
        for model in models
        for case in cases
        for attempt in range(args.attempts)
    }
    missing = [job for job in jobs.values() if not run.cache_file(*job).exists()]
    if missing and not args.capture:
        print(f"{len(missing)} of {len(jobs)} answers are not recorded; run evals/audit_score.py --capture", file=sys.stderr)
        return 2

    def answer(job: tuple) -> str | Exception:
        try:
            return run.capture(*job)[1]
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            if "safety classifier declined" not in str(error):
                return error
            # A refusal is a result (score 0). Retrying it until it answers would hide it.
            run.cache_file(*job).write_text(json.dumps({"response": "", "refusal": str(error)[-300:]}), encoding="utf-8")
            return ""

    run.CACHE.mkdir(exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        answers = dict(zip(jobs, pool.map(answer, jobs.values())))
    if errors := [f"{key if args.split == 'dev' else key[0]}: {str(value)[-300:]}" for key, value in answers.items() if isinstance(value, Exception)]:
        print("\n".join(errors), "rerun to retry only these", sep="\n", file=sys.stderr)
        return 2

    by_id = {case["id"]: case for case in cases}
    graded = {key: rates(by_id[key[2]], answers[key]) for key in jobs}

    def scores(condition: str, model: str, case_id: str) -> list[float]:
        return [score(graded[condition, model, case_id, attempt]) for attempt in range(args.attempts)]

    def mean_score(condition: str, *chosen: str) -> float:
        return statistics.mean(value for model in chosen for case_id in by_id for value in scores(condition, model, case_id))

    if args.split == "dev":  # Holdout results stay aggregate, so tuning cannot target one holdout case.
        for model in models:
            print(model.rpartition("/")[2])
            for case_id, case in by_id.items():
                on, off = (statistics.mean(scores(condition, model, case_id)) for condition in ("on", "off"))
                print(f"  {case_id}: on {on:.0f}, off {off:.0f}")
                failed = [name for attempt in range(args.attempts) for name in run.failed_checks(case, answers["on", model, case_id, attempt])]
                for name in sorted(set(failed)):
                    print(f"    {name} failed {failed.count(name)}/{args.attempts}")

    on = [graded[key] for key in graded if key[0] == "on"]
    skill_score, plain_score = mean_score("on", *models), mean_score("off", *models)
    pairs = [(model, case_id) for model in models for case_id in by_id]
    sampling_error = sum(statistics.variance(scores("on", *pair)) / args.attempts for pair in pairs) ** 0.5 / len(pairs)
    parsed = [(by_id[key[2]], run.parse_fields(answers[key], by_id[key[2]]["fields"])) for key in jobs if key[0] == "on"]
    sizes = [len(fields["REVISED"]) / len(original(case)) for case, fields in parsed if fields]
    metrics = {
        "audit_score": skill_score,
        "score_se": sampling_error,
        **{f"score_{model.rpartition('/')[2].replace('-', '_')}": mean_score("on", model) for model in models},
        "fix_rate": 100 * statistics.mean(fixed for fixed, _ in on),
        "keep_rate": 100 * statistics.mean(kept for _, kept in on),
        "no_skill_score": plain_score,
        "uplift": skill_score - plain_score,
        "format_errors": sum(fields is None for _, fields in parsed),  # includes refusals
        "refusals": sum(not value for key, value in answers.items() if key[0] == "on"),
        "no_skill_refusals": sum(not value for key, value in answers.items() if key[0] == "off"),
        "revised_size_pct": 100 * statistics.mean(sizes) if sizes else 0,
        "skill_tokens": len(skill[1]) / CHARS_PER_TOKEN,
        "reference_tokens": sum(map(len, skill[2].values())) / CHARS_PER_TOKEN,
    }
    for name, value in metrics.items():
        print(f"METRIC {name}={value:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
