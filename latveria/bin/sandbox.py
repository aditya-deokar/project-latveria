#!/usr/bin/env python3
"""Hardened execution: run a command in a locked-down container (S5).

The engine stays on the host and remains the only writer of state and the
only merger. This script provides the isolation primitive: the container has
no credentials, no host network by default, a read-only view of the worktree,
a scratch workspace, dropped capabilities and resource limits.

Usage:
  sandbox.py <job-id> -- <command...>              run in the job's worktree
  sandbox.py <job-id> --variant <v> -- <command...>  run in a variant's worktree
  sandbox.py <job-id> --network none|bridge -- <command...>
  sandbox.py <job-id> --env NAME [--env NAME2] -- <command...>   pass named env vars
  sandbox.py <job-id> --allow-secret NAME ...    allow a credential-shaped env var
  sandbox.py <job-id> --dry-run -- <command...>   print the docker argv, run nothing

Requires Docker on the host and swarm.sandbox.enabled in latveria/config.json.
The worktree is mounted read-only at /repo; the command runs in /workspace, a
scratch directory that is removed afterwards.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import Refused, die, load_config, looks_secret, read_job, safe_name, state_root  # noqa: E402
from latveria.core.sandbox import build_plan, docker_argv, settings  # noqa: E402

CONFIG = load_config()
STATE = state_root(CONFIG)


def _job(arg: str) -> dict:
    if arg.isdigit():
        if STATE.exists():
            for path in sorted(STATE.iterdir()):
                manifest = path / "job.json"
                if manifest.exists():
                    data = read_job(manifest)
                    if data.get("issue") == int(arg):
                        return data
        die("sandbox", f"no job for issue #{arg}")
    arg = safe_name(arg, "job id")
    path = STATE / arg / "job.json"
    if not path.exists():
        die("sandbox", f"no job {arg}")
    return read_job(path)


def _worktree(job: dict, variant: str | None) -> Path:
    if not variant:
        return Path(job["worktree"])
    match = next((v for v in job.get("variants") or [] if v.get("id") == variant), None)
    if not match:
        die("sandbox", f"no variant {variant} on {job['id']}")
    return Path(match["worktree"])


def main(argv) -> int:
    args, network, env_names, allowed, variant, dry = [], None, [], [], None, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--":
            args += argv[i + 1:]
            break
        if a == "--network" and i + 1 < len(argv):
            network = argv[i + 1]
            i += 1
        elif a == "--env" and i + 1 < len(argv):
            env_names.append(argv[i + 1])
            i += 1
        elif a == "--allow-secret" and i + 1 < len(argv):
            allowed.append(argv[i + 1])
            i += 1
        elif a == "--variant" and i + 1 < len(argv):
            variant = argv[i + 1]
            i += 1
        elif a == "--dry-run":
            dry = True
        elif a.startswith("-"):
            die("sandbox", __doc__.strip())
        else:
            args.append(a)
        i += 1
    if len(args) < 2:
        die("sandbox", __doc__.strip())
    for name in env_names:
        if looks_secret(name) and name not in allowed:
            die("sandbox", f"{name} looks like a credential; pass --allow-secret {name} if you really mean it")

    job = _job(args[0])
    command = args[1:]
    worktree = _worktree(job, variant)
    if not worktree.exists():
        die("sandbox", f"worktree missing: {worktree}")
    if not dry and not settings(CONFIG).get("enabled"):
        die("sandbox", "hardened mode is off: set swarm.sandbox.enabled in latveria/config.json")

    scratch = Path(tempfile.mkdtemp(prefix="latveria-sandbox-"))
    try:
        argv = docker_argv(build_plan(CONFIG, worktree, command, scratch=scratch,
                                     network=network, env_names=env_names))
        if dry:
            print(json.dumps(argv, indent=2))
            return 0
        if shutil.which("docker") is None:
            die("sandbox", "docker is not installed")
        # Only the names in argv (-e NAME) reach the container; the host env
        # is inherited by the docker CLI, not by the container.
        name = f"latveria-sandbox-{os.getpid()}-{int(time.time())}"
        argv = [argv[0], argv[1], "--name", name, *argv[2:]]
        timeout = float(((CONFIG.get("swarm") or {}).get("sandbox") or {}).get("timeout_s") or 3600)
        try:
            return subprocess.run(argv, env={**os.environ}, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            die("sandbox", f"the container exceeded {timeout:.0f}s and was removed")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError) as e:
        die("sandbox", str(e))
