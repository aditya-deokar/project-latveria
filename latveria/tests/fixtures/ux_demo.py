#!/usr/bin/env python3
"""Build a throwaway Latveria state root that reproduces the 2026-12-17 report.

Three jobs, no GitHub, no git:

  001-merged-brief      merged, ended, worktree gone
  002-editor-focus...   intake for 24 minutes with NO agent session
  003-live-build        build with a recorded live agent session

The current (0.3.0) board derives "running" from the stage, so both 002 and
003 render green and the footer counts two running jobs even though only 003
has an agent. After Phase 1 the same fixture must render 002 as idle.

It also copies dashboard.html beside the jobs so the board can be served with:

  python -m http.server 8765 --directory <root>
  http://127.0.0.1:8765/dashboard.html?jobs=/jobs/

Usage:
  python latveria/tests/fixtures/ux_demo.py [--root DIR] [--now ISO] [--quiet]
"""

from __future__ import annotations

import argparse
import json
import shutil
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DASHBOARD = REPO / "latveria" / "dashboard.html"
OWNED = ("001-merged-brief", "002-editor-focus-safe-panels", "003-live-build")


def iso(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def parse_now(value: str | None) -> datetime:
    if not value:
        return datetime.now(timezone.utc).replace(microsecond=0)
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def base_job(job_id: str, issue: int, title: str, when: datetime) -> dict:
    return {
        "schema": 1,
        "id": job_id,
        "issue": issue,
        "title": title,
        "issue_url": "",
        "pr": None,
        "pr_url": None,
        "branch": f"latveria/{job_id}",
        "worktree": "",  # filled by the caller
        "stage": "intake",
        "round": 0,
        "round_limit": 3,
        "intake": None,
        "agents": {"reviewers": {}},
        "gate": None,
        "reviews": {},
        "cost_usd": 0.0,
        "started": iso(when),
        "ended": None,
        "stage_since": iso(when),
    }


def event(at: datetime, **fields) -> dict:
    return {"at": iso(at), **fields}


def events(path: Path, rows: list[dict]) -> None:
    write(path, "".join(json.dumps(row) + "\n" for row in rows))


def merged_job(root: Path, now: datetime) -> dict:
    started, ended = now - timedelta(hours=3), now - timedelta(hours=2)
    job = base_job("001-merged-brief", 101, "Add a focus ring to the toolbar", started)
    job.update(
        stage="merged",
        round=1,
        intake={"decision": "ACCEPT", "risk": "low", "surfaces": ["ui"], "rescoped": False},
        agents={"reviewers": {"code": "flash"}},
        gate="PASS",
        reviews={"code": "PASS"},
        cost_usd=0.42,
        pr=7,
        ended=iso(ended),
        stage_since=iso(ended),
        worktree=str(root / "worktrees" / job["id"]),
    )
    job_dir = root / "jobs" / job["id"]
    write(job_dir / "issue.md", "# Issue #101: Add a focus ring to the toolbar\n\nOpened by @octocat.\n")
    write(
        job_dir / "intake.md",
        "DECISION: ACCEPT\nRISK: low\nSURFACES: ui\nRESCOPED: no\n\n"
        "## Summary\n- Small, self-contained styling change.\n",
    )
    write(job_dir / "spec.md", "# Spec\n\nA focus ring on toolbar buttons.\n")
    write(job_dir / "build.md", "STATUS: READY\n\n## Summary\n- Added the ring and a test.\n")
    write(job_dir / "decision.md", "APPROVE\n\n## Summary\n- Reviewed and approved.\n")
    write(
        job_dir / "round-1" / "checks.md",
        "GATE: PASS\nCOMMIT: 1a2b3c4\n\n## Summary\n- 12 tests passed.\n",
    )
    write(
        job_dir / "round-1" / "review-code.md",
        "VERDICT: PASS\n\n## Summary\n- Small and correct.\n",
    )
    events(
        job_dir / "events.jsonl",
        [
            event(started, kind="transition", **{"from": "intake", "to": "spec"}, round=1),
            event(started + timedelta(minutes=20), kind="transition", **{"from": "spec", "to": "build"}, round=1),
            event(started + timedelta(minutes=40), kind="transition", **{"from": "build", "to": "gate"}, round=1),
            event(started + timedelta(minutes=45), kind="transition", **{"from": "gate", "to": "review"}, round=1),
            event(started + timedelta(minutes=55), kind="transition", **{"from": "review", "to": "approve"}, round=1),
            event(started + timedelta(minutes=58), kind="transition", **{"from": "approve", "to": "merging"}, round=1),
            event(ended, kind="transition", **{"from": "merging", "to": "merged"}, round=1),
        ],
    )
    return job


def idle_job(root: Path, now: datetime) -> dict:
    started = now - timedelta(minutes=24)
    job = base_job(
        "002-editor-focus-safe-panels",
        102,
        "Editor focus: keep the panel inside the viewport",
        started,
    )
    job["worktree"] = str(root / "worktrees" / job["id"])
    job_dir = root / "jobs" / job["id"]
    write(
        job_dir / "issue.md",
        "# Issue #102: Editor focus: keep the panel inside the viewport\n\n"
        "Opened by @octocat.\n\n## Body\n\nThe side panel can overflow when the editor is narrow.\n",
    )
    events(job_dir / "events.jsonl", [event(started, kind="job_created", issue=102)])
    return job


def live_job(root: Path, now: datetime) -> dict:
    started = now - timedelta(minutes=12)
    agent_started = now - timedelta(minutes=11)
    job = base_job("003-live-build", 103, "Settings page: group the toggles", started)
    job.update(
        stage="build",
        round=1,
        intake={"decision": "ACCEPT", "risk": "medium", "surfaces": ["ui"], "rescoped": False},
        agents={
            "reviewers": {"code": "inherit", "ux": "inherit"},
            "current": {
                "stage": "build",
                "name": "latveria-builder",
                "session": "ses_demo003",
                "url": None,
                "started": iso(agent_started),
            },
        },
        cost_usd=0.18,
        worktree=str(root / "worktrees" / job["id"]),
    )
    job_dir = root / "jobs" / job["id"]
    write(
        job_dir / "issue.md",
        "# Issue #103: Settings page: group the toggles\n\nOpened by @octocat.\n",
    )
    write(
        job_dir / "intake.md",
        "DECISION: ACCEPT\nRISK: medium\nSURFACES: ui\nRESCOPED: no\n\n"
        "## Summary\n- Touches the settings layout only.\n",
    )
    write(job_dir / "spec.md", "# Spec\n\nGroup the toggles by section.\n")
    write(job_dir / "build.md", "STATUS: READY\n\n## Summary\n- Sections are grouped.\n")
    events(
        job_dir / "events.jsonl",
        [
            event(started, kind="transition", **{"from": "intake", "to": "spec"}, round=1),
            event(started + timedelta(minutes=1), kind="transition", **{"from": "spec", "to": "build"}, round=1),
            event(
                agent_started,
                kind="agent",
                action="start",
                stage="build",
                agent="latveria-builder",
                session="ses_demo003",
            ),
        ],
    )
    return job


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", help="state root to write (default: a fresh temp dir)")
    parser.add_argument("--now", help="ISO timestamp used as 'now' (default: the clock)")
    parser.add_argument("--quiet", action="store_true", help="print only the root")
    args = parser.parse_args()

    now = parse_now(args.now)
    root = Path(args.root).resolve() if args.root else Path(tempfile.mkdtemp(prefix="latveria-ux-demo-"))

    # Rebuild only the jobs this fixture owns; never delete unrelated state.
    for job_id in OWNED:
        shutil.rmtree(root / "jobs" / job_id, ignore_errors=True)
    (root / "jobs").mkdir(parents=True, exist_ok=True)
    (root / "worktrees").mkdir(exist_ok=True)

    jobs = [merged_job(root, now), idle_job(root, now), live_job(root, now)]
    for job in jobs:
        write(root / "jobs" / job["id"] / "job.json", json.dumps(job, indent=2) + "\n")
        if job["stage"] != "merged":
            worktree = Path(job["worktree"])
            worktree.mkdir(parents=True, exist_ok=True)
            write(worktree / ".keep", "demo worktree\n")

    if DASHBOARD.exists():
        shutil.copyfile(DASHBOARD, root / "dashboard.html")

    if not args.quiet:
        print(f"state root: {root / 'jobs'}")
        print(f"serve:      python -m http.server 8765 --directory \"{root}\"")
        print("board:      http://127.0.0.1:8765/dashboard.html?jobs=/jobs/")
        print("jobs:       " + ", ".join(j["id"] for j in jobs))
    else:
        print(root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
