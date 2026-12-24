from __future__ import annotations

import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("skill_eval_run", ROOT / "evals/run.py")
run = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(run)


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
