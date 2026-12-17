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
FAST = os.environ.get("LATVERIA_FAST") == "1"


def run_git(repo, *args):
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    )


@unittest.skipIf(FAST, "LATVERIA_FAST=1")
class EngineTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-test-"))
        self.repo = self.tmp / "repo"
        (self.repo / "latveria" / "bin").mkdir(parents=True)
        for name in ("job.py", "gate.py", "route.py", "_lib.py", "sandbox.py", "bench.py", "forge.py"):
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

    def write_intake(self, decision="ACCEPT", risk="low", surfaces="none", job_id="001-dry-run-issue-1"):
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
        (self.job_dir(job_id) / "intake.md").write_text("\n".join(lines), encoding="utf-8")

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

    def job_in_build(self):
        """Drive a job into the build stage of round 1, with its worktree."""
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.assertEqual(self.route("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "spec").returncode, 0)
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "build").returncode, 0)

    def swarm_on(self, max_variants=3, pick="gate"):
        path = self.repo / "latveria" / "config.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config["swarm"] = {
            **config.get("swarm", {}),
            "enabled": True, "max_variants": max_variants, "pick": pick,
        }
        path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    def set_config(self, **values):
        path = self.repo / "latveria" / "config.json"
        config = json.loads(path.read_text(encoding="utf-8"))
        config.update(values)
        path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    def variant_ready(self, variant, name=None):
        """Commit a distinct change in a variant's worktree and gate it."""
        wt = Path(variant["worktree"])
        (wt / (name or f"{variant['id']}.txt")).write_text(variant["id"], encoding="utf-8")
        run_git(wt, "add", "-A")
        run_git(wt, "commit", "-m", variant["id"])
        vdir = self.job_dir() / "round-1" / "variants" / variant["id"]
        vdir.mkdir(parents=True, exist_ok=True)
        (vdir / "build.md").write_text("STATUS: READY\n\n## Summary\n- variant\n", encoding="utf-8")
        res = self.gate("1", "--variant", variant["id"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def make_stuck_job(self, job_id, stage, worktree=True, intent=True):
        """A valid job at `stage` with a (dangling) transition intent in its log."""
        d = self.repo / ".latveria" / "jobs" / job_id
        d.mkdir(parents=True)
        wt = self.repo / ".worktrees" / job_id
        if worktree:
            wt.mkdir(parents=True)
        job = {
            "id": job_id, "issue": 900, "title": "stuck", "branch": f"latveria/{job_id}",
            "worktree": str(wt), "stage": stage, "round": 1, "round_limit": 3,
            "reviews": {}, "started": "2026-12-01T10:00:00Z", "ended": None, "pr": None,
            "intake": None, "agents": None, "gate": None, "cost_usd": 0.0,
        }
        (d / "job.json").write_text(json.dumps(job), encoding="utf-8")
        events = [{"kind": "transition", "from": "intake", "to": stage}]
        if intent:
            events.append({"kind": "transition_intent", "from": stage, "to": "gate"})
        (d / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events), encoding="utf-8")
        return d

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
        self.assertEqual(self.job()["stage"], "merging")
        self.assertIn("keeping both", res.stdout)
        self.assertTrue(Path(self.job()["worktree"]).exists())

        res = self.engine("merge", "1", "--prune")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["stage"], "merged")
        self.assertFalse(Path(self.job()["worktree"]).exists())
        self.assertEqual(run_git(self.repo, "branch", "--list", self.job()["branch"]).stdout.strip(), "")

    def advance_to_spec(self):
        """create -> intake ACCEPT -> route -> advance spec (creates the worktree)."""
        self.assertEqual(self.engine("create", "1").returncode, 0)
        self.write_intake()
        self.assertEqual(self.engine("sync", "1").returncode, 0)
        self.assertEqual(self.route("1").returncode, 0)
        return self.engine("advance", "1", "spec")

    def test_worktree_setup_runs_and_the_gate_sees_it(self):
        (self.repo / ".gitignore").write_text(".latveria/\n.worktrees/\ndeps/\n", encoding="utf-8")
        (self.repo / "latveria" / "checks.py").write_text(
            "import sys\nfrom pathlib import Path\nsys.exit(0 if Path('deps/ready.txt').exists() else 1)\n",
            encoding="utf-8",
        )
        run_git(self.repo, "add", ".gitignore", "latveria/checks.py")
        run_git(self.repo, "commit", "-m", "checks need deps")
        self.set_config(worktree_setup_argv=[
            sys.executable, "-c",
            "from pathlib import Path; Path('deps').mkdir(exist_ok=True); Path('deps/ready.txt').write_text('ok')",
        ])
        res = self.advance_to_spec()
        self.assertEqual(res.returncode, 0, res.stderr)
        job = self.job()
        self.assertEqual(job["worktree_setup"]["code"], 0)
        self.assertTrue((Path(job["worktree"]) / "deps" / "ready.txt").exists())

        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "build").returncode, 0)
        wt = Path(job["worktree"])
        (wt / "app.txt").write_text("goodbye\n", encoding="utf-8")
        run_git(wt, "add", "app.txt")
        run_git(wt, "commit", "-m", "change app")
        (self.job_dir() / "build.md").write_text("STATUS: READY\n\n## Summary\n- built\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "gate").returncode, 0)
        self.assertEqual(self.gate("1").returncode, 0)

    def test_worktree_setup_failure_does_not_block(self):
        self.set_config(worktree_setup_argv=[sys.executable, "-c", "import sys; sys.exit(3)"])
        res = self.advance_to_spec()
        self.assertEqual(res.returncode, 0, res.stderr)
        job = self.job()
        self.assertEqual(job["stage"], "spec")
        self.assertEqual(job["worktree_setup"]["code"], 3)
        self.assertIn("exited 3", res.stderr)
        self.assertIn("exit: 3", Path(job["worktree_setup"]["log"]).read_text(encoding="utf-8"))

    def test_worktree_setup_timeout_kills_the_process(self):
        self.set_config(
            worktree_setup_argv=[sys.executable, "-c", "import time; time.sleep(30)"],
            worktree_setup_timeout_s=1,
        )
        res = self.advance_to_spec()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue(self.job()["worktree_setup"]["timed_out"])
        self.assertEqual(self.job()["worktree_setup"]["code"], 124)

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

    def test_malformed_job_refuses_cleanly(self):
        self.engine("create", "1")
        (self.job_dir() / "job.json").write_text("{}\n", encoding="utf-8")
        res = self.engine("status", "--json")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("missing or wrong type", res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def test_config_with_bom_loads(self):
        cfg = self.repo / "latveria" / "config.json"
        data = json.loads(cfg.read_text(encoding="utf-8-sig"))
        cfg.write_bytes(b"\xef\xbb\xbf" + json.dumps(data).encode("utf-8"))
        res = self.engine("queue")
        self.assertEqual(res.returncode, 0, res.stderr)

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

    def test_feedback_respects_the_concurrency_limit(self):
        self.set_config(concurrency=1)
        # Job 1 parks on a human.
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.route("1")
        self.engine("advance", "1", "spec")
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.engine("advance", "1", "build")
        (self.job_dir() / "build.md").write_text("STATUS: BLOCKED\n\n## Blocked\nneed a call\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "needs-human").returncode, 0)
        # Job 2 takes the only running slot.
        self.engine("create", "2")
        self.write_intake(job_id="002-dry-run-issue-2")
        self.engine("sync", "2")
        self.route("2")
        self.engine("advance", "2", "spec")
        (self.job_dir("002-dry-run-issue-2") / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "2", "build").returncode, 0)
        res = self.engine("feedback", "1", stdin="please continue")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("concurrency 1 reached", res.stderr)

    # -- Royal Archives board ---------------------------------------------

    def board_file(self, channel):
        return self.repo / ".latveria" / "board" / f"{channel}.jsonl"

    def test_board_cli_post_read_search(self):
        self.engine("create", "1")
        res = self.engine("board", "post", "build", "--job", "001-dry-run-issue-1",
                          "--author", "builder-001", stdin="tried X; it failed")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("b-000001", res.stdout)
        self.assertIn("tried X; it failed", self.engine("board", "read", "build").stdout)
        self.assertIn("b-000001", self.engine("board", "search", "failed").stdout)
        self.assertIn("b-000001", self.engine("board", "search", "failed", "--channel", "build").stdout)

    def test_board_compact_cli(self):
        self.engine("create", "1")
        for i in range(3):
            res = self.engine("board", "post", "general", "--author", f"a{i}", stdin=f"note {i}")
            self.assertEqual(res.returncode, 0, res.stderr)
        res = self.engine("board", "compact", "--keep", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("archived 2 entries", res.stdout)
        read = self.engine("board", "read", "general")
        self.assertIn("note 2", read.stdout)
        self.assertNotIn("note 0", read.stdout)

    def test_board_post_refuses_engine_kind(self):
        self.engine("create", "1")
        res = self.engine("board", "post", "build", "--kind", "engine", stdin="pretend")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("reserved", res.stderr)

    def test_board_records_gate_failure_and_feeds_context(self):
        self.build_ready()
        wt = Path(self.job()["worktree"])
        (wt / "latveria" / "checks.py").write_text("import sys\nsys.exit(0)  # weakened\n", encoding="utf-8")
        run_git(wt, "add", "-A")
        run_git(wt, "commit", "-m", "weaken checks")
        self.assertEqual(self.gate("1").returncode, 1)
        self.assertEqual(self.engine("advance", "1", "build").returncode, 0)
        self.assertIn("gate FAIL", self.board_file("gate").read_text(encoding="utf-8"))
        context = self.engine("context", "1")
        self.assertEqual(context.returncode, 0, context.stderr)
        self.assertIn("Royal Archives", context.stdout)
        self.assertIn("protected paths", context.stdout.lower())

    def test_board_records_merge(self):
        self.build_ready()
        self.assertEqual(self.gate("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "review").returncode, 0)
        (self.job_dir() / "round-1" / "review-code.md").write_text("VERDICT: PASS\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "approve").returncode, 0)
        (self.job_dir() / "decision.md").write_text("APPROVE\n\n## Summary\n- ok\n", encoding="utf-8")
        self.assertEqual(self.engine("merge", "1", "--prune").returncode, 0)
        self.assertIn("merged PR #1", self.board_file("general").read_text(encoding="utf-8"))

    def test_board_survives_recovery(self):
        self.engine("create", "1")
        self.assertEqual(
            self.engine("board", "post", "general", "--author", "agent", stdin="lesson before the crash").returncode,
            0,
        )
        self.write_intake()
        self.engine("sync", "1")
        self.route("1")
        self.engine("advance", "1", "spec")
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        # Simulate a crash: the WAL holds the next transition, job.json does not.
        with (self.job_dir() / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"kind": "transition", "from": "spec", "to": "build"}) + "\n")
        self.assertEqual(self.engine("recover", "--apply").returncode, 0)
        self.assertEqual(self.job()["stage"], "build")
        self.assertIn("lesson before the crash", self.engine("board", "read", "general").stdout)

    # -- Variant Doombots ---------------------------------------------------

    def test_variants_refuse_without_swarm_config(self):
        self.job_in_build()
        res = self.engine("variants", "start", "1", "tools", "context")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("swarm.enabled", res.stderr)

    def test_variants_refuse_bad_lane_lists(self):
        self.job_in_build()
        self.swarm_on(max_variants=3)
        res = self.engine("variants", "start", "1", "tools")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("at least two lanes", res.stderr)
        res = self.engine("variants", "start", "1", "tools", "tools")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("must differ", res.stderr)
        res = self.engine("variants", "start", "1", "tools", "nope")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unknown lane", res.stderr)
        res = self.engine("variants", "start", "1", "tools", "context", "prompt", "failures")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("max_variants", res.stderr)

    def test_variant_lifecycle_promotes_winner_and_prunes_losers(self):
        self.job_in_build()
        self.swarm_on(max_variants=3)
        res = self.engine("variants", "start", "1", "tools", "context", "prompt")
        self.assertEqual(res.returncode, 0, res.stderr)
        variants = self.job()["variants"]
        self.assertEqual([v["id"] for v in variants], ["v1", "v2", "v3"])
        for variant, name in zip(variants, ("one.txt", "two.txt", "three.txt")):
            self.variant_ready(variant, name)
        for variant in variants:
            self.assertTrue((self.job_dir() / "round-1" / "variants" / variant["id"] / "checks.md").exists())

        res = self.engine("variants", "select", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((self.job_dir() / "round-1" / "variants.md").exists())
        winner = self.job()["variant_winner"]
        self.assertEqual(winner, "v1")  # equal gates and diffs: the id breaks the tie

        res = self.engine("variants", "promote", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        job = self.job()
        self.assertEqual(job["variant_winner"], "v1")
        for loser in (v for v in job["variants"] if v["id"] != winner):
            self.assertFalse(Path(loser["worktree"]).exists())
            branches = run_git(self.repo, "branch", "--list", "latveria/*").stdout
            self.assertNotIn(f"-{loser['id']}", branches)
        self.assertTrue((Path(job["worktree"]) / "one.txt").exists())
        self.assertFalse((Path(job["worktree"]) / "two.txt").exists())
        self.assertFalse((Path(job["worktree"]) / "three.txt").exists())
        self.assertEqual(self.gate("1").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "gate").returncode, 0)
        self.assertEqual(self.engine("advance", "1", "review").returncode, 0)

    def test_variant_approver_mode_leaves_the_winner_open(self):
        self.job_in_build()
        self.swarm_on(max_variants=2, pick="approver")
        self.assertEqual(self.engine("variants", "start", "1", "tools", "context").returncode, 0)
        for variant in self.job()["variants"]:
            self.variant_ready(variant)
        self.assertEqual(self.engine("variants", "select", "1").returncode, 0)
        self.assertIsNone(self.job()["variant_winner"])
        self.assertIn("approver decides", (self.job_dir() / "round-1" / "variants.md").read_text(encoding="utf-8"))
        res = self.engine("variants", "promote", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no variant selected", res.stderr)
        res = self.engine("variants", "promote", "1", "v2")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["variant_winner"], "v2")

    def test_variant_select_requires_gate_evidence(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        self.assertEqual(self.engine("variants", "start", "1", "tools", "context").returncode, 0)
        res = self.engine("variants", "select", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no gate evidence", res.stderr)

    def test_variants_can_start_again_in_a_later_round(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        self.assertEqual(self.engine("variants", "start", "1", "tools", "context").returncode, 0)
        path = self.job_dir() / "job.json"
        job = json.loads(path.read_text(encoding="utf-8"))
        job["round"] = 2
        path.write_text(json.dumps(job), encoding="utf-8")
        res = self.engine("variants", "start", "1", "prompt", "failures")
        self.assertEqual(res.returncode, 0, res.stderr)
        variants = self.job()["variants"]
        self.assertEqual([v["id"] for v in variants], ["v1", "v2", "v3", "v4"])
        self.assertEqual([v["round"] for v in variants], [1, 1, 2, 2])
        self.assertEqual(self.engine("variants", "clean", "1").returncode, 0)

    def test_variants_max_one_refuses_with_a_clear_message(self):
        self.job_in_build()
        self.swarm_on(max_variants=1)
        res = self.engine("variants", "start", "1", "tools", "context")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("max_variants is 1", res.stderr)

    def test_variants_start_rolls_back_on_failure(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        blocker = self.repo / ".worktrees" / "001-dry-run-issue-1-v2"
        blocker.parent.mkdir(parents=True, exist_ok=True)
        blocker.write_text("not a worktree", encoding="utf-8")
        res = self.engine("variants", "start", "1", "tools", "context")
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(self.job().get("variants"))
        self.assertFalse((self.repo / ".worktrees" / "001-dry-run-issue-1-v1").exists())
        branches = run_git(self.repo, "branch", "--list", "latveria/*").stdout
        self.assertNotIn("-v1", branches)

    def test_cleanup_removes_forge_worktrees(self):
        leftover = self.repo / ".latveria" / "jobs" / "_forge-wt-base-deadbeef"
        leftover.mkdir(parents=True)
        (leftover / "x.txt").write_text("x", encoding="utf-8")
        res = self.engine("cleanup")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertFalse(leftover.exists())

    # -- Swarm campaigns ----------------------------------------------------

    def campaign(self, cid="c-001"):
        return json.loads((self.repo / ".latveria" / "swarm" / cid / "campaign.json").read_text(encoding="utf-8"))

    def test_swarm_campaign_lifecycle(self):
        mission = self.repo / "mission.md"
        mission.write_text("# Mission: fix the auth failures\n- Budget: $10\n", encoding="utf-8")
        res = self.engine("swarm", "start", str(mission), "--budget", "10", "--rounds", "3",
                          "--lanes", "failures,steward")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("c-001", res.stdout)
        campaign = self.campaign()
        self.assertEqual(campaign["status"], "running")
        self.assertEqual(campaign["round"], 1)
        self.assertEqual(campaign["lanes"], ["failures", "steward"])
        self.assertTrue((self.repo / ".latveria" / "swarm" / "c-001" / "mission.md").exists())
        self.assertIn("campaign started", (self.repo / ".latveria" / "board" / "swarm.jsonl").read_text(encoding="utf-8"))

        self.engine("create", "1")
        res = self.engine("swarm", "add", "c-001", "1", "failures", "read the round-1 gate log")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.campaign()["candidates"][0]["status"], "open")

        job = self.job()
        job["stage"] = "merged"
        (self.job_dir() / "job.json").write_text(json.dumps(job), encoding="utf-8")
        self.assertEqual(self.engine("swarm", "sync", "c-001").returncode, 0)
        self.assertEqual(self.campaign()["candidates"][0]["status"], "merged")

        status = self.engine("swarm", "status", "c-001", "--json")
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertEqual(json.loads(status.stdout)[0]["by_status"]["merged"], 1)

        report = self.engine("swarm", "report", "c-001")
        self.assertEqual(report.returncode, 0, report.stderr)
        text = (self.repo / ".latveria" / "swarm" / "c-001" / "report.md").read_text(encoding="utf-8")
        self.assertIn("Campaign c-001", text)
        self.assertIn("Merged: 1", text)

        self.assertEqual(self.engine("swarm", "stop", "c-001").returncode, 0)
        self.assertEqual(self.campaign()["status"], "stopped")

    def test_swarm_limits_are_enforced(self):
        mission = self.repo / "mission.md"
        mission.write_text("# Mission: bounded\n", encoding="utf-8")
        self.assertEqual(self.engine("swarm", "start", str(mission), "--rounds", "2", "--budget", "0.5").returncode, 0)
        self.assertEqual(self.engine("swarm", "round", "c-001").returncode, 0)
        res = self.engine("swarm", "round", "c-001")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("used all", res.stderr)

        self.engine("create", "1")
        self.assertEqual(self.engine("swarm", "add", "c-001", "1", "failures", "lead one").returncode, 0)
        job = self.job()
        job["cost_usd"] = 1.0
        (self.job_dir() / "job.json").write_text(json.dumps(job), encoding="utf-8")
        self.assertEqual(self.engine("swarm", "sync", "c-001").returncode, 0)
        self.engine("create", "2")
        res = self.engine("swarm", "add", "c-001", "2", "failures", "lead two")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("budget exhausted", res.stderr)

        self.assertEqual(self.engine("swarm", "pause", "c-001").returncode, 0)
        res = self.engine("swarm", "add", "c-001", "2", "failures", "lead two")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("paused", res.stderr)

        self.assertEqual(self.engine("swarm", "stop", "c-001").returncode, 0)
        res = self.engine("swarm", "resume", "c-001")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("not allowed", res.stderr)

    def test_swarm_candidate_and_wall_clock_limits(self):
        mission = self.repo / "mission.md"
        mission.write_text("# Mission: bounded\n", encoding="utf-8")
        self.assertEqual(self.engine("swarm", "start", str(mission), "--candidates", "1").returncode, 0)
        self.engine("create", "1")
        self.assertEqual(self.engine("swarm", "add", "c-001", "1", "failures", "lead one").returncode, 0)
        self.engine("create", "2")
        res = self.engine("swarm", "add", "c-001", "2", "failures", "lead two")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("candidate limit", res.stderr)

        path = self.repo / ".latveria" / "swarm" / "c-001" / "campaign.json"
        campaign = json.loads(path.read_text(encoding="utf-8"))
        campaign["max_candidates"] = 20
        campaign["max_wall_clock_h"] = 0.5
        campaign["started"] = "2026-01-01T00:00:00Z"
        path.write_text(json.dumps(campaign), encoding="utf-8")
        res = self.engine("swarm", "add", "c-001", "2", "failures", "lead two")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("wall-clock", res.stderr)
        status = self.engine("swarm", "status", "c-001", "--json")
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn("wall clock", json.loads(status.stdout)[0]["limits_hit"])

    def test_swarm_finishes_when_settled_and_limited(self):
        mission = self.repo / "mission.md"
        mission.write_text("# Mission: one round\n", encoding="utf-8")
        self.assertEqual(self.engine("swarm", "start", str(mission), "--rounds", "1").returncode, 0)
        self.engine("create", "1")
        self.assertEqual(self.engine("swarm", "add", "c-001", "1", "failures", "lead").returncode, 0)
        job = self.job()
        job["stage"] = "merged"
        (self.job_dir() / "job.json").write_text(json.dumps(job), encoding="utf-8")
        self.assertEqual(self.engine("swarm", "sync", "c-001").returncode, 0)
        campaign = self.campaign()
        self.assertEqual(campaign["status"], "done")
        self.assertIsNotNone(campaign["ended"])
        res = self.engine("swarm", "pause", "c-001")
        self.assertNotEqual(res.returncode, 0)

    # -- hardened mode ------------------------------------------------------

    def test_sandbox_dry_run_has_no_credentials(self):
        self.job_in_build()
        res = self._run("sandbox.py", "1", "--dry-run", "--env", "PATH", "--", "python", "-c", "print(1)")
        self.assertEqual(res.returncode, 0, res.stderr)
        argv = json.loads(res.stdout)
        self.assertEqual(argv[argv.index("--network") + 1], "none")
        self.assertIn(f"{self.repo / '.worktrees' / '001-dry-run-issue-1'}:/repo:ro", argv)
        self.assertTrue(any(arg.endswith(":/workspace:rw") for arg in argv))
        self.assertIn("PATH", argv)
        self.assertNotIn("GH_TOKEN", argv)
        self.assertNotIn("--privileged", argv)

    def test_sandbox_refuses_credential_env(self):
        self.job_in_build()
        res = self._run("sandbox.py", "1", "--dry-run", "--env", "GH_TOKEN", "--", "python", "-c", "print(1)")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("looks like a credential", res.stderr)
        res = self._run("sandbox.py", "1", "--dry-run", "--env", "GH_TOKEN", "--allow-secret", "GH_TOKEN",
                        "--", "python", "-c", "print(1)")
        self.assertEqual(res.returncode, 0, res.stderr)

    # -- batch 1: hardening and measurement fixes ---------------------------

    def test_gate_does_not_run_checks_on_protected_changes(self):
        marker = self.repo / "ran.txt"
        (self.repo / "latveria" / "marker.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n", encoding="utf-8")
        run_git(self.repo, "add", "latveria/marker.py")
        run_git(self.repo, "commit", "-m", "marker")
        self.build_ready()
        self.set_config(checks_argv=[sys.executable, "latveria/marker.py"])
        wt = Path(self.job()["worktree"])
        (wt / "latveria" / "checks.py").write_text("import sys\nsys.exit(0)  # weakened\n", encoding="utf-8")
        run_git(wt, "add", "-A")
        run_git(wt, "commit", "-m", "weaken checks")
        res = self.gate("1")
        self.assertEqual(res.returncode, 1)
        self.assertFalse(marker.exists())
        self.assertIn("checks not run", (self.job_dir() / "round-1" / "checks.md").read_text(encoding="utf-8"))

    def test_gate_detects_checks_changing_the_worktree(self):
        (self.repo / "latveria" / "toucher.py").write_text(
            "from pathlib import Path\nPath('touched.txt').write_text('x')\n", encoding="utf-8")
        run_git(self.repo, "add", "latveria/toucher.py")
        run_git(self.repo, "commit", "-m", "toucher")
        self.build_ready()
        self.set_config(checks_argv=[sys.executable, "latveria/toucher.py"])
        res = self.gate("1")
        self.assertEqual(res.returncode, 1)
        text = (self.job_dir() / "round-1" / "checks.md").read_text(encoding="utf-8")
        self.assertIn("the checks changed the worktree", text)

    def test_gate_withholds_credential_environment(self):
        marker = self.tmp / "gate-env.json"
        (self.repo / "latveria" / "envcheck.py").write_text(
            "import json, os\n"
            f"open({str(marker)!r}, 'w').write(json.dumps({{'token': os.environ.get('GH_TOKEN'), "
            "'plain': os.environ.get('LATVERIA_PLAIN')}))\n",
            encoding="utf-8",
        )
        run_git(self.repo, "add", "latveria/envcheck.py")
        run_git(self.repo, "commit", "-m", "env check")
        self.build_ready()
        self.set_config(checks_argv=[sys.executable, "latveria/envcheck.py"])
        self.env["GH_TOKEN"] = "super-secret-value"
        self.env["LATVERIA_PLAIN"] = "visible"
        try:
            self.assertEqual(self.gate("1").returncode, 0)
            data = json.loads(marker.read_text(encoding="utf-8"))
            self.assertIsNone(data["token"])
            self.assertEqual(data["plain"], "visible")
            self.set_config(checks_argv=[sys.executable, "latveria/envcheck.py"], checks_env_allow=["GH_TOKEN"])
            self.assertEqual(self.gate("1").returncode, 0)
            self.assertEqual(json.loads(marker.read_text(encoding="utf-8"))["token"], "super-secret-value")
        finally:
            self.env.pop("GH_TOKEN", None)
            self.env.pop("LATVERIA_PLAIN", None)

    def test_two_creates_make_one_job(self):
        procs = [
            subprocess.Popen(
                [sys.executable, str(self.repo / "latveria" / "bin" / "job.py"), "create", "1"],
                cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for _ in range(2)
        ]
        results = [p.communicate() for p in procs]
        self.assertEqual(sorted(p.returncode for p in procs), [0, 1], results)
        jobs = [p for p in (self.repo / ".latveria" / "jobs").iterdir() if (p / "job.json").exists()]
        self.assertEqual(len(jobs), 1)

    def test_recovery_escalates_dangling_intent(self):
        d = self.repo / ".latveria" / "jobs" / "900-intent"
        d.mkdir(parents=True)
        job = {
            "id": "900-intent", "issue": 900, "title": "intent", "branch": "latveria/900-intent",
            "worktree": str(self.repo / ".worktrees" / "900-intent"), "stage": "approve",
            "round": 1, "round_limit": 3, "reviews": {}, "started": "2026-12-01T10:00:00Z",
            "ended": None, "pr": None, "intake": None, "agents": None, "gate": None, "cost_usd": 0.0,
        }
        (d / "job.json").write_text(json.dumps(job), encoding="utf-8")
        (d / "events.jsonl").write_text(
            json.dumps({"kind": "transition", "from": "review", "to": "approve"}) + "\n"
            + json.dumps({"kind": "transition_intent", "from": "approve", "to": "merging"}) + "\n",
            encoding="utf-8",
        )
        dry = self.engine("recover")
        self.assertIn("started but never finished", dry.stdout)
        applied = self.engine("recover", "--apply")
        self.assertEqual(applied.returncode, 0, applied.stderr)
        self.assertEqual(json.loads((d / "job.json").read_text(encoding="utf-8"))["stage"], "needs-human")

    def test_recovery_ignores_aborted_intent(self):
        self.job_in_build()
        with (self.job_dir() / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"kind": "transition_intent", "from": "build", "to": "gate"}) + "\n")
            handle.write(json.dumps({"kind": "transition_aborted", "from": "build", "to": "gate"}) + "\n")
        dry = self.engine("recover")
        self.assertNotIn("started but never finished", dry.stdout)
        self.assertEqual(self.job()["stage"], "build")

    def test_recovery_escalates_dangling_intent_from_every_stage(self):
        for k, stage in enumerate(("build", "gate", "review", "approve", "merging")):
            with self.subTest(stage=stage):
                d = self.make_stuck_job(f"90{k}-stuck-{stage}", stage)
                res = self.engine("recover", "--apply")
                self.assertEqual(res.returncode, 0, res.stderr)
                saved = json.loads((d / "job.json").read_text(encoding="utf-8"))
                self.assertEqual(saved["stage"], "needs-human", stage)
                self.assertTrue((d / "decision.md").exists())
                shutil.rmtree(d)  # keep later subtests independent

    def test_recovery_escalates_when_the_worktree_is_missing(self):
        d = self.make_stuck_job("910-no-worktree", "build", worktree=False, intent=False)
        res = self.engine("recover", "--apply")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("worktree missing", res.stdout)
        self.assertEqual(json.loads((d / "job.json").read_text(encoding="utf-8"))["stage"], "needs-human")

    def test_transitions_are_journaled_as_intent_then_outcome(self):
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.route("1")
        self.assertEqual(self.engine("advance", "1", "spec").returncode, 0)
        kinds = [json.loads(line)["kind"] for line in
                 (self.job_dir() / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(kinds[-2:], ["transition_intent", "transition"])

    def test_cost_command_adds_priced_usage(self):
        self.engine("create", "1")
        res = self.engine("cost", "1", "gpt-test", "1", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("cost tracking is off", res.stderr)
        self.set_config(cost_tracking=True, prices_usd_per_mtok={"gpt-test": [1.0, 2.0]})
        res = self.engine("cost", "1", "gpt-test", "1000000", "500000")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertAlmostEqual(self.job()["cost_usd"], 2.0)
        self.assertIn("$2.00", self.engine("summary").stdout)
        res = self.engine("cost", "1", "unknown-model", "1", "1")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no price", res.stderr)

    def test_job_id_path_traversal_is_refused(self):
        res = self.engine("advance", "../escape", "spec")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("invalid job id", res.stderr)

    def test_scripts_refuse_a_corrupt_job_cleanly(self):
        self.engine("create", "1")
        (self.job_dir() / "job.json").write_text("{}", encoding="utf-8")
        for script, args in (
            ("gate.py", ["1"]),
            ("route.py", ["1"]),
            ("forge.py", ["1"]),
            ("sandbox.py", ["1", "--dry-run", "--", "python", "-c", "print(1)"]),
        ):
            res = self._run(script, *args)
            self.assertNotEqual(res.returncode, 0, script)
            self.assertNotIn("Traceback", res.stderr, script)
            self.assertIn(script.split(".")[0], res.stderr, script)

    def test_summary_refuses_a_corrupt_timestamp_cleanly(self):
        self.engine("create", "1")
        path = self.job_dir() / "job.json"
        job = json.loads(path.read_text(encoding="utf-8"))
        job["started"] = "yesterday"
        path.write_text(json.dumps(job), encoding="utf-8")
        res = self.engine("summary")
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("started", res.stderr)

    def test_missing_gh_is_a_clean_error(self):
        self.engine("create", "1")
        path = self.job_dir() / "job.json"
        job = json.loads(path.read_text(encoding="utf-8"))
        job["pr"] = 1
        path.write_text(json.dumps(job), encoding="utf-8")
        env = {**self.env, "LATVERIA_GH": "definitely-not-a-real-gh-binary-xyz"}
        env.pop("LATVERIA_DRY_RUN", None)
        res = subprocess.run(
            [sys.executable, str(self.repo / "latveria" / "bin" / "job.py"), "queue"],
            cwd=self.repo, env=env, capture_output=True, text=True,
        )
        self.assertNotEqual(res.returncode, 0)
        self.assertNotIn("Traceback", res.stderr)
        self.assertIn("job:", res.stderr)

    # -- batch 2: swarm depth, retention and the gh plumbing ----------------

    def test_variant_evidence_survives_a_round_advance(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        self.assertEqual(self.engine("variants", "start", "1", "tools", "context").returncode, 0)
        for variant in self.job()["variants"]:
            self.variant_ready(variant)
        job = self.job()
        job["round"] = 2
        (self.job_dir() / "job.json").write_text(json.dumps(job), encoding="utf-8")
        res = self.engine("variants", "select", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        res = self.engine("variants", "promote", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["variant_winner"], "v1")

    def test_variants_refuse_a_dirty_job_worktree(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        wt = Path(self.job()["worktree"])
        (wt / "dirty.txt").write_text("x", encoding="utf-8")
        res = self.engine("variants", "start", "1", "tools", "context")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("uncommitted changes", res.stderr)

    def test_variants_clean_removes_workspaces(self):
        self.job_in_build()
        self.swarm_on(max_variants=2)
        self.assertEqual(self.engine("variants", "start", "1", "tools", "context").returncode, 0)
        worktrees = [Path(v["worktree"]) for v in self.job()["variants"]]
        res = self.engine("variants", "clean", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job()["variants"], [])
        for path in worktrees:
            self.assertFalse(path.exists())

    def test_campaign_cost_survives_job_deletion(self):
        mission = self.repo / "mission.md"
        mission.write_text("# M\n", encoding="utf-8")
        self.assertEqual(self.engine("swarm", "start", str(mission)).returncode, 0)
        self.engine("create", "1")
        self.assertEqual(self.engine("swarm", "add", "c-001", "1", "failures", "lead").returncode, 0)
        job = self.job()
        job["cost_usd"] = 2.5
        (self.job_dir() / "job.json").write_text(json.dumps(job), encoding="utf-8")
        self.assertEqual(self.engine("swarm", "sync", "c-001").returncode, 0)
        self.assertEqual(self.campaign()["spent_usd"], 2.5)
        shutil.rmtree(self.job_dir())
        self.assertEqual(self.engine("swarm", "sync", "c-001").returncode, 0)
        self.assertEqual(self.campaign()["spent_usd"], 2.5)

    def test_corrupt_event_log_does_not_crash_recover(self):
        self.job_in_build()
        with (self.job_dir() / "events.jsonl").open("a", encoding="utf-8") as handle:
            handle.write("{not json\n")
        res = self.engine("recover")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("Traceback", res.stderr)

    def drive_local_to_approve(self, env, title):
        """Create a local job (no GitHub) and drive it to the approve stage."""
        (self.repo / "brief.md").write_text(f"# {title}\n\nChange app.txt.\n", encoding="utf-8")
        res = self.run_in(env, "create", "--local", "brief.md")
        self.assertEqual(res.returncode, 0, res.stderr)
        jid = res.stdout.strip()
        self.write_intake(job_id=jid)
        self.assertEqual(self.run_in(env, "sync", jid).returncode, 0)
        self.assertEqual(
            self.run_in(env, "agents", jid, json.dumps({"reviewers": {"code": "flash"}})).returncode, 0
        )
        self.assertEqual(self.run_in(env, "advance", jid, "spec").returncode, 0)
        (self.job_dir(jid) / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.run_in(env, "advance", jid, "build").returncode, 0)

        worktree = Path(self.job(jid)["worktree"])
        (worktree / "app.txt").write_text("goodbye\n", encoding="utf-8")
        run_git(worktree, "add", "app.txt")
        run_git(worktree, "commit", "-m", "change app")
        (self.job_dir(jid) / "build.md").write_text("STATUS: READY\n\n## Summary\n- built\n", encoding="utf-8")
        self.assertEqual(self.run_in(env, "advance", jid, "gate").returncode, 0)
        self.assertEqual(self.gate(jid).returncode, 0)
        self.assertEqual(self.run_in(env, "advance", jid, "review").returncode, 0)
        (self.job_dir(jid) / "round-1" / "review-code.md").write_text(
            "VERDICT: PASS\n\n## Summary\n- fine\n", encoding="utf-8"
        )
        self.assertEqual(self.run_in(env, "sync", jid).returncode, 0)
        self.assertEqual(self.run_in(env, "advance", jid, "approve").returncode, 0)
        (self.job_dir(jid) / "decision.md").write_text("APPROVE\n\n## Summary\n- ok\n", encoding="utf-8")
        self.assertEqual(self.run_in(env, "advance", jid, "merging").returncode, 0)
        return jid

    def test_local_job_runs_and_merges_without_github(self):
        env, log = self.fake_gh()
        jid = self.drive_local_to_approve(env, "Local merge")
        res = self.run_in(env, "merge", jid)
        self.assertEqual(res.returncode, 0, res.stderr)

        job = self.job(jid)
        self.assertEqual(job["stage"], "merged")
        self.assertTrue(job.get("merged_commit"))
        self.assertTrue(job.get("keep_worktree"))
        self.assertTrue(Path(job["worktree"]).exists())
        self.assertIn(job["branch"], run_git(self.repo, "branch", "--list", job["branch"]).stdout)
        self.assertEqual((self.repo / "app.txt").read_text(encoding="utf-8"), "goodbye\n")
        self.assertFalse(log.exists(), "a local job must never call gh")

    def test_local_merge_prune_removes_the_branch(self):
        env, _ = self.fake_gh()
        jid = self.drive_local_to_approve(env, "Local prune")
        res = self.run_in(env, "merge", jid, "--prune")
        self.assertEqual(res.returncode, 0, res.stderr)

        job = self.job(jid)
        self.assertEqual(job["stage"], "merged")
        self.assertFalse(job.get("keep_worktree"))
        self.assertFalse(Path(job["worktree"]).exists())
        self.assertEqual(run_git(self.repo, "branch", "--list", job["branch"]).stdout.strip(), "")

    def fake_gh(self, issue=None):
        fake = self.repo / "fake_gh.py"
        fake.write_text(FAKE_GH, encoding="utf-8")
        log = self.repo / "gh.log"
        env = {
            **self.env,
            "LATVERIA_GH": json.dumps([sys.executable, str(fake)]),
            "FAKE_GH_LOG": str(log),
        }
        env.pop("LATVERIA_DRY_RUN", None)
        if issue is not None:
            fixture = self.repo / "issue.json"
            fixture.write_text(json.dumps(issue), encoding="utf-8")
            env["FAKE_GH_ISSUE"] = str(fixture)
        return env, log

    def run_in(self, env, *args, stdin=None):
        return subprocess.run(
            [sys.executable, str(self.repo / "latveria" / "bin" / "job.py"), *args],
            cwd=self.repo, env=env, input=stdin, capture_output=True, text=True,
        )

    def test_gh_plumbing_with_a_fake(self):
        env, log = self.fake_gh()
        res = self.run_in(env, "create", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job("001-fake-issue")["title"], "Fake issue")
        calls = log.read_text(encoding="utf-8")
        self.assertIn("issue view 1", calls)
        self.assertIn("api user", calls)
        self.job_dir("001-fake-issue").joinpath("intake.md").write_text(
            "DECISION: NEEDS-INFO\nRISK: low\nSURFACES: none\nRESCOPED: no\n\n## Summary\n- ask\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_in(env, "sync", "1").returncode, 0)
        res = self.run_in(env, "advance", "1", "needs-info")
        self.assertEqual(res.returncode, 0, res.stderr)
        calls = log.read_text(encoding="utf-8")
        self.assertIn("issue comment 1", calls)
        self.assertIn("issue edit 1 --add-label latveria:needs-info", calls)

    def test_full_pipeline_with_fake_gh_and_a_remote(self):
        self.origin_repo()
        env, log = self.fake_gh()
        jid = "001-fake-issue"

        self.drive_to_approve(env, jid)
        self.job_dir(jid).joinpath("decision.md").write_text("APPROVE\n\n## Summary\n- ok\n", encoding="utf-8")
        res = self.run_in(env, "merge", "1")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(self.job(jid)["stage"], "merged")
        calls = log.read_text(encoding="utf-8")
        self.assertIn("pr list --head", calls)
        self.assertIn("pr merge 5 --merge", calls)

    def test_failed_post_sync_gate_resets_the_worktree(self):
        self.origin_repo()
        env, _ = self.fake_gh()
        jid = "001-fake-issue"
        job = self.drive_to_approve(env, jid)
        worktree = Path(job["worktree"])
        before = run_git(worktree, "rev-parse", "HEAD").stdout.strip()

        (self.repo / "latveria" / "checks.py").write_text("import sys\nsys.exit(1)\n", encoding="utf-8")
        run_git(self.repo, "add", "latveria/checks.py")
        run_git(self.repo, "commit", "-m", "break the checks")
        run_git(self.repo, "push", "origin", "main")
        self.job_dir(jid).joinpath("decision.md").write_text("APPROVE\n\n## Summary\n- ok\n", encoding="utf-8")

        res = self.run_in(env, "merge", "1")
        self.assertEqual(res.returncode, 0, res.stderr)  # fail() parks the job, it does not exit nonzero
        self.assertEqual(self.job(jid)["stage"], "needs-human")
        self.assertEqual(run_git(worktree, "rev-parse", "HEAD").stdout.strip(), before)
        self.assertEqual(run_git(worktree, "status", "--porcelain").stdout.strip(), "")

    def origin_repo(self):
        origin = self.tmp / "origin.git"
        run_git(self.tmp, "init", "--bare", str(origin))
        run_git(self.repo, "remote", "add", "origin", str(origin))
        run_git(self.repo, "push", "-u", "origin", "main")
        return origin

    def drive_to_approve(self, env, jid):
        """Run a job with the fake gh and a bare origin up to the approval stage."""
        self.assertEqual(self.run_in(env, "create", "1").returncode, 0)
        self.write_intake(job_id=jid)
        self.assertEqual(self.run_in(env, "sync", "1").returncode, 0)
        self.assertEqual(
            self.run_in(env, "agents", "1", json.dumps({"reviewers": {"code": "flash"}})).returncode, 0
        )
        self.assertEqual(self.run_in(env, "advance", "1", "spec").returncode, 0)
        self.job_dir(jid).joinpath("spec.md").write_text("# Spec\n", encoding="utf-8")
        self.assertEqual(self.run_in(env, "advance", "1", "build").returncode, 0)

        job = self.job(jid)
        worktree = Path(job["worktree"])
        (worktree / "app.txt").write_text("goodbye\n", encoding="utf-8")
        run_git(worktree, "add", "app.txt")
        run_git(worktree, "commit", "-m", "change app")
        run_git(worktree, "push", "-u", "origin", job["branch"])
        self.job_dir(jid).joinpath("build.md").write_text(
            "STATUS: READY\n\n## Summary\n- built\n", encoding="utf-8"
        )
        self.assertEqual(self.run_in(env, "advance", "1", "gate").returncode, 0)
        self.assertEqual(self.job(jid)["pr"], 5)
        self.assertEqual(self.gate("1").returncode, 0)
        self.assertEqual(self.run_in(env, "advance", "1", "review").returncode, 0)
        self.job_dir(jid).joinpath("round-1", "review-code.md").write_text(
            "VERDICT: PASS\n\n## Summary\n- fine\n", encoding="utf-8"
        )
        self.assertEqual(self.run_in(env, "sync", "1").returncode, 0)
        self.assertEqual(self.run_in(env, "advance", "1", "approve").returncode, 0)
        return self.job(jid)

    def test_two_feedbacks_make_one_round(self):
        self.engine("create", "1")
        self.write_intake()
        self.engine("sync", "1")
        self.route("1")
        self.engine("advance", "1", "spec")
        (self.job_dir() / "spec.md").write_text("# Spec\n", encoding="utf-8")
        self.engine("advance", "1", "build")
        (self.job_dir() / "build.md").write_text("STATUS: BLOCKED\n\n## Blocked\nneed a call\n", encoding="utf-8")
        self.assertEqual(self.engine("advance", "1", "needs-human").returncode, 0)
        script = str(self.repo / "latveria" / "bin" / "job.py")
        procs = [
            subprocess.Popen(
                [sys.executable, script, "feedback", "1"],
                cwd=self.repo, env=self.env, text=True,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            for _ in range(2)
        ]
        results = [proc.communicate("go", timeout=120) for proc in procs]
        self.assertEqual(sorted(proc.returncode for proc in procs), [0, 1], results)
        self.assertEqual(self.job()["round"], 2)
        self.assertEqual(len(list(self.job_dir().glob("feedback-*.md"))), 1)

    def test_edited_issue_resumes_needs_info(self):
        env, _ = self.fake_gh()
        self.assertEqual(self.run_in(env, "create", "1").returncode, 0)
        self.job_dir("001-fake-issue").joinpath("intake.md").write_text(
            "DECISION: NEEDS-INFO\nRISK: low\nSURFACES: none\nRESCOPED: no\n\n## Summary\n- ask\n",
            encoding="utf-8",
        )
        self.assertEqual(self.run_in(env, "sync", "1").returncode, 0)
        self.assertEqual(self.run_in(env, "advance", "1", "needs-info").returncode, 0)
        run_git(self.repo, "remote", "add", "origin", "https://example.invalid/repo.git")
        fixture = self.repo / "issue.json"
        fixture.write_text(json.dumps({"body": "two"}), encoding="utf-8")
        env["FAKE_GH_ISSUE"] = str(fixture)
        res = self.run_in(env, "queue")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("resume", res.stdout)
        self.assertIn("author replied", res.stdout)


    def test_bench_prepare_makes_a_job(self):
        task = self.repo / "bench" / "tasks" / "01-demo"
        (task / "seed").mkdir(parents=True)
        (task / "hidden").mkdir()
        (task / "task.md").write_text("Fix it.", encoding="utf-8")
        (task / "meta.json").write_text(
            json.dumps({"title": "demo", "difficulty": "easy", "minutes": 5, "summary": "s"}), encoding="utf-8")
        (task / "seed" / "app.txt").write_text("hello", encoding="utf-8")
        root = self.tmp / "bench-root"
        res = self._run("bench.py", "prepare", "01-demo", "--root", str(root))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertTrue((root / "01-demo" / ".latveria" / "jobs").exists())
        self.assertIn("job:", res.stdout)


class LibTest(unittest.TestCase):
    def test_retry_call_retries_then_succeeds(self):
        sys.path.insert(0, str(BIN))
        try:
            from _lib import retry_call, state_root
        finally:
            sys.path.remove(str(BIN))
        calls = []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise ValueError("boom")
            return "ok"

        self.assertEqual(retry_call(flaky, attempts=3, backoff=0), "ok")
        self.assertEqual(len(calls), 3)

        def always_fails():
            raise ValueError("nope")

        with self.assertRaises(ValueError):
            retry_call(always_fails, attempts=2, backoff=0)

        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nope"
            self.assertEqual(state_root({"state_root": str(target)}, create=False), target)
            self.assertFalse(target.exists())


FAKE_GH = '''\
import json, os, sys
from pathlib import Path

args = sys.argv[1:]
log = os.environ.get("FAKE_GH_LOG")
history = Path(log).read_text(encoding="utf-8").splitlines() if log and Path(log).exists() else []
if log:
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(" ".join(args) + "\\n")
merged = any(line.startswith("pr merge") for line in history)
issue = {"number": 1, "title": "Fake issue", "body": "one", "author": {"login": "octocat"},
         "labels": [{"name": "latveria"}], "state": "OPEN",
         "url": "https://example.invalid/1", "comments": []}
if os.environ.get("FAKE_GH_ISSUE"):
    issue.update(json.loads(Path(os.environ["FAKE_GH_ISSUE"]).read_text(encoding="utf-8")))
if args[:2] == ["issue", "view"]:
    print(json.dumps(issue))
elif args[:2] == ["issue", "list"]:
    print(json.dumps([{"number": issue["number"], "title": issue["title"]}]))
elif args[:2] == ["pr", "view"]:
    print(json.dumps({"state": "MERGED" if merged else "OPEN", "isDraft": False}))
elif args[:2] == ["pr", "list"]:
    print(json.dumps([{"number": 5, "url": "https://example.invalid/pr/5"}]))
elif args[:2] == ["api", "user"]:
    print("octocat")
else:
    print("{}")
'''


if __name__ == "__main__":
    unittest.main()
