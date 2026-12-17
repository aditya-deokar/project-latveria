"""Tests for the comparative forge (S3).

Each test builds a throwaway git repository with a tiny checks script and runs
the real forge.py through LATVERIA_REPO / LATVERIA_STATE_ROOT.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BIN = ROOT / "latveria" / "bin"
FAST = os.environ.get("LATVERIA_FAST") == "1"
CHECKS = (
    "import sys\n"
    "from pathlib import Path\n"
    "sys.exit(0 if Path('app.txt').read_text().strip() != 'broken' else 1)\n"
)


@unittest.skipIf(FAST, "LATVERIA_FAST=1")
class ForgeTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-forge-"))
        self.repo = self.tmp / "repo"
        (self.repo / "latveria" / "bin").mkdir(parents=True)
        for name in ("forge.py", "_lib.py"):
            shutil.copy(BIN / name, self.repo / "latveria" / "bin" / name)
        shutil.copy(ROOT / "latveria" / "__init__.py", self.repo / "latveria" / "__init__.py")
        shutil.copytree(
            ROOT / "latveria" / "core",
            self.repo / "latveria" / "core",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        self.state = self.repo / ".latveria" / "jobs"
        self.state.mkdir(parents=True)
        self.env = {
            **os.environ,
            "LATVERIA_REPO": str(self.repo),
            "LATVERIA_STATE_ROOT": str(self.state),
        }
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Latveria Test")
        self.git("config", "user.email", "test@example.invalid")
        self.write_config()
        (self.repo / "app.txt").write_text("hello\n", encoding="utf-8")
        (self.repo / "latveria" / "checks.py").write_text(CHECKS, encoding="utf-8")
        (self.repo / ".gitignore").write_text(".latveria/\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-m", "initial")
        job = {
            "id": "001-x", "issue": 1, "title": "t", "branch": "latveria/001-x",
            "worktree": str(self.repo / ".worktrees" / "001-x"), "stage": "build",
            "round": 1, "round_limit": 3, "reviews": {}, "started": "2026-12-01T10:00:00Z",
        }
        (self.state / "001-x").mkdir()
        (self.state / "001-x" / "job.json").write_text(json.dumps(job), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- helpers ------------------------------------------------------------

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True)

    def write_config(self, **forge_overrides):
        config = json.loads((ROOT / "latveria" / "config.json").read_text(encoding="utf-8"))
        config["checks_argv"] = [sys.executable, "latveria/checks.py"]
        config["protected_paths"] = ["latveria/checks.py", "latveria/config.json"]
        config["forge"] = {
            "runs": 2, "min_pass_delta": 0.06, "max_pass_drop": 0.04,
            "token_cut": 0.99, "seconds_cut": 0.99, "lines_cut": 0.15,
            "size_max_seconds_ratio": 2.0,
            "run_timeout_s": 60, "baseline_max_age_s": 3600, "baseline_keep": 2,
            "noise_pass_rate": 0.05, "size_globs": ["*.py"],
            **forge_overrides,
        }
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")

    def candidate(self, *, app_text=None, extra=None, remove=None):
        """A branch named like the job branch, with one commit on top of main."""
        self.git("checkout", "-b", "latveria/001-x", "main")
        touched = []
        if app_text is not None:
            (self.repo / "app.txt").write_text(app_text + "\n", encoding="utf-8")
            touched.append("app.txt")
        for path, body in (extra or {}).items():
            (self.repo / path).write_text(body, encoding="utf-8")
            touched.append(path)
        for path in remove or []:
            (self.repo / path).unlink()
            touched.append(path)
        self.git("add", "--", *touched)
        self.git("commit", "-m", "candidate")
        self.git("checkout", "main")

    def forge(self, *args):
        return subprocess.run(
            [sys.executable, str(self.repo / "latveria" / "bin" / "forge.py"), "001-x", *args],
            cwd=self.repo, env=self.env, capture_output=True, text=True,
        )

    def evidence(self):
        return json.loads((self.state / "001-x" / "round-1" / "forge.json").read_text(encoding="utf-8"))

    # -- tests --------------------------------------------------------------

    def test_known_good_merges(self):
        (self.repo / "app.txt").write_text("broken\n", encoding="utf-8")
        self.git("add", "app.txt")
        self.git("commit", "-m", "break main")
        self.candidate(app_text="fixed")
        res = self.forge()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        ev = self.evidence()
        self.assertEqual(ev["verdict"], "MERGE")
        self.assertIn("passes more", ev["why"])
        self.assertTrue((self.state / "001-x" / "round-1" / "forge.md").read_text(encoding="utf-8").startswith("FORGE: MERGE"))
        board = (self.repo / ".latveria" / "board" / "gate.jsonl").read_text(encoding="utf-8")
        self.assertIn("forge MERGE", board)

    def test_neutral_change_refuses(self):
        self.candidate(extra={"notes.py": "# a comment\n"})
        res = self.forge()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(self.evidence()["verdict"], "REFUSE")

    def test_regression_refuses(self):
        self.candidate(app_text="broken")
        res = self.forge()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("passes less", self.evidence()["why"])

    def test_size_win_merges(self):
        (self.repo / "big.py").write_text("\n".join(f"x{i} = {i}" for i in range(1000)) + "\n", encoding="utf-8")
        self.git("add", "big.py")
        self.git("commit", "-m", "big file")
        self.candidate(remove=["big.py"])
        res = self.forge()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        ev = self.evidence()
        self.assertEqual(ev["verdict"], "MERGE")
        self.assertIn("fewer lines", ev["why"])

    def test_invalid_runs_retry(self):
        config = json.loads((self.repo / "latveria" / "config.json").read_text(encoding="utf-8"))
        config["checks_argv"] = ["definitely-not-a-real-binary-xyz"]
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        self.candidate(extra={"notes.py": "# c\n"})
        res = self.forge()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        ev = self.evidence()
        self.assertEqual(ev["verdict"], "RETRY")
        self.assertIn("check itself broke", ev["why"])
        self.assertFalse((self.state / "_forge").exists() and any((self.state / "_forge").iterdir()))

    def test_baseline_is_cached(self):
        self.candidate(extra={"notes.py": "# c\n"})
        self.assertEqual(self.forge().returncode, 1)
        self.assertEqual(self.evidence()["base"]["source"], "fresh")
        self.assertEqual(self.forge().returncode, 1)
        second = self.evidence()
        self.assertEqual(second["base"]["source"], "cache")
        self.assertEqual(second["base"]["stats"]["attempts"], 2)
        self.assertIn("packages", second["fingerprint"])
        self.assertTrue(second["fingerprint"]["executable"])

    def test_timeout_kills_the_process_tree(self):
        marker = (self.tmp / "late-marker.txt").as_posix()
        checks = (
            "import subprocess, sys, time\n"
            "subprocess.Popen([sys.executable, '-c', "
            f"\"import time, pathlib; time.sleep(5); pathlib.Path(r'{marker}').write_text('x')\"])\n"
            "time.sleep(60)\n"
        )
        (self.repo / "latveria" / "checks.py").write_text(checks, encoding="utf-8")
        self.git("add", "latveria/checks.py")
        self.git("commit", "-m", "hanging checks")
        self.write_config(run_timeout_s=1)
        self.candidate(extra={"notes.py": "# c\n"})
        res = self.forge()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        time.sleep(6)
        self.assertFalse(Path(marker).exists(), "a grandchild of the checks survived the timeout")

    def test_baseline_cache_is_invalidated_by_a_checks_change(self):
        self.candidate(extra={"notes.py": "# c\n"})
        self.assertEqual(self.forge().returncode, 1)
        self.assertEqual(self.evidence()["base"]["source"], "fresh")
        config = json.loads((self.repo / "latveria" / "config.json").read_text(encoding="utf-8"))
        config["checks_argv"] = [sys.executable, "-c", "import sys; sys.exit(0)"]
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        self.assertEqual(self.forge().returncode, 1)
        self.assertEqual(self.evidence()["base"]["source"], "fresh")

    def test_noise_floor_raises_margin(self):
        self.write_config(min_pass_delta=0.02, noise_pass_rate=0.10)
        self.candidate(extra={"notes.py": "# c\n"})
        self.assertEqual(self.forge().returncode, 1)
        ev = self.evidence()
        self.assertEqual(ev["margin"], 0.10)
        self.assertEqual(ev["noise"]["pass_rate"], 0.10)

    def test_confidence_intervals_reported(self):
        self.candidate(extra={"notes.py": "# c\n"})
        self.forge()
        ev = self.evidence()
        self.assertEqual(len(ev["base"]["stats"]["pass_rate_ci"]), 2)
        self.assertEqual(len(ev["candidate"]["stats"]["pass_rate_ci"]), 2)

    def test_protected_candidate_refuses(self):
        self.candidate(extra={"latveria/checks.py": "import sys\nsys.exit(0)\n"})
        res = self.forge()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        ev = self.evidence()
        self.assertEqual(ev["verdict"], "REFUSE")
        self.assertIn("protected paths changed", ev["why"])


if __name__ == "__main__":
    unittest.main()
