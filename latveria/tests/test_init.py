"""job.py init: scaffold a project, record the engine source, report drift."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOB = ROOT / "latveria" / "bin" / "job.py"
ENGINE = ROOT / "latveria"


class InitTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="latveria-init-"))
        self.repo = self.tmp / "project"
        self.repo.mkdir()
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Latveria Test")
        (self.repo / "README.md").write_text("project\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-m", "initial")
        self.env = {**os.environ, "LATVERIA_REPO": str(self.repo)}
        for key in ("LATVERIA_STATE_ROOT", "LATVERIA_DATA_ROOT", "LATVERIA_ENGINE"):
            self.env.pop(key, None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True)

    def engine(self, *args):
        return subprocess.run(
            [sys.executable, str(JOB), *args], cwd=self.repo, env=self.env, capture_output=True, text=True
        )

    def init(self, *args):
        res = self.engine("init", "--no-doctor", *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return res

    def config(self):
        return json.loads((self.repo / "latveria" / "config.json").read_text(encoding="utf-8"))

    def test_init_scaffolds_and_detects_the_base(self):
        self.init("--source", str(ENGINE))
        self.assertTrue((self.repo / "latveria" / "bin" / "job.py").exists())
        self.assertTrue((self.repo / "latveria" / "core" / "state.py").exists())
        self.assertTrue((self.repo / "latveria" / "adapters" / "cli.py").exists())
        self.assertEqual(self.config()["base_branch"], "main")
        ignore = (self.repo / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(ignore.count(".latveria/"), 1)
        self.assertEqual(ignore.count(".worktrees/"), 1)
        manifest = json.loads((self.repo / ".latveria" / "engine.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["source"], str(ENGINE))
        self.assertIn("bin/job.py", manifest["files"])
        self.assertTrue((self.repo / ".latveria" / "jobs").is_dir())

    def test_init_detects_master(self):
        self.git("checkout", "-b", "master")
        self.git("branch", "-D", "main")
        self.init("--source", str(ENGINE))
        self.assertEqual(self.config()["base_branch"], "master")

    def test_init_is_idempotent_and_keeps_local_config(self):
        self.init("--source", str(ENGINE))
        config = self.config()
        config["custom_key"] = 1
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")

        res = self.init("--source", str(ENGINE))
        self.assertIn("kept existing config", res.stdout)
        self.assertEqual(self.config()["custom_key"], 1)
        ignore = (self.repo / ".gitignore").read_text(encoding="utf-8")
        self.assertEqual(ignore.count(".latveria/"), 1)

    def test_drift_warns_and_strict_fails(self):
        self.init("--source", str(ENGINE))
        with (self.repo / "latveria" / "core" / "state.py").open("a", encoding="utf-8") as handle:
            handle.write("\n# local drift\n")
        res = self.engine("doctor")
        self.assertIn("warn engine:", res.stdout)
        res = self.engine("doctor", "--strict")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("FAIL engine:", res.stdout)

    def test_init_sync_restores_from_the_recorded_source(self):
        self.init("--source", str(ENGINE))
        config = self.config()
        config["custom_key"] = 1
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        with (self.repo / "latveria" / "core" / "state.py").open("a", encoding="utf-8") as handle:
            handle.write("\n# local drift\n")
        self.init("--sync")
        self.assertEqual(self.config()["custom_key"], 1)
        res = self.engine("doctor")
        self.assertIn("ok   engine:", res.stdout)

    def test_config_edits_are_not_drift(self):
        self.init("--source", str(ENGINE))
        config = self.config()
        config["base_branch"] = "trunk"
        (self.repo / "latveria" / "config.json").write_text(json.dumps(config), encoding="utf-8")
        res = self.engine("doctor")
        self.assertNotIn("warn engine:", res.stdout)

    def test_init_does_not_copy_an_engine_into_itself(self):
        self.init("--source", str(ENGINE))
        res = self.init("--source", str(self.repo / "latveria"))
        self.assertIn("copy 0 engine file(s)", res.stdout)


if __name__ == "__main__":
    unittest.main()
