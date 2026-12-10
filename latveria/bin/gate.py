#!/usr/bin/env python3
"""The deterministic gate: does the job's branch pass the repository's checks?

Usage:
  gate.py <job-id>              write round-N/checks.md; exit 0 on PASS, 1 on FAIL
  gate.py <job-id> --merge      same, as round-N/merge-checks.md
  gate.py <job-id> --json       print machine-readable evidence
  gate.py <job-id> --checks "<command>"   override the configured checks command

The gate runs the main checkout's checks inside the job's worktree, so a
branch can't change the checks it is judged by. It also fails when the branch
modifies or deletes a file matching config.json `protected_paths` (fnmatch
patterns, where `*` also matches `/`). Adding new files is fine.
"""

import fnmatch
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import (  # noqa: E402
    base_ref,
    die,
    git,
    load_config,
    now,
    state_root,
)

CONFIG = load_config()
STATE = state_root(CONFIG)
TAIL = 80


def protected_changes(worktree: Path) -> list:
    """Existing files under protected_paths that the branch modified or deleted."""
    diff = git("diff", "--name-status", f"{base_ref(CONFIG)}...HEAD", cwd=worktree).stdout
    hits = []
    for line in diff.splitlines():
        parts = line.split("\t")
        status, paths = parts[0], parts[1:]
        if status.startswith("A"):
            continue
        old = paths[0]  # for renames and copies, the original path
        if any(fnmatch.fnmatch(old, pattern) for pattern in CONFIG["protected_paths"]):
            hits.append(f"{status[0]} {old}")
    return hits


def checks_argv(override):
    if override:
        return shlex.split(override, posix=(os.name != "nt"))
    if CONFIG.get("checks_argv"):
        return [str(a) for a in CONFIG["checks_argv"]]
    command = CONFIG.get("checks_command") or "bash latveria/checks.sh"
    return shlex.split(command, posix=(os.name != "nt"))


def run_checks(worktree: Path, argv: list):
    start = time.monotonic()
    res = subprocess.run(argv, cwd=str(worktree), capture_output=True, text=True)
    log = (res.stdout or "") + (res.stderr or "")
    return res.returncode, log, int(time.monotonic() - start)


def resolve_job_id(arg: str) -> str:
    """Accept a job id or an issue number."""
    if not arg.isdigit():
        return arg
    if STATE.exists():
        for path in sorted(STATE.iterdir()):
            manifest = path / "job.json"
            if manifest.exists():
                data = json.loads(manifest.read_text(encoding="utf-8"))
                if data.get("issue") == int(arg):
                    return path.name
    die("gate", f"no job for issue #{arg}")


def gate(job_id: str, merge: bool, checks: str, as_json: bool) -> int:
    job_id = resolve_job_id(job_id)
    job_path = STATE / job_id / "job.json"
    if not job_path.exists():
        die("gate", f"no job {job_id}")
    job = json.loads(job_path.read_text(encoding="utf-8"))
    worktree = Path(job["worktree"])
    if not worktree.exists():
        die("gate", f"worktree missing: {worktree}")
    if job["round"] < 1:
        die("gate", f"{job_id} hasn't started a build round")
    round_path = STATE / job_id / f"round-{job['round']}"
    round_path.mkdir(parents=True, exist_ok=True)

    commit = git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
    protected = protected_changes(worktree)
    dirty = git("status", "--porcelain", cwd=worktree).stdout.strip()
    argv = checks_argv(checks)
    code, log, seconds = run_checks(worktree, argv)

    problems = []
    if code != 0:
        problems.append(f"checks failed with exit {code}")
    if protected:
        problems.append("protected paths changed: " + ", ".join(protected))
    if dirty:
        problems.append("worktree has uncommitted changes")
    verdict = "PASS" if not problems else "FAIL"

    name = "merge-checks" if merge else "checks"
    (round_path / f"{name}.log").write_text(log, encoding="utf-8")
    evidence = {
        "verdict": verdict,
        "commit": commit,
        "checked_at": now(),
        "checks": {"argv": argv, "exit_code": code, "seconds": seconds},
        "protected_paths": protected,
        "worktree_dirty": bool(dirty),
    }
    (round_path / f"{name}.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    tail = "\n".join(log.rstrip().splitlines()[-TAIL:])
    summary = [
        f"checks {'passed' if code == 0 else f'failed with exit {code}'} in {seconds}s",
        f"Protected paths: {'changed: ' + ', '.join(protected) if protected else 'none changed'}",
        f"Worktree: {'dirty' if dirty else 'clean'}",
        f"Commit {commit[:7]}" + (", synced with the base before merging" if merge else ""),
    ]
    (round_path / f"{name}.md").write_text(
        f"GATE: {verdict}\nCOMMIT: {commit}\n\n"
        "## Summary\n" + "\n".join(f"- {s}" for s in summary) + "\n\n"
        "## Protected paths\n"
        + ("\n".join(f"- {p}" for p in protected) if protected else "None changed.")
        + f"\n\n## checks\nExit {code} in {seconds}s. Last {TAIL} lines of {name}.log:\n\n```\n{tail}\n```\n",
        encoding="utf-8",
    )

    if as_json:
        print(json.dumps(evidence))
    else:
        print(
            f"GATE: {verdict} ({job_id} round {job['round']}, checks exit {code} in {seconds}s"
            + (f", protected paths changed: {', '.join(protected)}" if protected else "")
            + ")"
        )
    return 0 if verdict == "PASS" else 1


def main(argv) -> None:
    args, merge, as_json, checks = [], False, False, None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--merge":
            merge = True
        elif a == "--json":
            as_json = True
        elif a == "--checks" and i + 1 < len(argv):
            checks = argv[i + 1]
            i += 1
        elif a == "--job" and i + 1 < len(argv):
            args.append(argv[i + 1])
            i += 1
        elif a.startswith("-"):
            die("gate", __doc__.strip())
        else:
            args.append(a)
        i += 1
    if len(args) != 1:
        die("gate", __doc__.strip())
    sys.exit(gate(args[0], merge, checks, as_json))


if __name__ == "__main__":
    main(sys.argv[1:])
