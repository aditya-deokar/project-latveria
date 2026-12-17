#!/usr/bin/env python3
"""Map intake's risk and surfaces to the job's inspector set.

Usage:
  route.py <job-id> [--json]

Reads `risk` and `surfaces` from intake.md (through job.json), looks them up in
config.json's `routing` and `surface_reviewers` tables, and records the result
in job.json with `job.py agents`. Prints the inspector set.

Heuristics: every job gets the reviewers for its risk level; each affected
surface then adds (or overrides) its own inspectors and model tiers. Unknown
risk or surface values are a hard error, never a silent default.
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import ENGINE, Refused, die, load_config, read_job, safe_name, state_root  # noqa: E402
from latveria.core.policy import route_reviewers  # noqa: E402

CONFIG = load_config()
STATE = state_root(CONFIG)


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
    die("route", f"no job for issue #{arg}")


def main(argv) -> None:
    if not argv or argv[0].startswith("-"):
        die("route", "usage: route.py <job-id|issue> [--json]")
    job_id = resolve_job_id(argv[0])
    as_json = "--json" in argv[1:]
    job_py = str(ENGINE / "bin" / "job.py")

    res = subprocess.run([sys.executable, job_py, "sync", job_id], capture_output=True, text=True)
    if res.returncode != 0:
        die("route", res.stderr.strip() or res.stdout.strip())
    job = read_job(STATE / job_id / "job.json")
    intake = job.get("intake")
    if not intake:
        die("route", f"{job_id} has no intake.md")

    try:
        inspectors = route_reviewers(CONFIG, intake["risk"], intake["surfaces"])
    except Refused as e:
        die("route", str(e))

    agents = {"reviewers": inspectors}
    res = subprocess.run(
        [sys.executable, job_py, "agents", job_id, json.dumps(agents)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        die("route", res.stderr.strip() or res.stdout.strip())

    if as_json:
        print(json.dumps(agents))
    else:
        print(f"{job_id}: inspectors " + ", ".join(f"{k} {v}" for k, v in inspectors.items()))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, OSError) as e:
        die("route", str(e))
