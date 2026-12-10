"""End-to-end tests for the Latveria engine.

Every test builds a throwaway git repository and runs the real engine scripts
against it through LATVERIA_REPO, so nothing here touches the developer's repo.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # repo root
BIN = ROOT / "latveria" / "bin"


def run_git(repo, *args):
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )


class EngineTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-test-"))
        self.repo = self.tmp / "repo"
        (self.repo / "latveria" / "bin").mkdir(parents=True)
        for name in ("job.py", "gate.py", "route.py", "_lib.py"):
            shutil.copy(BIN / name, self.repo / "latveria" / "bin" / name)
        shutil.copy(ROOT / "latveria" / "__init__.py", self.repo / "latveria" / "__init__.py")
        for package in ("core", "adapters"):
            shutil.copytree(
                ROOT / "latveria" / package,
                self.repo / "latveria" / package,
                ignore=shutil.ignore_patterns("__pycache__"),
            )
        config = json.loads((ROOT / "latveria" / "config.json").read_text(encoding="utf-8"))
        config["checks_argv"] = [sys.executable, "latveria/checks.py"]
        config["protected_paths"] = ["latveria/checks.py", "latveria/config.json"]
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        (self.repo / "latveria" / "checks.py").write_text("import sys\nsys.exit(0)\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text(".latveria/\n.worktrees/\n", encoding="utf-8")
        (self.repo / "app.txt").write_text("hello\n", encoding="utf-8")
        run_git(self.repo, "init", "-b", "main")
        run_git(self.repo, "config", "user.name", "Latveria Test")
        run_git(self.repo, "config", "user.email", "test@example.invalid")
        run_git(self.repo, "add", "-A")
        run_git(self.repo, "commit", "-m", "initial")
        self.env = {
            **os.environ,
            "LATVERIA_REPO": str(self.repo),
            "LATVERIA_DRY_RUN": "1",
            "LATVERIA_STATE_ROOT": str(self.repo / ".latveria" / "jobs"),
        }
        for key in ("LATVERIA_DRY_ISSUE_FILE", "PLUGIN_DATA"):
            self.env.pop(key, None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers ----------------------------------------------------------

    def _run(self, script, *args, stdin=None):
        return subprocess.run(
            [sys.executable, str(self.repo / "latveria" / "bin" / script), *args],
            cwd=self.repo, env=self.env, input=stdin, capture_output=True, text=True,
        )

    def engine(self, *args, stdin=None):
        return self._run("job.py", *args, stdin=stdin)

    def gate(self, *args):
        return self._run("gate.py", *args)

    def route(self, *args):
        return self._run("route.py", *args)

    def job(self, job_id="001-dry-run-issue-1"):
        return json.loads((self.repo / ".latveria" / "jobs" / job_id / "job.json").read_text(encoding="utf-8"))

    def job_dir(self, job_id="001-dry-run-issue-1"):
        return self.repo / ".latveria" / "jobs" / job_id

    def write_intake(self, decision="ACCEPT", risk="low", surfaces="none"):
        lines = [
            f"DECISION: {decision}",
            f"RISK: {risk}",
            f"SURFACES: {surfaces}",
            "RESCOPED: no",
            "",
            "## Summary",
            "- test intake",
            "",
            "## Scope",
            "Do the thing.",
            "",
            "## Why",
            "Because the test needs it.",
            "",
        ]
        (self.job_dir() / "intake.md").write_text("\n".join(lines), encoding="utf-8")

    def build_ready(self):
        """Drive a job to the gate: accepted, routed, spec'd, committed, READY."""
        self.assertEqual(self.engine("create", "1").returncode, 0)
        self.write_intake()
        self.assertEqual(self.engine("sync", "1").returncode, 0)
        self.assertEqual(self.route("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "spec").returncode, 0)
        (self.job_dir() / "spec.md").write_text(
            "# Spec\n\n## Acceptance criteria\n1. app.txt says goodbye\n", encoding="utf-8"
        )
        self.assertEqual(self.engine("advance", "1", "build").returncode, 0)
        wt = Path(self.job()["worktree"])
        (wt / "app.txt").write_text("goodbye\n", encoding="utf-8")
        run_git(wt, "add", "-A")
        run_git(wt, "commit", "-m", "change app")
        (self.job_dir() / "build.md").write_text(
            "STATUS: READY\n\n## Summary\n- changed\n\n## Changes\n- app.txt\n\n"
            "## Acceptance criteria\n1. [x] app.txt says goodbye\n\n"
            "## Validation\n- checks pass\n\n## Log\n### Round 1\n- did it\n",
            encoding="utf-8",
        )
        self.assertEqual(self.engine("advance", "1", "gate").returncode, 0)

    # -- tests ------------------------------------------------------------

    def test_create_writes_job_and_queue_runs(self):
        res = self.engine("create", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.strip(), "001-dry-run-issue-1")
        job = self.job()
        self.assertEqual(job["stage"], "intake")
        self.assertEqual(job["branch"], "latveria/001-dry-run-issue-1")
        self.assertTrue((self.job_dir() / "issue.md").exists())
        queue = self.engine("queue")
        self.assertEqual(queue.returncode, 0, queue.stderr)

    def test_duplicate_issue_is_refused(self):
        self.engine("create", "1")
        res = self.engine("create", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("already has job", res.stderr)

    def test_illegal_transition_is_refused(self):
        self.engine("create", "1")
        res = self.engine("advance", "1", "build")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not a legal transition", res.stderr)

    def test_intake_accept_route_and_worktree(self):
        self.engine("create", "1")
        self.write_intake()
        self.assertEqual(self.engine("sync", "1").returncode, 0)
        routed = self.route("1")
        self.assertEqual(routed.returncode, 0, routed.stderr)
        self.assertEqual(self.job()["agents"]["reviewers"], {"code": "flash"})
        res = self.engine("advance", "1", "spec")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.repo / ".worktrees" / "001-dry-run-issue-1").exists())
        self.assertEqual(self.job()["stage"], "spec")

    def test_intake_decision_must_match(self):
        self.engine("create", "1")
        self.write_intake(decision="NEEDS-INFO")
        res = self.engine("advance", "1", "spec")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("DECISION: NEEDS-INFO", res.stderr)
        res = self.engine("advance", "1", "needs-info")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "needs-info")

    def test_route_merges_surface_reviewers(self):
        self.engine("create", "1")
        self.write_intake(risk="low", surfaces="ui, security")
        self.engine("sync", "1")
        routed = self.route("1")
        self.assertEqual(routed.returncode, 0, routed.stderr)
        self.assertEqual(
            self.job()["agents"]["reviewers"],
            {"code": "flash", "ux": "inherit", "ui": "flash", "security": "pro"},
        )

    def test_route_json_output(self):
        self.engine("create", "1")
        self.write_intake(risk="high", surfaces="security")
        self.engine("sync", "1")
        routed = self.route("1", "--json")
        self.assertEqual(routed.returncode, 0, routed.stderr)
        self.assertEqual(json.loads(routed.stdout), {"reviewers": {"code": "pro", "security": "pro"}})

    def test_gate_pass_writes_evidence(self):
        self.build_ready()
        res = self.gate("1")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        rd = self.job_dir() / "round-1"
        self.assertTrue((rd / "checks.md").read_text(encoding="utf-8").startswith("GATE: PASS"))
        evidence = json.loads((rd / "checks.json").read_text(encoding="utf-8"))
        self.assertEqual(evidence["verdict"], "PASS")

    def test_gate_json_flag(self):
        self.build_ready()
        res = self.gate("--job", "1", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads(res.stdout)["verdict"], "PASS")

    def test_gate_fails_on_protected_path(self):
        self.build_ready()
        wt = Path(self.job()["worktree"])
        (wt / "latveria" / "checks.py").write_text("import sys\nsys.exit(0)  # weakened\n", encoding="utf-8")
        run_git(wt, "add", "-A")
        run_git(wt, "commit", "-m", "weaken checks")
        res = self.gate("1")
        self.assertEqual(res.returncode, 1)
        text = (self.job_dir() / "round-1" / "checks.md").read_text(encoding="utf-8")
        self.assertIn("GATE: FAIL", text)
        self.assertIn("protected", text.lower())

    def test_advance_to_gate_requires_gate_pass(self):
        self.build_ready()
        # No checks.md yet: advancing is refused.
        res = self.engine("advance", "1", "review")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("run the gate first", res.stderr)
        self.assertEqual(self.gate("1").returncode, 0)
        res = self.engine("advance", "1", "review")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "review")

    def test_full_pipeline_to_merged(self):
        self.build_ready()
        self.assertEqual(self.gate("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "review").returncode, 0)
        rd = self.job_dir() / "round-1"
        (rd / "review-code.md").write_text("VERDICT: PASS\n\n## Summary\n- ok\n", encoding="utf-8")
        res = self.engine("advance", "1", "approve")
        self.assertEqual(res.returncode, 0, res.stderr)
        (self.job_dir() / "decision.md").write_text("APPROVE\n\n## Summary\n- ok\n", encoding="utf-8")
        res = self.engine("merge", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "merged")

    def test_review_changes_send_job_back(self):
        self.build_ready()
        self.assertEqual(self.gate("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "review").returncode, 0)
        rd = self.job_dir() / "round-1"
        (rd / "review-code.md").write_text("VERDICT: CHANGES\n\n## Findings\n1. fix it\n", encoding="utf-8")
        res = self.engine("advance", "1", "build")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "build")
        self.assertEqual(self.job()["round"], 2)

    def test_recovery_replays_write_ahead_event(self):
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.assertEqual(self.route("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "spec").returncode, 0)
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        # Simulate a crash: the WAL holds the next transition, job.json doesn't.
        with (self.job_dir() / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"kind": "transition", "from": "spec", "to": "build"}) + "\n")
        dry = self.engine("recover")
        self.assertIn("event log says build", dry.stdout)
        applied = self.engine("recover", "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(self.job()["stage"], "build")
        self.assertEqual(self.job()["round"], 1)

    def test_status_json(self):
        self.engine("create", "1")
        res = self.engine("status", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(data["jobs"][0]["id"], "001-dry-run-issue-1")

    def test_handoff_to_needs_human_and_feedback(self):
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.route("1")
        self.engine("advance", "1", "spec")
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.engine("advance", "1", "build")
        (self.job_dir() / "build.md").write_text(
            "STATUS: BLOCKED\n\n## Blocked\nNeed a decision.\n", encoding="utf-8"
        )
        res = self.engine("advance", "1", "needs-human")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "needs-human")
        res = self.engine("feedback", "1", stdin="Please proceed with option A.")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "build")
        self.assertEqual(self.job()["round"], 2)


if __name__ == "__main__":
    unittest.main()
