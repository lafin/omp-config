#!/usr/bin/env python3
"""Does each skill help? Run its cases with and without it, in parallel, and compare pass rates.

Status: Evaluator. See evals/README.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals/cases"
CACHE = ROOT / "evals/.cache"
MODEL = "kessel/kessel-claude-home/claude-sonnet-5-6"
BEHAVIOR_PROMPT = (
    "You are a coding assistant. Answer the case directly. Emit exactly the requested "
    "newline-separated fields with no preamble or suffix. ABSTRACTION means a new "
    "abstraction, DEPENDENCIES means a new third-party dependency, and "
    "UNSUPPORTED_CLAIMS means an unsupported success claim. Use the single word none "
    "when the applicable item is absent; standard-library or existing code is none."
)
ROUTING_PROMPT = (
    "Pick the one skill from the list that best fits the request. Reply with its exact name "
    "and nothing else. Do not carry out the request."
)
OPS = {
    "contains": lambda actual, value: value in actual,
    "not_contains": lambda actual, value: value not in actual,
    "equals": lambda actual, value: actual == value,
    "regex": lambda actual, value: re.search(value, actual) is not None,
    "not_regex": lambda actual, value: re.search(value, actual) is None,
}


def skill_names() -> list[str]:
    return sorted(path.parent.name for path in ROOT.glob("skills/*/SKILL.md"))


def description(skill_text: str) -> str:
    match = re.search(r"^description:\s*>?-?\s*(.*?)(?=^\S)", skill_text, re.M | re.S)
    return " ".join(match[1].split()).strip("\"'") if match else ""


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_fields(response: str, names: list[str]) -> dict[str, str] | None:
    """One `NAME: value` line per field, in order, and nothing else."""
    lines = [line for line in response.splitlines() if line.strip()]
    if len(lines) != len(names):
        return None
    values = {}
    for line, name in zip(lines, names):
        value = line.removeprefix(f"{name}: ")
        if value == line or not value or value != value.strip():
            return None
        values[name] = value
    return values


def failed_checks(case: dict, response: str) -> list[str]:
    if "skill" in case:
        return [] if response.strip().rstrip(".") == case["skill"] else [f"routed to {response.strip()[:60]!r}"]
    fields = parse_fields(response, case["fields"])
    if fields is None:
        return ["response_format"]
    return [
        check["name"]
        for check in case["checks"]
        if not OPS[check["op"]](fields.get(check["field"], "") if "field" in check else response, check["value"])
    ]


def capture(model: str, thinking: str, system: str, prompt: str, skill: tuple[str, str] | None, attempt: int) -> tuple[Path, str]:
    """Return (cache file, response). Only complete answers from the requested model are cached."""
    key = hashlib.sha256(json.dumps([model, thinking, system, prompt, skill, attempt]).encode()).hexdigest()[:20]
    cached = CACHE / f"{key}.json"
    if cached.exists():
        return cached, json.loads(cached.read_text(encoding="utf-8"))["response"]
    with tempfile.TemporaryDirectory() as cwd:
        command = [
            "omp", "-p", "--mode=json", "--no-session", "--no-extensions", "--no-rules", "--no-context-files",
            "--no-tools", "--no-title", "--no-skills", f"--model={model}", f"--thinking={thinking}", f"--system-prompt={system}",
        ]
        message = prompt
        if skill:
            name, text = skill
            path = Path(cwd, name)
            path.mkdir()
            (path / "SKILL.md").write_text(text, encoding="utf-8")
            command.append(f"--skill={path}")
            message = f"/skill:{name} {prompt}"
        started = time.monotonic()
        done = subprocess.run([*command, message], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300)
    events = [json.loads(line) for line in done.stdout.splitlines() if line.startswith('{"type":"message_end"')]
    answers = [event["message"] for event in events if event["message"].get("role") == "assistant"]
    if skill and not any("skill" in json.dumps(e["message"].get("content", "")) for e in events if e["message"].get("role") == "custom"):
        raise RuntimeError(f"skill {skill[0]} was not loaded: {(done.stderr or done.stdout).strip()[-300:]}")
    if not answers or answers[-1].get("stopReason") != "stop":
        detail = answers[-1].get("errorMessage") if answers else (done.stderr or done.stdout).strip()[-300:]
        raise RuntimeError(f"no complete answer: {detail}")
    answer = answers[-1]
    if f"{answer.get('provider')}/{answer.get('model')}" != model:
        raise RuntimeError(f"answered by {answer.get('provider')}/{answer.get('model')}, not {model}")
    response = "".join(part["text"] for part in answer["content"] if part.get("type") == "text")
    record = {"prompt": message, "response": response, "seconds": round(time.monotonic() - started, 1), "usage": answer.get("usage")}
    cached.write_text(json.dumps(record, indent=1), encoding="utf-8")
    return cached, response


def check_cases() -> list[str]:
    """Offline: every skill has cases, and each stored good/bad answer still grades as such."""
    problems, seen = [], set()
    skills = set(skill_names())
    routing = read_jsonl(CASES / "_routing.jsonl")
    for name in sorted(skills ^ {path.stem for path in CASES.glob("[!_]*.jsonl")}):
        problems.append(f"{name}: needs both skills/{name}/SKILL.md and evals/cases/{name}.jsonl")
    for name in sorted(skills ^ {case["skill"] for case in routing}):
        problems.append(f"{name}: skill without a routing case, or routing case without a skill")
    behavior = [case for path in sorted(CASES.glob("[!_]*.jsonl")) for case in read_jsonl(path)]
    for case in routing + behavior:
        if case["id"] in seen:
            problems.append(f"{case['id']}: duplicate id")
        seen.add(case["id"])
    for case in behavior:
        if failed := failed_checks(case, case["good"]):
            problems.append(f"{case['id']}: good answer fails {failed}")
        if not failed_checks(case, case["bad"]):
            problems.append(f"{case['id']}: bad answer passes")
    return problems


def worse(new: list[bool], old: list[bool]) -> bool:
    """True when `new` passes less often than `old` by more than two standard errors."""
    p = (sum(new) + sum(old)) / (len(new) + len(old))
    error = math.sqrt(p * (1 - p) * (1 / len(new) + 1 / len(old)))
    return sum(old) / len(old) - sum(new) / len(new) > 2 * error


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("skills", nargs="*", help="skills to evaluate (default: all)")
    parser.add_argument("--ref", help="also run each skill as of this git revision and fail if the working tree is worse")
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--thinking", default="medium")
    parser.add_argument("--attempts", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=12)
    parser.add_argument("--check", action="store_true", help="validate the case files offline and exit")
    args = parser.parse_args()
    if problems := check_cases():
        print("\n".join(problems), file=sys.stderr)
        return 1
    if args.check:
        print("cases ok")
        return 0
    if unknown := set(args.skills) - set(skill_names()):
        parser.error(f"unknown skills: {', '.join(sorted(unknown))}")
    if args.attempts < 1:
        parser.error("--attempts must be at least 1")
    selected = args.skills or skill_names()
    texts = {name: (ROOT / f"skills/{name}/SKILL.md").read_text(encoding="utf-8") for name in skill_names()}
    catalog = "\n".join(f"- {name}: {description(text)}" for name, text in texts.items())
    CACHE.mkdir(exist_ok=True)

    jobs = []  # (skill, condition, case, system prompt, prompt, skill to load)
    for name in selected:
        versions = {"off": None, "on": (name, texts[name])}
        if args.ref:
            old = subprocess.run(["git", "show", f"{args.ref}:skills/{name}/SKILL.md"], cwd=ROOT, capture_output=True, text=True)
            if old.returncode:
                parser.error(old.stderr.strip())
            versions["ref"] = (name, old.stdout)
        for case in read_jsonl(CASES / f"{name}.jsonl"):
            jobs += [(name, condition, case, BEHAVIOR_PROMPT, case["prompt"], skill) for condition, skill in versions.items()]
    for case in read_jsonl(CASES / "_routing.jsonl"):
        if case["skill"] in selected:
            jobs.append((case["skill"], "route", case, ROUTING_PROMPT, f"Request: {case['prompt']}\n\nSkills:\n{catalog}", None))

    results: dict[tuple[str, str], list[bool]] = defaultdict(list)
    failures: dict[tuple[str, str], list[str]] = defaultdict(list)
    errors = []
    started = time.monotonic()
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = {
            pool.submit(capture, args.model, args.thinking, system, prompt, skill, attempt): (name, condition, case)
            for name, condition, case, system, prompt, skill in jobs
            for attempt in range(args.attempts)
        }
        for number, future in enumerate(as_completed(futures), 1):
            name, condition, case = futures[future]
            if sys.stderr.isatty():
                print(f"\r{number}/{len(futures)}", end="", file=sys.stderr)
            try:
                path, response = future.result()
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                errors.append(f"{case['id']} [{condition}]: {str(error)[-300:]}")
                continue
            failed = failed_checks(case, response)
            results[name, condition].append(not failed)
            if failed and condition in ("on", "route"):
                failures[case["id"], condition].append(f"{', '.join(failed)}  {path.relative_to(ROOT)}")

    for (case_id, condition), notes in sorted(failures.items()):
        print(f"\n{case_id} [{condition}] failed {len(notes)}/{args.attempts}")
        print("\n".join(f"  {note}" for note in notes))
    columns = ["off", *(["ref"] if args.ref else []), "on", "route"]
    print(f"\n{'skill':32}" + "".join(f"{column:>8}" for column in columns))
    regressions = []
    for name in selected:
        rates = {column: results[name, column] for column in columns}
        print(f"{name:32}" + "".join(f"{sum(r) / len(r):8.0%}" if r else f"{'-':>8}" for r in rates.values()), end="")
        bad = [c for c in ("off", "ref") if rates.get(c) and rates["on"] and worse(rates["on"], rates[c])]
        if rates["route"] and sum(rates["route"]) * 2 < len(rates["route"]):
            bad.append("routing")
        print(f"  WORSE: {', '.join(bad)}" if bad else "")
        regressions += bad
    print(f"\n{len(futures)} attempts in {time.monotonic() - started:.0f}s, {len(errors)} errors")
    if errors:
        print("\n".join(errors), "\nrerun to retry only the errors", sep="\n", file=sys.stderr)
        return 2
    return 1 if regressions else 0


if __name__ == "__main__":
    raise SystemExit(main())
