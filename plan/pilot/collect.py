#!/usr/bin/env python3
"""Collect Project Latveria pilot metrics from job state + the human log.

Usage:
  python plan/pilot/collect.py [--state-root PATH] [--human-log PATH]
                               [--json] [--out PATH]

Machine-derived values come from job folders (job.json, round-*/checks.md,
round-*/review-*.md, decision.md, feedback-*.md, rejection.md). Human-entered
values (minutes, interventions, verified, interrupted/recovered) come from
plan/pilot/human-log.csv. Missing human data is reported as "awaiting data",
never guessed.
"""

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def default_state_root() -> Path:
    """The engine's state root: env override, then config.json, then the repo default."""
    override = os.environ.get("LATVERIA_STATE_ROOT")
    if override:
        return Path(override)
    try:
        config = json.loads((ROOT / "latveria" / "config.json").read_text(encoding="utf-8-sig"))
        if config.get("state_root"):
            return Path(config["state_root"])
    except (OSError, ValueError):
        pass
    return ROOT / ".latveria" / "jobs"


DEFAULT_LOG = Path(__file__).resolve().parent / "human-log.csv"


def first_line(path: Path):
    try:
        return path.read_text(encoding="utf-8", errors="replace").split("\n", 1)[0].strip()
    except OSError:
        return None


def section(path: Path, heading: str) -> str:
    if not path.exists():
        return ""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    match = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else ""


def load_jobs(state_root: Path) -> list:
    jobs = []
    if not state_root.exists():
        return jobs
    for directory in sorted(state_root.iterdir()):
        manifest = directory / "job.json"
        if not manifest.exists():
            continue
        try:
            job = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print(f"collect: skipping {directory.name}: {e}", file=sys.stderr)
            continue
        if not isinstance(job, dict) or not job.get("id"):
            print(f"collect: skipping {directory.name}: no id", file=sys.stderr)
            continue
        job["_dir"] = directory
        jobs.append(job)
    return jobs


def round_dirs(directory: Path) -> list:
    """round-N directories in numeric order (round-10 comes after round-2)."""
    found = []
    for path in directory.glob("round-*"):
        try:
            found.append((int(path.name.split("-", 1)[1]), path))
        except (IndexError, ValueError):
            continue
    return [path for _, path in sorted(found)]


def escalation(job: dict) -> tuple:
    """(escalated, reason) from the event log, the current stage and decision.md.

    decision.md is not authoritative: a later approver can overwrite an earlier
    ESCALATE, and the stage can move on after feedback. The event log keeps the
    fact; decision.md supplies the reason when it still holds it.
    """
    transitioned = False
    try:
        for line in (job["_dir"] / "events.jsonl").read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("kind") == "transition" and event.get("to") == "needs-human":
                transitioned = True
    except OSError:
        pass
    decision = job["_dir"] / "decision.md"
    line = first_line(decision)
    escalated = transitioned or job.get("stage") == "needs-human" or line == "ESCALATE"
    reason = ""
    if line == "ESCALATE":
        why = section(decision, "Why")
        reason = (why.splitlines()[0] if why else "").strip()
    return escalated, reason


def load_human_log(path: Path) -> dict:
    rows = {}
    if not path.exists():
        return rows
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            job_id = (row.get("job_id") or "").strip()
            if job_id:
                rows[job_id] = row
    return rows


def number(value):
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def truthy(value):
    text = (value or "").strip().lower()
    if not text:
        return None
    return text in {"yes", "true", "1", "y"}


def summarize(job: dict, human: dict) -> dict:
    directory = job["_dir"]
    rounds = round_dirs(directory)
    gate_attempts = sum(1 for r in rounds if (r / "checks.md").exists())
    first = rounds[0] / "checks.md" if rounds else None
    gate_first_pass = bool(first and first.exists() and first_line(first) == "GATE: PASS")

    reviewed = False
    rework = False
    for round_dir in rounds:
        for review in sorted(round_dir.glob("review-*.md")):
            reviewed = True
            line = first_line(review) or ""
            match = re.match(r"VERDICT:\s*(PASS|CHANGES)", line)
            if (match.group(1) if match else "invalid") == "CHANGES":
                rework = True

    escalated, reason = escalation(job)

    return {
        "id": job["id"],
        "issue": job.get("issue"),
        "title": job.get("title", ""),
        "stage": job.get("stage"),
        "rounds": job.get("round", 0),
        "round_limit": job.get("round_limit"),
        "pr": job.get("pr"),
        "merged": job.get("stage") == "merged",
        "rejected": job.get("stage") == "rejected" or (directory / "rejection.md").exists(),
        "gate_attempts": gate_attempts,
        "gate_first_pass": gate_first_pass,
        "reviewed": reviewed,
        "rework": rework,
        "escalated": escalated,
        "escalation_reason": reason,
        "feedback": len(list(directory.glob("feedback-*.md"))),
        "human_minutes": number(human.get("human_minutes")),
        "interventions": number(human.get("interventions")),
        "verified": truthy(human.get("verified")),
        "interrupted": truthy(human.get("interrupted")),
        "recovered": truthy(human.get("recovered")),
        "pre_estimate_min": number(human.get("pre_estimate_min")),
        "root_cause": (human.get("root_cause") or "").strip(),
        "surface": (human.get("surface") or "").strip(),
        "notes": (human.get("notes") or "").strip(),
    }


