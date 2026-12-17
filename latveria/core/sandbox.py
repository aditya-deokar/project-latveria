"""Hardened execution plans: the container argv for untrusted work (S5).

Pure and config-driven: nothing here calls Docker, so it is testable
everywhere. The engine stays on the host; this module only describes how to
isolate a command: no credentials, no host network by default, a read-only
view of the worktree, a scratch workspace, dropped capabilities and limits.
"""

from __future__ import annotations

import os

DEFAULTS = {
    "image": "python:3.12-slim",
    "network": "none",
    "cpus": 1,
    "memory_mb": 2048,
    "pids_limit": 256,
    "user": None,
}


def settings(config: dict) -> dict:
    """The hardened-mode settings, defaults filled in.

    The default container user is the caller's own uid:gid on POSIX (non-root
    when Latveria itself is not root, and the scratch mount stays writable).
    On Windows there is no uid, so the image's user applies.
    """
    merged = dict(DEFAULTS)
    merged.update((config.get("swarm") or {}).get("sandbox") or {})
    getuid, getgid = getattr(os, "getuid", None), getattr(os, "getgid", None)
    if merged.get("user") is None and getuid is not None and getgid is not None:
        merged["user"] = f"{getuid()}:{getgid()}"
    return merged


def build_plan(config: dict, worktree, command, *, scratch, network=None, env_names=(), user=None) -> dict:
    """Everything docker_argv needs. `scratch` is the only writable mount."""
    base = settings(config)
    return {
        "image": base["image"],
        "network": network or base["network"],
        "cpus": base["cpus"],
        "memory_mb": base["memory_mb"],
        "pids_limit": base["pids_limit"],
        "user": user if user is not None else base["user"],
        "worktree": str(worktree),
        "scratch": str(scratch),
        "command": [str(a) for a in command],
        "env_names": [str(n) for n in env_names],
    }


def docker_argv(plan: dict) -> list:
    """The docker command line.

    Credentials never enter the argv: only environment variable *names* are
    passed through (`-e NAME`), and Docker reads their values from the caller's
    environment. The worktree is read-only; only the scratch directory is
    writable. The root filesystem is read-only with a small tmpfs for /tmp.
    """
    argv = [
        "docker", "run", "--rm", "-i",
        "--network", str(plan["network"]),
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--read-only",
        "--tmpfs", "/tmp:rw,size=64m",
        "--pids-limit", str(plan["pids_limit"]),
        "--memory", f"{plan['memory_mb']}m",
        "--cpus", str(plan["cpus"]),
        "-v", f"{plan['worktree']}:/repo:ro",
        "-v", f"{plan['scratch']}:/workspace:rw",
        "-w", "/workspace",
        "-e", "PYTHONDONTWRITEBYTECODE=1",
    ]
    for name in plan["env_names"]:
        argv += ["-e", name]
    if plan.get("user"):
        argv += ["--user", str(plan["user"])]
    argv.append(str(plan["image"]))
    argv += [str(a) for a in plan["command"]]
    return argv
