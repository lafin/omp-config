from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("skill_eval_run", ROOT / "evals/run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


sys.path.insert(0, str(ROOT / "evals"))
audit_score = importlib.import_module("audit_score")


class AuditScoreTests(unittest.TestCase):
    def test_every_split_grades_its_reference_answers(self) -> None:
        for path in audit_score.SPLITS.values():
            for case in run.read_jsonl(path):
                self.assertEqual([], audit_score.case_problems(case), case["id"])

    def test_only_fixing_and_keeping_together_scores(self) -> None:
        case = {"fields": ["FINDINGS", "REVISED"], "checks": [
            {"name": "fix_a", "op": "not_regex", "value": "BAD", "field": "REVISED"},
            {"name": "keep_b", "op": "regex", "value": "cmd", "field": "REVISED"},
        ]}
        for revised, expected in (("cmd", 100), ("cmd BAD", 0), ("nothing", 0)):
            self.assertEqual(expected, audit_score.score(audit_score.rates(case, f"FINDINGS: x\nREVISED: {revised}")))
        self.assertEqual(0, audit_score.score(audit_score.rates(case, "no fields")))


class EvalRunnerTests(unittest.TestCase):
    def test_worse_ignores_noise_and_reports_real_drops(self) -> None:
        self.assertFalse(run.worse([True] * 16 + [False] * 2, [True] * 18))
        self.assertTrue(run.worse([True] * 9 + [False] * 9, [True] * 18))
        self.assertFalse(run.worse([True] * 18, [False] * 18))

    def capture(self, message: dict) -> str:
        event = json.dumps({"type": "message_end", "message": message}, separators=(",", ":"))
        with tempfile.TemporaryDirectory() as directory:
            fake = Path(directory, "omp")
            fake.write_text(f"#!/bin/sh\ncat <<'END'\n{event}\nEND\n", encoding="utf-8")
            fake.chmod(0o755)
            path = f"{directory}{os.pathsep}{os.environ['PATH']}"
            with mock.patch.dict(os.environ, PATH=path), mock.patch.object(run, "CACHE", Path(directory)):
                try:
                    return run.capture("p/m", "off", "s", "q", None, 0)[1]
                finally:
                    self.cached = len(list(Path(directory).glob("*.json")))

    def test_simultaneous_writes_never_expose_a_partial_cache_file(self) -> None:
        message = {"role": "assistant", "stopReason": "stop", "provider": "p", "model": "m", "content": [{"type": "text", "text": "answer"}]}
        done = mock.Mock(stdout=json.dumps({"type": "message_end", "message": message}, separators=(",", ":")), stderr="")
        both_halfway = threading.Barrier(2, timeout=10)

        def slow_write(path: Path, text: str, encoding: str) -> None:
            with path.open("w", encoding=encoding) as file:
                file.write(text[: len(text) // 2])
                file.flush()
                both_halfway.wait()
                for cached in path.parent.glob("*.json"):
                    json.loads(cached.read_text(encoding=encoding))
                both_halfway.wait()
                file.write(text[len(text) // 2 :])

        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(run, "CACHE", Path(directory)),
            mock.patch.object(run.subprocess, "run", return_value=done),
            mock.patch.object(Path, "write_text", slow_write),
            ThreadPoolExecutor(2) as pool,
        ):
            jobs = [pool.submit(run.capture, "p/m", "off", "s", "q", None, 0) for _ in range(2)]
            for job in jobs:
                cached, response = job.result()
                self.assertEqual("answer", response)
                self.assertEqual("answer", json.loads(cached.read_text(encoding="utf-8"))["response"])
            self.assertEqual([cached], list(Path(directory).iterdir()))

    def test_fields_may_span_lines_or_share_one(self) -> None:
        for text in ("A: 1\nB: 2", "A: 1 B: 2", "\nA:\n1\n\nB: 2\n"):
            self.assertEqual({"A": "1", "B": "2"}, run.parse_fields(text, ["A", "B"]))
        for text in ("Sure!\nA: 1\nB: 2", "B: 2\nA: 1", "A: 1", "A: 1\nB:"):
            self.assertIsNone(run.parse_fields(text, ["A", "B"]))

    def test_judge_only_clears_regex_checks_it_can_quote(self) -> None:
        case = {"prompt": "q", "good": "g", "checks": [
            {"name": "idea", "op": "regex", "value": "x"}, {"name": "ban", "op": "not_regex", "value": "y"},
        ]}
        for reply, expected in (
            ('{"1": "Two  WORDS"}', ["ban"]),
            ('{"1": "invented"}', ["idea", "ban"]),
            ('{"1": null, "2": "two words"}', ["idea", "ban"]),
        ):
            with mock.patch.object(run, "capture", return_value=(Path("unused"), reply)):
                self.assertEqual(expected, run.judge("p/m", case, "has two words here", ["idea", "ban"]))
        self.assertEqual(["response_format"], run.judge("p/m", case, "text", ["response_format"]))

    def test_caches_only_complete_answers_from_the_requested_model(self) -> None:
        good = {"role": "assistant", "provider": "p", "model": "m", "stopReason": "stop", "content": [{"type": "text", "text": "hi"}]}
        self.assertEqual("hi", self.capture(good))
        self.assertEqual(1, self.cached)
        for change in ({"model": "other"}, {"stopReason": "error", "errorMessage": "quota"}):
            with self.assertRaises(RuntimeError):
                self.capture(good | change)
            self.assertEqual(0, self.cached)


if __name__ == "__main__":
    unittest.main()
