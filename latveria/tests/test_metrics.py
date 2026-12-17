"""Tests for the S0 metrics baseline script.

Every test builds a throwaway state root with fixture jobs and runs the real
metrics.py through LATVERIA_REPO / LATVERIA_STATE_ROOT, like the engine tests.
No git and no network are needed: metrics.py only reads files.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "latveria" / "bin"
T0 = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)


def at(minutes: int) -> str:
    return (T0 + timedelta(minutes=minutes)).strftime("%Y-%m-%dT%H:%M:%SZ")


class MetricsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-metrics-"))
        self.repo = self.tmp / "repo"
        (self.repo / "latveria" / "bin").mkdir(parents=True)
        for name in ("metrics.py", "_lib.py"):
            shutil.copy(BIN / name, self.repo / "latveria" / "bin" / name)
        shutil.copy(ROOT / "latveria" / "__init__.py", self.repo / "latveria" / "__init__.py")
        shutil.copytree(
            ROOT / "latveria" / "core",
            self.repo / "latveria" / "core",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        config = json.loads((ROOT / "latveria" / "config.json").read_text(encoding="utf-8"))
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        self.state = self.repo / ".latveria" / "jobs"
        self.state.mkdir(parents=True)
        self.env = {
            **os.environ,
            "LATVERIA_REPO": str(self.repo),
            "LATVERIA_STATE_ROOT": str(self.state),
        }

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- fixtures -----------------------------------------------------------

    def make_job(self, job_id, issue, *, stage="merged", round_no=1, round_limit=3, cost=1.0,
                 gates=(), reviews=(), transitions=None, title=None):
        job_dir = self.state / job_id
        job_dir.mkdir(parents=True)
        job = {
            "id": job_id, "issue": issue, "title": title or f"issue {issue}",
            "branch": f"latveria/{job_id}", "worktree": str(self.repo / ".worktrees" / job_id),
            "stage": stage, "round": round_no, "round_limit": round_limit,
            "reviews": {}, "started": at(0), "ended": at(120),
            "cost_usd": cost, "pr": None,
            "intake": {"decision": "ACCEPT", "risk": "low", "surfaces": []},
            "agents": {"reviewers": []}, "gate": None,
        }
        (job_dir / "job.json").write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
        for n, verdict in enumerate(gates, start=1):
            round_dir = job_dir / f"round-{n}"
            round_dir.mkdir(exist_ok=True)
            (round_dir / "checks.md").write_text(
                f"GATE: {verdict}\nCOMMIT: abc1234\n\n## Summary\n- fixture\n", encoding="utf-8"
            )
        for n, verdicts in enumerate(reviews, start=1):
            round_dir = job_dir / f"round-{n}"
            round_dir.mkdir(exist_ok=True)
            for reviewer, verdict in verdicts:
                (round_dir / f"review-{reviewer}.md").write_text(f"VERDICT: {verdict}\n", encoding="utf-8")
        if transitions:
            lines = [
                json.dumps({"at": when, "kind": "transition", "from": src, "to": dst, "round": round_no})
                for when, src, dst, round_no in transitions
            ]
            (job_dir / "events.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def seed(self):
        self.make_job(
            "001-alpha", 1, stage="merged", round_no=2, cost=1.5,
            gates=("FAIL", "PASS"), reviews=([("code", "CHANGES")], [("code", "PASS")]),
            transitions=[
                (at(10), "intake", "spec", 0), (at(20), "spec", "build", 1),
                (at(30), "build", "gate", 1), (at(35), "gate", "needs-human", 1),
                (at(40), "needs-human", "build", 2), (at(50), "gate", "review", 2),
                (at(55), "review", "approve", 2), (at(58), "approve", "merging", 2),
                (at(59), "merging", "merged", 2),
            ],
        )
        self.make_job(
            "002-beta", 2, stage="merged", cost=0.75,
            gates=("PASS",), reviews=([("code", "PASS")],),
            transitions=[(at(10), "intake", "spec", 0), (at(20), "spec", "build", 1),
                         (at(40), "build", "gate", 1), (at(45), "gate", "review", 1),
                         (at(50), "review", "approve", 1), (at(58), "approve", "merged", 1)],
        )
        self.make_job(
            "003-gamma", 3, stage="rejected", cost=0.5, gates=("FAIL",),
            transitions=[(at(10), "intake", "spec", 0), (at(20), "spec", "build", 1),
                         (at(30), "build", "gate", 1), (at(35), "gate", "needs-human", 1),
                         (at(45), "needs-human", "rejected", 1)],
        )
        self.make_job(
            "004-delta", 4, stage="needs-human", round_no=3, round_limit=3, cost=2.0,
            gates=("FAIL", "FAIL", "FAIL"),
            transitions=[(at(10), "intake", "spec", 0), (at(20), "spec", "build", 1),
                         (at(30), "build", "gate", 1), (at(35), "gate", "needs-human", 1),
                         (at(40), "needs-human", "build", 2), (at(50), "gate", "needs-human", 2),
                         (at(60), "needs-human", "build", 3), (at(70), "gate", "needs-human", 3)],
        )
        self.make_job("005-epsilon", 5, stage="build", cost=0.25)
        self.make_job("006-zeta", 6, stage="merged", cost=1.0, gates=("PASS",))
        self.make_job("007-eta", 9, stage="merged", cost=0.8, gates=("PASS",))
        self.make_job("008-theta", 9, stage="merged", cost=1.2, gates=("FAIL", "PASS"))

    # -- helpers ------------------------------------------------------------

    def run_metrics(self, *args):
        return subprocess.run(
            [sys.executable, str(self.repo / "latveria" / "bin" / "metrics.py"), *args],
            cwd=self.repo, env=self.env, capture_output=True, text=True,
        )

    def run_json(self, *args):
        res = self.run_metrics("--json", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    # -- tests --------------------------------------------------------------

    def test_table_and_summary(self):
        self.seed()
        res = self.run_metrics()
        self.assertEqual(res.returncode, 0, res.stderr)
        for job_id in ("001-alpha", "002-beta", "003-gamma", "004-delta",
                       "005-epsilon", "006-zeta", "007-eta", "008-theta"):
            self.assertIn(job_id, res.stdout)
        self.assertIn("first-pass gate success  43% of 7 gated jobs", res.stdout)
        self.assertIn("total cost               $8.00", res.stdout)

    def test_json_summary(self):
        self.seed()
        payload = self.run_json()
        self.assertEqual(len(payload["jobs"]), 8)
        summary = payload["summary"]
        self.assertEqual(summary["jobs"], 8)
        self.assertEqual(summary["merged"], 5)
        self.assertEqual(summary["rejected"], 1)
        self.assertEqual(summary["escalated"], 1)
        self.assertEqual(summary["active"], 1)
        self.assertAlmostEqual(summary["first_pass_gate"], 3 / 7, places=4)
        self.assertEqual(summary["rework"], 0.25)
        self.assertEqual(summary["escalation_rate"], 0.375)
        self.assertEqual(summary["autonomous_completion"], 0.8)
        self.assertEqual(summary["total_cost_usd"], 8.0)

    def test_json_per_job(self):
        self.seed()
        events = self.state / "001-alpha" / "events.jsonl"
        with events.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"kind": "usage", "model": "m", "tokens_in": 10,
                                     "tokens_out": 5, "usd": 0.1}) + "\n")
        job = next(j for j in self.run_json()["jobs"] if j["job"] == "001-alpha")
        self.assertEqual(job["gate_first"], "FAIL")
        self.assertEqual((job["gates_passed"], job["gates_total"]), (1, 2))
        self.assertEqual((job["review_changes"], job["reviews"]), (1, 2))
        self.assertEqual(job["escalations"], 1)
        self.assertEqual(job["cost_usd"], 1.5)
        self.assertEqual(job["tokens"], {"in": 10, "out": 5, "usd": 0.1})
        self.assertEqual(job["round"], 2)
        self.assertEqual(job["wall_seconds"], 7200)
        self.assertIn("build", job["stage_seconds"])

    def test_issue_number_argument(self):
        self.seed()
        res = self.run_metrics("2")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("002-beta", res.stdout)
        self.assertNotIn("001-alpha", res.stdout)

    def test_noise_groups_repeated_issue(self):
        self.seed()
        noise = self.run_json("--noise")["noise"]
        self.assertEqual(len(noise), 1)
        self.assertEqual(noise[0]["group_by"], "issue")
        self.assertEqual(noise[0]["group"], 9)
        self.assertEqual(noise[0]["runs"], 2)
        self.assertEqual(noise[0]["gate_rates"], [1.0, 0.5])
        self.assertEqual(noise[0]["gate_spread"], 0.5)
        self.assertAlmostEqual(noise[0]["gate_sd"], 0.3536, places=4)

    def test_noise_group_by_title(self):
        self.make_job("001-a", 1, title="shared task", gates=("PASS",))
        self.make_job("002-b", 2, title="shared task", gates=("FAIL",))
        noise = self.run_json("--noise", "--group-by", "title")["noise"]
        self.assertEqual(len(noise), 1)
        self.assertEqual(noise[0]["group_by"], "title")
        self.assertEqual(noise[0]["group"], "shared task")
        self.assertEqual(noise[0]["runs"], 2)

    def test_first_pass_requires_round_one(self):
        self.make_job("001-late", 1, gates=("FAIL", "PASS"))
        (self.state / "001-late" / "round-1" / "checks.md").unlink()
        row = self.run_json()["jobs"][0]
        self.assertIsNone(row["gate_first"])
        self.assertEqual(row["gates_total"], 1)

    def test_noise_without_repeats(self):
        self.make_job("001-solo", 1, gates=("PASS",))
        res = self.run_metrics("--noise")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("no case has been run twice yet", res.stdout)

    def test_read_only(self):
        self.seed()
        before = {p: p.read_bytes() for p in self.state.rglob("*") if p.is_file()}
        self.assertEqual(self.run_metrics("--json", "--noise").returncode, 0)
        after = {p: p.read_bytes() for p in self.state.rglob("*") if p.is_file()}
        self.assertEqual(before, after)

    def test_empty_state(self):
        res = self.run_metrics()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("no jobs yet", res.stdout)
        self.assertIn("jobs 0", res.stdout)

    def test_out_writes_report(self):
        self.seed()
        out = self.tmp / "report" / "REPORT.md"
        res = self.run_metrics("--noise", "--out", str(out))
        self.assertEqual(res.returncode, 0, res.stderr)
        text = out.read_text(encoding="utf-8")
        self.assertIn("# Latveria metrics report", text)
        self.assertIn("## Stage time per job", text)
        self.assertIn("## Noise", text)
        self.assertIn("001-alpha", text)

    def test_unreadable_job_is_skipped(self):
        bad = self.state / "009-broken"
        bad.mkdir(parents=True)
        (bad / "job.json").write_text("{not json", encoding="utf-8")
        self.make_job("001-alpha", 1, gates=("PASS",))
        res = self.run_metrics()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("001-alpha", res.stdout)
        self.assertIn("skipping 009-broken", res.stderr)
        self.assertEqual(self.run_json()["skipped"], 1)

    def test_calibrate_measures_check_noise(self):
        config = json.loads((self.repo / "latveria" / "config.json").read_text(encoding="utf-8"))
        config["checks_argv"] = [sys.executable, "-c", "import sys; sys.exit(0)"]
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        res = self.run_metrics("--calibrate", "--runs", "2", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["attempts"], 2)
        self.assertEqual(data["pass_rate"], 1.0)
        self.assertEqual(data["pass_spread"], 0.0)
        self.assertIsNotNone(data["seconds_median"])
        res = self.run_metrics("--calibrate", "--runs", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("at least 2", res.stderr)


if __name__ == "__main__":
    unittest.main()
