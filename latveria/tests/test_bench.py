"""Tests for the benchmark corpus tool (bench.py)."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "latveria" / "bin"
HIDDEN = (
    "import unittest\n\nfrom calc import add\n\n\n"
    "class HiddenAddTest(unittest.TestCase):\n"
    "    def test_add(self):\n"
    "        self.assertEqual(add(1, 2), 3)\n\n"
    "    def test_negative(self):\n"
    "        self.assertEqual(add(-1, -2), -3)\n"
)


class BenchTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-bench-test-"))
        self.repo = self.tmp / "repo"
        (self.repo / "latveria").mkdir(parents=True)
        shutil.copy(ROOT / "latveria" / "config.json", self.repo / "latveria" / "config.json")
        task = self.repo / "bench" / "tasks" / "01-demo"
        (task / "seed" / "tests").mkdir(parents=True)
        (task / "hidden").mkdir()
        (task / "task.md").write_text("Make add() work.", encoding="utf-8")
        (task / "meta.json").write_text(
            json.dumps({"title": "add", "difficulty": "easy", "minutes": 5, "summary": "add two numbers"}),
            encoding="utf-8",
        )
        (task / "seed" / "calc.py").write_text("def add(a, b):\n    return a\n", encoding="utf-8")
        (task / "seed" / "tests" / "test_calc.py").write_text(
            "import unittest\nfrom calc import add\n\n"
            "class T(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n",
            encoding="utf-8",
        )
        (task / "hidden" / "test_hidden.py").write_text(HIDDEN, encoding="utf-8")
        self.env = {**os.environ, "LATVERIA_REPO": str(self.repo)}
        self.fixed = self.tmp / "fixed"
        self.fixed.mkdir()
        (self.fixed / "calc.py").write_text("def add(a, b):\n    return a + b\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def bench(self, *args):
        return subprocess.run(
            [sys.executable, str(BIN / "bench.py"), *args],
            cwd=self.repo, env=self.env, capture_output=True, text=True,
        )

    def test_list_and_scores(self):
        listed = self.bench("list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        self.assertIn("01-demo", listed.stdout)
        seed = self.bench("score", "01-demo", str(self.repo / "bench" / "tasks" / "01-demo" / "seed"))
        self.assertEqual(seed.returncode, 1)
        self.assertIn("FAIL", seed.stdout)
        fixed = self.bench("score", "01-demo", str(self.fixed))
        self.assertEqual(fixed.returncode, 0, fixed.stdout + fixed.stderr)
        self.assertIn("PASS", fixed.stdout)

    def test_record_and_report(self):
        results = self.tmp / "results.jsonl"
        self.assertEqual(self.bench("score", "01-demo", str(self.fixed), "--record", str(results)).returncode, 0)
        self.assertEqual(self.bench("score", "01-demo", str(self.fixed), "--record", str(results)).returncode, 0)
        report = self.bench("report", str(results), "--html", str(self.tmp / "report.html"))
        self.assertEqual(report.returncode, 0, report.stderr)
        self.assertIn("runs 2  passed 2", report.stdout)
        page = (self.tmp / "report.html").read_text(encoding="utf-8")
        self.assertIn("01-demo", page)
        self.assertIn("Latveria benchmark", page)

    def test_unknown_task_and_missing_results(self):
        bad = self.bench("score", "../escape", str(self.fixed))
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("invalid task id", bad.stderr)
        self.assertNotIn("Traceback", bad.stderr)
        missing = self.bench("report", str(self.tmp / "nope.jsonl"))
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn("no results file", missing.stderr)

    def test_score_validates_cost(self):
        for cost in ("-1", "nan"):
            res = self.bench("score", "01-demo", str(self.fixed), "--cost", cost)
            self.assertNotEqual(res.returncode, 0, cost)
            self.assertIn("non-negative", res.stderr)

    def test_report_escapes_result_fields(self):
        results = self.tmp / "results.jsonl"
        results.write_text(
            json.dumps({"task": "<img src=x>", "label": "l", "ok": True,
                        "tests": "<b>1</b>", "seconds": 1, "cost_usd": 0}) + "\n",
            encoding="utf-8",
        )
        out = self.tmp / "report.html"
        self.assertEqual(self.bench("report", str(results), "--html", str(out)).returncode, 0)
        page = out.read_text(encoding="utf-8")
        self.assertNotIn("<img src=x>", page)
        self.assertNotIn("<b>1</b>", page)


if __name__ == "__main__":
    unittest.main()