def ratio(numerator, denominator):
    return None if not denominator else round(numerator / denominator, 3)


def metrics(rows: list) -> dict:
    started = len(rows)
    completed = [r for r in rows if r["merged"] or r["rejected"] or r["stage"] in {"needs-info", "needs-human"}]
    delivered = [r for r in rows if r["merged"]]
    reached_gate = [r for r in rows if r["gate_attempts"] > 0]
    reviewed = [r for r in rows if r["reviewed"]]
    interrupted = [r for r in rows if r["interrupted"]]
    recovered = [r for r in interrupted if r["recovered"]]
    autonomous = [r for r in delivered if not r["escalated"] and r["feedback"] == 0]
    escalations = [r for r in rows if r["escalated"]]
    reasons = {}
    for row in escalations:
        key = row["escalation_reason"] or "(no reason recorded)"
        reasons[key] = reasons.get(key, 0) + 1

    interventions = [r["interventions"] for r in completed]
    minute_rows = [r["human_minutes"] for r in delivered]
    verified_rows = [r for r in delivered if r["verified"] is not None]

    return {
        "jobs_started": started,
        "jobs_completed_for_run": len(completed),
        "human_intervention_rate": (
            ratio(sum(interventions), len(completed))
            if completed and all(v is not None for v in interventions)
            else None
        ),
        "human_minutes_per_delivery": (
            ratio(sum(minute_rows), len(delivered))
            if delivered and all(v is not None for v in minute_rows)
            else None
        ),
        "autonomous_completion_rate": ratio(len(autonomous), started),
        "first_pass_gate_success_rate": ratio(
            sum(1 for r in reached_gate if r["gate_first_pass"]), len(reached_gate)
        ),
        "rework_rate_after_review": ratio(sum(1 for r in reviewed if r["rework"]), len(reviewed)),
        "escalation_rate": ratio(len(escalations), started),
        "escalation_reasons": reasons,
        "recovery_rate": ratio(len(recovered), len(interrupted)),
        "verified_delivery_rate": ratio(
            sum(1 for r in verified_rows if r["verified"]), len(verified_rows)
        ),
        "manual_baseline_minutes": sum(
            r["pre_estimate_min"] for r in rows if r["pre_estimate_min"] is not None
        ) or None,
        "surfaces": sorted({r["surface"] for r in rows if r["surface"]}),
    }


LABELS = {
    "human_intervention_rate": "Human intervention rate",
    "human_minutes_per_delivery": "Human minutes per delivered feature",
    "autonomous_completion_rate": "Autonomous completion rate",
    "first_pass_gate_success_rate": "First-pass gate success rate",
    "rework_rate_after_review": "Rework rate after review",
    "escalation_rate": "Escalation rate",
    "recovery_rate": "Recovery rate",
    "verified_delivery_rate": "Verified delivery rate",
}


def cell(value) -> str:
    """One Markdown table cell: no pipes, no newlines."""
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def render(rows: list, summary: dict) -> str:
    def value(key):
        v = summary[key]
        return "awaiting data" if v is None else str(v)

    lines = [
        "# Latveria pilot report",
        "",
        f"Jobs found: {summary['jobs_started']} · surfaces: {', '.join(summary['surfaces']) or '-'}"
        f" · manual baseline (min): {summary['manual_baseline_minutes'] or 'awaiting data'}",
        "",
        "## Metrics (vision §7)",
        "",
        "| Metric | Value |",
        "| :--- | :--- |",
    ]
    for key, label in LABELS.items():
        lines.append(f"| {label} | {value(key)} |")
    reasons = summary["escalation_reasons"]
    lines.append(
        "| Escalation reasons | "
        + (", ".join(f"{k} ({v})" for k, v in reasons.items()) if reasons else "none recorded")
        + " |"
    )
    lines += [
        "",
        "## Jobs",
        "",
        "| Job | Issue | Stage | Rounds | Gate | Reviewed | Escalated | Human min | Verified | Root cause |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for row in rows:
        cells = [
            row["id"],
            f"#{row['issue']}",
            row["stage"],
            f"{row['rounds']}/{row['round_limit']}",
            "first-pass" if row["gate_first_pass"] else ("failed" if row["gate_attempts"] else "-"),
            ("yes" if row["reviewed"] else "-") + (" (changes)" if row["rework"] else ""),
            "yes" if row["escalated"] else "-",
            row["human_minutes"] if row["human_minutes"] is not None else "awaiting data",
            row["verified"] if row["verified"] is not None else "awaiting data",
            row["root_cause"] or "-",
        ]
        lines.append("| " + " | ".join(cell(c) for c in cells) + " |")
    if not rows:
        lines.append("| _(no jobs yet)_ | | | | | | | | | |")
    return "\n".join(lines) + "\n"


def main(argv) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state-root", type=Path, default=default_state_root())
    parser.add_argument("--human-log", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    parser.add_argument("--out", type=Path, help="write the markdown report to this file")
    args = parser.parse_args(argv)

    human = load_human_log(args.human_log)
    rows = [summarize(job, human.get(job["id"], {})) for job in load_jobs(args.state_root)]
    summary = metrics(rows)

    if args.json:
        print(json.dumps({"summary": summary, "jobs": rows}, indent=2))
        return
    report = render(rows, summary)
    print(report)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
        print(f"written: {args.out}")


if __name__ == "__main__":
    main(sys.argv[1:])
