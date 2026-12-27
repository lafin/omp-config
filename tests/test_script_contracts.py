import importlib.util
import os
from pathlib import Path
import subprocess
import re
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATHS = sorted(ROOT.glob("skills/*/scripts/*.py"))
PRODUCTION_PATHS = {
    Path("skills/autoresearch/scripts/orchestrate.py"),
    Path("skills/autoresearch/scripts/score_regression.py"),
    Path("skills/makerworld-marketing/scripts/market.py"),
}
BOUNDARY_TERMS = {
    Path("skills/evaluation/scripts/evaluator.py"): (
        "scoring is heuristic",
        "simulated agent output",
        "no agent or model is executed",
    ),
}


def import_script(path: Path):
    name = f"script_contract_{path.parent.parent.name}_{path.stem}".replace("-", "_")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class ScriptContractTests(unittest.TestCase):
    def test_scripts_import_and_declare_one_status(self) -> None:
        self.assertTrue(SCRIPT_PATHS)
        for path in SCRIPT_PATHS:
            with self.subTest(script=path.relative_to(ROOT)):
                module = import_script(path)
                status_lines = [
                    line for line in (module.__doc__ or "").splitlines()
                    if line.startswith("Status: ")
                ]
                self.assertEqual(1, len(status_lines))
                relative_path = path.relative_to(ROOT)
                expected = (
                    "Status: Production helper"
                    if relative_path in PRODUCTION_PATHS
                    else "Status: Example"
                )
                self.assertEqual(expected, status_lines[0])

    def test_stub_boundaries_are_public(self) -> None:
        for relative_path in BOUNDARY_TERMS:
            with self.subTest(script=relative_path):
                doc = import_script(ROOT / relative_path).__doc__ or ""
                self.assertIn("Boundary:", doc)
                self.assertTrue(
                    any(term in doc.lower() for term in ("heuristic", "simulat", "stub"))
                )

    def test_skill_docs_publish_actionable_script_contracts(self) -> None:
        for path in SCRIPT_PATHS:
            relative_path = path.relative_to(ROOT)
            with self.subTest(script=relative_path):
                skill_doc = path.parent.parent / "SKILL.md"
                text = skill_doc.read_text()
                match = re.search(
                    rf"^### `{re.escape(path.name)}`\n(?P<body>.*?)(?=^##+ |\Z)",
                    text,
                    flags=re.MULTILINE | re.DOTALL,
                )
                self.assertIsNotNone(
                    match,
                    f"{skill_doc.relative_to(ROOT)} must document {path.name}",
                )
                body = match.group("body")
                for field in ("Status", "Boundary", "Run", "Output", "Failure"):
                    self.assertIn(f"**{field}:**", body)
                self.assertRegex(
                    body,
                    rf"`(python {re.escape(relative_path.as_posix())}|python3 skill://"
                    rf"{re.escape(relative_path.relative_to('skills').as_posix())})",
                    "Run must give a runnable command",
                )

    def test_example_demos_run_without_credentials(self) -> None:
        env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY") and not k.startswith("AWS_")}

        for path in SCRIPT_PATHS:
            with self.subTest(script=path.relative_to(ROOT)), tempfile.TemporaryDirectory() as cwd:
                # Production helpers are argument-driven CLIs; --help is their credential-free entry point.
                extra = ["--help"] if path.relative_to(ROOT) in PRODUCTION_PATHS else []
                completed = subprocess.run(
                    [sys.executable, str(path), *extra],
                    cwd=cwd,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(0, completed.returncode, completed.stderr)
                if path.relative_to(ROOT) in BOUNDARY_TERMS:
                    stdout = completed.stdout.lower()
                    self.assertIn("boundary:", stdout)
                    for term in BOUNDARY_TERMS[path.relative_to(ROOT)]:
                        self.assertIn(term, stdout)


class ScriptBehaviorTests(unittest.TestCase):
    def test_zero_factual_accuracy_fails_despite_high_overall(self) -> None:
        evaluator = import_script(ROOT / "skills/evaluation/scripts/evaluator.py")
        result = evaluator.AgentEvaluator().evaluate(
            task={"type": "research", "requirements": ["capital"], "requires_citations": True},
            output="The capital is Lyon [1], according to a study with data from and reported by the census.",
            ground_truth={"answer": "Paris"},
            tool_calls=[{"tool": "search"}],
        )
        self.assertEqual(0.0, result["dimension_scores"]["factual_accuracy"]["score"])
        self.assertGreaterEqual(result["overall_score"], 0.7)
        self.assertFalse(result["passed"])

    def test_market_summary_counts_only_matching_models(self) -> None:
        market = import_script(ROOT / "skills/makerworld-marketing/scripts/market.py")
        now = market.dt.datetime(2026, 12, 27, tzinfo=market.dt.timezone.utc)
        hits = [
            {"title": "Brio Train Bridge", "tags": None, "downloadCount": 1000, "createTime": "2026-09-18T00:00:00Z"},
            {"title": "Ramp", "tags": ["TRAIN", "brio"], "downloadCount": 10, "createTime": "2026-12-27T00:00:00Z"},
            {"title": "Train whistle", "tags": ["loud"], "downloadCount": 9999, "createTime": "2024-01-01T00:00:00Z"},
        ]
        self.assertEqual(
            {"match": 2, "median_dl": 505, "median_dl_per_day": 10.0, "new_90d": 1},
            market.summary("brio train", hits, now),
        )
        self.assertEqual(0, market.summary("gridfinity", hits, now)["median_dl"])
        self.assertTrue(market.matches("car", {"title": "Toy Cars", "tags": None}))
        self.assertFalse(market.matches("car", {"title": "Card Carrier", "tags": ["cartridge"]}))

    def test_tool_result_is_categorized_as_tool_output(self) -> None:
        compaction = import_script(ROOT / "skills/context-optimization/scripts/compaction.py")
        categories = compaction.categorize_messages(
            [{"role": "user", "type": "tool_result", "content": "42 rows"}]
        )
        self.assertEqual(1, len(categories["tool_output"]))

    def test_masked_observations_stay_retrievable(self) -> None:
        compaction = import_script(ROOT / "skills/context-optimization/scripts/compaction.py")
        store = compaction.ObservationStore()
        first = store.store("first observation")
        for index in range(1000):
            store.store(f"observation {index}")
        self.assertEqual("first observation", store.retrieve(first))


if __name__ == "__main__":
    unittest.main()
