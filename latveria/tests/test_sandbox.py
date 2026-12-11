"""Tests for hardened mode (S5): the pure container plan and, when Docker is
available, a real container run."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from latveria.core.sandbox import DEFAULTS, build_plan, docker_argv, settings

IMAGE = "python:3.12-slim"


def docker_ready(image=IMAGE):
    """True when a daemon answers and the image is already local (no pull)."""
    if shutil.which("docker") is None:
        return False
    try:
        if subprocess.run(["docker", "info"], capture_output=True, timeout=20).returncode != 0:
            return False
        return subprocess.run(["docker", "image", "inspect", image], capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class SandboxPlanTest(unittest.TestCase):
    CONFIG = {"swarm": {"sandbox": {"image": IMAGE, "network": "none", "cpus": 2,
                                    "memory_mb": 1024, "pids_limit": 64, "user": None}}}

    def plan(self, **kwargs):
        return build_plan(self.CONFIG, Path("/work"), ["python", "-c", "print(1)"],
                          scratch=Path("/scratch"), **kwargs)

    def test_defaults_fill_in(self):
        self.assertEqual(settings({})["image"], DEFAULTS["image"])
        self.assertEqual(settings({"swarm": {"sandbox": {"network": "bridge"}}})["network"], "bridge")

    def test_argv_isolates_the_container(self):
        argv = docker_argv(self.plan())
        self.assertEqual(argv[:4], ["docker", "run", "--rm", "-i"])
        self.assertEqual(argv[argv.index("--network") + 1], "none")
        self.assertEqual(argv[argv.index("--cap-drop") + 1], "ALL")
        self.assertIn("no-new-privileges", argv)
        self.assertIn("--read-only", argv)
        self.assertEqual(argv[argv.index("--memory") + 1], "1024m")
        self.assertEqual(argv[argv.index("--cpus") + 1], "2")
        self.assertEqual(argv[-4:], [IMAGE, "python", "-c", "print(1)"])

    def test_only_two_mounts_worktree_ro_and_scratch_rw(self):
        argv = docker_argv(self.plan())
        mounts = [argv[i + 1] for i, arg in enumerate(argv) if arg == "-v"]
        self.assertEqual(mounts, [f"{Path('/work')}:/repo:ro", f"{Path('/scratch')}:/workspace:rw"])
        self.assertNotIn("/var/run/docker.sock", " ".join(argv))

    def test_credentials_are_passed_by_name_only(self):
        argv = docker_argv(self.plan(env_names=["MODEL_URL", "GH_TOKEN"]))
        self.assertIn("MODEL_URL", argv)
        self.assertIn("GH_TOKEN", argv)
        self.assertFalse(any("=" in arg and arg.split("=")[0] in ("MODEL_URL", "GH_TOKEN") for arg in argv))

    def test_user_defaults_to_the_caller_on_posix(self):
        argv = docker_argv(self.plan())
        if hasattr(os, "getuid"):
            self.assertEqual(argv[argv.index("--user") + 1], f"{os.getuid()}:{os.getgid()}")
        else:
            self.assertNotIn("--user", argv)

    def test_user_comes_from_config(self):
        plan = build_plan({"swarm": {"sandbox": {"user": "1234:5678"}}}, Path("/w"), ["true"], scratch=Path("/s"))
        argv = docker_argv(plan)
        self.assertEqual(argv[argv.index("--user") + 1], "1234:5678")


@unittest.skipUnless(docker_ready(), "docker daemon or the test image is not available")
class SandboxContainerTest(unittest.TestCase):
    def test_repo_is_read_only_and_scratch_is_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            (repo / "x.txt").write_text("hello", encoding="utf-8")
            scratch = Path(tmp) / "scratch"
            scratch.mkdir()
            code = "print(open('/repo/x.txt').read()); open('/workspace/out.txt','w').write('ok')"
            argv = docker_argv(build_plan({"swarm": {"sandbox": {"image": IMAGE}}}, repo,
                                          ["python", "-c", code], scratch=scratch))
            res = subprocess.run(argv, capture_output=True, text=True, timeout=180)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("hello", res.stdout)
            self.assertEqual((scratch / "out.txt").read_text(encoding="utf-8"), "ok")

            blocked = docker_argv(build_plan({"swarm": {"sandbox": {"image": IMAGE}}}, repo,
                                             ["python", "-c", "open('/repo/x.txt','w')"], scratch=scratch))
            self.assertNotEqual(subprocess.run(blocked, capture_output=True, text=True, timeout=180).returncode, 0)


if __name__ == "__main__":
    unittest.main()
