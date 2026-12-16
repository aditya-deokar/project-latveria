#!/usr/bin/env python3
"""The deterministic gate: does the job's branch pass the repository's checks?

Usage:
  gate.py <job-id>              write round-N/checks.md; exit 0 on PASS, 1 on FAIL
  gate.py <job-id> --merge      same, as round-N/merge-checks.md
  gate.py <job-id> --variant <id>  same for a variant's side worktree, under round-N/variants/<id>/
  gate.py <job-id> --json       print machine-readable evidence
  gate.py <job-id> --checks "<command>"   override the configured checks command

The gate runs the main checkout's checks inside the job's worktree, so a
branch can't change the checks it is judged by. It also fails when the branch
modifies or deletes a file matching config.json `protected_paths` (fnmatch
patterns, where `*` also matches `/`). Adding new files is fine.
"""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import (  # noqa: E402
    Refused,
    base_ref,
    die,
    git,
    load_config,
    now,
    read_job,
    safe_name,
    state_root,
)
from latveria.core.policy import checks_argv as resolve_checks  # noqa: E402
from latveria.core.policy import protected_changes  # noqa: E402

CONFIG = load_config()
STATE = state_root(CONFIG)
TAIL = 80
CHECKS_TIMEOUT = float(CONFIG.get("checks_timeout_s") or 3600)


def run_checks(worktree: Path, argv: list):
    """Run the checks with a timeout; kill the whole process tree on expiry."""
    start = time.monotonic()
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(
        argv, cwd=str(worktree), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **kwargs
    )
    try:
        out, err = proc.communicate(timeout=CHECKS_TIMEOUT)
        return proc.returncode, (out or "") + (err or ""), int(time.monotonic() - start)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            import signal

            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
        out, err = proc.communicate()
        log = (out or "") + (err or "") + f"\n[latveria] checks timed out after {CHECKS_TIMEOUT:.0f}s and were killed\n"
        return 124, log, int(time.monotonic() - start)


def resolve_job_id(arg: str) -> str:
    """Accept a job id or an issue number."""
    if not arg.isdigit():
        return safe_name(arg, "job id")
    if STATE.exists():
        for path in sorted(STATE.iterdir()):
            manifest = path / "job.json"
            if manifest.exists():
                data = read_job(manifest)
                if data.get("issue") == int(arg):
                    return path.name
    die("gate", f"no job for issue #{arg}")


def gate(job_id: str, merge: bool, checks: str, as_json: bool, variant: str = None) -> int:
    job_id = resolve_job_id(job_id)
    job_path = STATE / job_id / "job.json"
    if not job_path.exists():
        die("gate", f"no job {job_id}")
    job = read_job(job_path)
    if variant:
        if merge:
            die("gate", "--variant and --merge cannot be combined")
        match = next((v for v in job.get("variants") or [] if v.get("id") == variant), None)
        if not match:
            die("gate", f"no variant {variant} on {job_id}")
        worktree = Path(match["worktree"])
        round_path = STATE / job_id / f"round-{job['round']}" / "variants" / variant
    else:
        worktree = Path(job["worktree"])
        round_path = STATE / job_id / f"round-{job['round']}"
    if not worktree.exists():
        die("gate", f"worktree missing: {worktree}")
    if job["round"] < 1:
        die("gate", f"{job_id} hasn't started a build round")
    round_path.mkdir(parents=True, exist_ok=True)

    commit = git("rev-parse", "HEAD", cwd=worktree).stdout.strip()
    diff = git("diff", "--name-status", f"{base_ref(CONFIG)}...HEAD", cwd=worktree).stdout
    protected = protected_changes(diff, CONFIG["protected_paths"])
    dirty = git("status", "--porcelain", cwd=worktree).stdout.strip()
    argv = resolve_checks(CONFIG, override=checks, posix=(os.name != "nt"))

    problems = []
    if protected:
        problems.append("protected paths changed: " + ", ".join(protected))
    if dirty:
        problems.append("worktree has uncommitted changes")
    if protected:
        # Never execute code from a branch that is already weakening its judges.
        code, log, seconds = None, "", 0
    else:
        code, log, seconds = run_checks(worktree, argv)
        if code != 0:
            problems.append(f"checks failed with exit {code}")
        if git("status", "--porcelain", cwd=worktree).stdout.strip() and not dirty:
            problems.append("the checks changed the worktree")
    verdict = "PASS" if not problems else "FAIL"

    name = "merge-checks" if merge else "checks"
    (round_path / f"{name}.log").write_text(log, encoding="utf-8")
    evidence = {
        "verdict": verdict,
        "commit": commit,
        "checked_at": now(),
        "checks": {"argv": argv, "ran": code is not None, "exit_code": code, "seconds": seconds},
        "protected_paths": protected,
        "worktree_dirty": bool(dirty),
    }
    if variant:
        evidence["variant"] = variant
    (round_path / f"{name}.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")

    tail = "\n".join(log.rstrip().splitlines()[-TAIL:])
    checks_line = (
        "checks not run: protected paths changed" if code is None
        else f"checks {'passed' if code == 0 else f'failed with exit {code}'} in {seconds}s"
    )
    summary = [
        checks_line,
        f"Protected paths: {'changed: ' + ', '.join(protected) if protected else 'none changed'}",
        f"Worktree: {'dirty' if dirty else 'clean'}",
        f"Commit {commit[:7]}",
    ] + [f"Problem: {problem}" for problem in problems]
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
    args, merge, as_json, checks, variant = [], False, False, None, None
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
        elif a == "--variant" and i + 1 < len(argv):
            variant = argv[i + 1]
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
    sys.exit(gate(args[0], merge, checks, as_json, variant))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, OSError) as e:
        print(f"gate: {e}", file=sys.stderr)
        sys.exit(2)
