#!/usr/bin/env python3
"""Measurement baseline: per-job metrics from the engine's own records (S0).

Reads every job under the state root (job.json, events.jsonl and round-N
artifacts) and prints per-job numbers plus an aggregate for the vision §7
metrics. It never changes job state.

Usage:
  metrics.py [<job>...]        job id or issue number; default: every job
  metrics.py --calibrate [--runs N] [--checks "<command>"]   run the checks N times and report noise
  metrics.py --json            machine-readable output
  metrics.py --noise           spread across repeated runs of the same issue
  metrics.py --out <path>      also write the markdown report

Columns:
  rounds   build rounds used / round limit
  gate 1st round-1 gate verdict (PASS/FAIL/-)
  gates    passing gate checks / gate checks across all rounds
  changes  review verdicts asking for CHANGES / all review verdicts
  esc      transitions to needs-human
  cost     job.json cost_usd
  wall     started -> ended (or now)
"""

import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import REPO, Refused, atomic_write, die, load_config, now, safe_name, state_root  # noqa: E402
from latveria.core.artifacts import (  # noqa: E402
    FileArtifactStore,
    read_first_line,
    read_header,
)
from latveria.core.policy import checks_argv  # noqa: E402

CONFIG = load_config()
STATE = state_root(CONFIG, create=False)
STORE = FileArtifactStore(STATE)


# ---- reading ----------------------------------------------------------------


def _ts(value):
    """Parse the engine's UTC timestamps; None when absent or malformed."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _hm(seconds) -> str:
    if seconds is None:
        return "-"
    minutes = int(seconds // 60)
    return f"{minutes // 60}h{minutes % 60:02d}m" if minutes >= 60 else f"{minutes}m"


def _read(job_dir: Path) -> dict:
    try:
        return json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _job_dirs(args) -> list:
    dirs = sorted(p for p in STATE.iterdir() if (p / "job.json").exists()) if STATE.exists() else []
    if not args:
        return dirs
    picked = []
    for arg in args:
        if arg.isdigit():
            matches = [d for d in dirs if _read(d).get("issue") == int(arg)]
            if not matches:
                die("metrics", f"no job for issue #{arg}")
            picked.append(matches[0])
        else:
            job_dir = STATE / safe_name(arg, "job id")
            if not (job_dir / "job.json").exists():
                die("metrics", f"no job {arg}")
            picked.append(job_dir)
    return picked


def _rounds(job_dir: Path) -> list:
    """round-N directories, in numeric order."""
    found = []
    for path in job_dir.glob("round-*"):
        try:
            found.append((int(path.name.split("-", 1)[1]), path))
        except (IndexError, ValueError):
            continue
    return [path for _, path in sorted(found)]


def _gates(job_dir: Path) -> list:
    """(round dir, PASS|FAIL) for every round whose checks.md has a verdict."""
    out = []
    for round_path in _rounds(job_dir):
        verdict = read_header(round_path / "checks.md").get("GATE")
        if verdict in ("PASS", "FAIL"):
            out.append((round_path.name, verdict))
    return out


def _first_gate(job_dir: Path):
    """Round 1's verdict specifically: a later round is not a first pass."""
    verdict = read_header(job_dir / "round-1" / "checks.md").get("GATE")
    return verdict if verdict in ("PASS", "FAIL") else None


def _reviews(job_dir: Path) -> list:
    """(round dir, reviewer, PASS|CHANGES) for every written review verdict."""
    out = []
    for round_path in _rounds(job_dir):
        for path in sorted(round_path.glob("review-*.md")):
            line = read_first_line(path) or ""
            if line.startswith("VERDICT:"):
                out.append((round_path.name, path.stem.removeprefix("review-"), line.split(":", 1)[1].strip()))
    return out


def _events(job: dict) -> list:
    try:
        return STORE.events(job["id"])
    except (OSError, ValueError, KeyError):
        return []


def _stage_seconds(job: dict, events: list) -> dict:
    """Seconds spent in each stage, from the transition events (started -> now)."""
    start = _ts(job.get("started"))
    end = _ts(job.get("ended")) or datetime.now(timezone.utc)
    spent: dict = {}
    stage, since = None, start
    for event in events:
        if event.get("kind") != "transition":
            continue
        at = _ts(event.get("at"))
        if at is None:
            continue
        if stage is None:
            stage = event.get("from")
        if stage and since and at >= since:
            spent[stage] = spent.get(stage, 0) + (at - since).total_seconds()
        stage, since = event.get("to"), at
    if stage and since and end >= since:
        spent[stage] = spent.get(stage, 0) + (end - since).total_seconds()
    return {name: round(value) for name, value in spent.items()}


def _escalations(job: dict, events: list) -> int:
    count = sum(1 for e in events if e.get("kind") == "transition" and e.get("to") == "needs-human")
    if job.get("stage") == "needs-human":
        return max(count, 1)
    return count


def _usage(events: list):
    """Tokens and cost recorded by `job.py cost`, or None when no turn was recorded."""
    rows = [e for e in events if e.get("kind") == "usage"]
    if not rows:
        return None
    return {
        "in": sum(int(e.get("tokens_in") or 0) for e in rows),
        "out": sum(int(e.get("tokens_out") or 0) for e in rows),
        "usd": round(sum(float(e.get("usd") or 0) for e in rows), 6),
    }


def _outcome(job: dict) -> str:
    stage = job.get("stage")
    if stage == "merged":
        return "merged"
    if stage == "rejected":
        return "rejected"
    if stage == "needs-human":
        return "escalated"
    if stage == "needs-info":
        return "needs-info"
    return "active"


# ---- per job ----------------------------------------------------------------


def job_metrics(job_dir: Path) -> dict:
    job = _read(job_dir)
    events = _events(job)
    gates = _gates(job_dir)
    reviews = _reviews(job_dir)
    passed = sum(1 for _, verdict in gates if verdict == "PASS")
    start, end = _ts(job.get("started")), _ts(job.get("ended"))
    wall = round(((end or datetime.now(timezone.utc)) - start).total_seconds()) if start else None
    return {
        "job": job.get("id"),
        "issue": job.get("issue"),
        "title": job.get("title", ""),
        "stage": job.get("stage", "?"),
        "outcome": _outcome(job),
        "round": job.get("round", 0),
        "round_limit": job.get("round_limit", 0),
        "gate_first": _first_gate(job_dir),
        "gates_passed": passed,
        "gates_total": len(gates),
        "gate_rate": round(passed / len(gates), 4) if gates else None,
        "reviews": len(reviews),
        "review_changes": sum(1 for _, _, verdict in reviews if verdict == "CHANGES"),
        "escalations": _escalations(job, events),
        "cost_usd": round(float(job.get("cost_usd") or 0), 4),
        "tokens": _usage(events),
        "wall_seconds": wall,
        "stage_seconds": _stage_seconds(job, events),
        "events": len(events),
    }


# ---- aggregate --------------------------------------------------------------


def _ratio(num, den):
    return round(num / den, 4) if den else None


def aggregate(rows: list) -> dict:
    gated = [r for r in rows if r["gate_first"] in ("PASS", "FAIL")]
    merged = [r for r in rows if r["outcome"] == "merged"]
    walls = [r["wall_seconds"] for r in rows if r["wall_seconds"] is not None]
    return {
        "jobs": len(rows),
        "merged": len(merged),
        "rejected": sum(1 for r in rows if r["outcome"] == "rejected"),
        "escalated": sum(1 for r in rows if r["outcome"] == "escalated"),
        "active": sum(1 for r in rows if r["outcome"] == "active"),
        "first_pass_gate": _ratio(sum(1 for r in gated if r["gate_first"] == "PASS"), len(gated)),
        "first_pass_gate_n": len(gated),
        "rework": _ratio(sum(1 for r in rows if r["round"] > 1), sum(1 for r in rows if r["round"] >= 1)),
        "escalation_rate": _ratio(sum(1 for r in rows if r["escalations"]), len(rows)),
        "autonomous_completion": _ratio(sum(1 for r in merged if not r["escalations"]), len(merged)),
        "mean_rounds": (
            round(statistics.mean([r["round"] for r in rows if r["round"] > 0]), 2)
            if any(r["round"] > 0 for r in rows) else None
        ),
        "median_wall_seconds": round(statistics.median(walls)) if walls else None,
        "total_cost_usd": round(sum(r["cost_usd"] for r in rows), 2),
    }


def noise_report(rows: list, key: str = "issue") -> list:
    """Spread across repeated runs of the same case: the S0 calibration input."""
    groups: dict = {}
    for row in rows:
        groups.setdefault(row.get(key), []).append(row)
    out = []
    for group, runs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        if len(runs) < 2:
            continue
        rates = [r["gate_rate"] for r in runs if r["gate_rate"] is not None]
        costs = [r["cost_usd"] for r in runs]
        out.append(
            {
                "group_by": key,
                "group": group,
                "runs": len(runs),
                "gate_rates": rates,
                "gate_spread": round(max(rates) - min(rates), 4) if len(rates) >= 2 else None,
                "gate_sd": round(statistics.stdev(rates), 4) if len(rates) >= 2 else None,
                "cost_sd": round(statistics.stdev(costs), 4) if len(costs) >= 2 else None,
            }
        )
    return out


# ---- calibration ------------------------------------------------------------


def calibrate(runs: int, as_json: bool, out, checks=None) -> None:
    """Measure the noise of the repository checks on one unchanged tree.

    Repeated runs of the same code estimate how far a pass rate can move by
    luck alone; the largest observed spread is the floor for
    ``forge.noise_pass_rate``. Seconds are reported too because the forge's
    speed rule compares geometric means.
    """
    argv = checks_argv(CONFIG, override=checks, posix=(os.name != "nt"))
    if not argv:
        die("metrics", "no checks command configured")
    timeout = float(CONFIG.get("checks_timeout_s") or 3600)
    results = []
    for _ in range(runs):
        start = time.monotonic()
        error = None
        try:
            code = subprocess.run(argv, cwd=str(REPO), capture_output=True, text=True, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code, error = None, "timeout"
        except OSError as e:
            code, error = None, str(e)[:200]
        results.append({"returncode": code, "valid": error is None,
                        "seconds": round(time.monotonic() - start, 3), "error": error})
    valid = [r for r in results if r["valid"]]
    rates = [1.0 if r["returncode"] == 0 else 0.0 for r in valid]
    seconds: list[float] = [
        float(r["seconds"]) for r in valid if isinstance(r["seconds"], (int, float))
    ]
    payload = {
        "command": argv,
        "runs": runs,
        "attempts": len(valid),
        "passes": int(sum(rates)),
        "pass_rate": round(statistics.mean(rates), 4) if rates else None,
        "pass_spread": round(max(rates) - min(rates), 4) if len(rates) >= 2 else None,
        "pass_sd": round(statistics.stdev(rates), 4) if len(rates) >= 2 else None,
        "seconds": seconds,
        "seconds_median": round(statistics.median(seconds), 3) if seconds else None,
        "seconds_sd": round(statistics.stdev(seconds), 3) if len(seconds) >= 2 else None,
        "at": now(),
    }
    lines = [
        f"calibrate: {len(valid)}/{runs} valid runs of `{' '.join(str(a) for a in argv)}`",
        *[
            f"  run {i}: {'PASS' if r['returncode'] == 0 else ('FAIL' if r['valid'] else 'INVALID')} {r['seconds']}s"
            + (f" ({r['error']})" if r.get("error") else "")
            for i, r in enumerate(results, 1)
        ],
        f"  pass rate {payload['pass_rate']} spread {payload['pass_spread']} sd {payload['pass_sd']}",
        f"  seconds median {payload['seconds_median']} sd {payload['seconds_sd']}",
        f"  suggested forge.noise_pass_rate: {payload['pass_spread'] or 0.0} (largest observed spread)",
    ]
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print("\n".join(lines))
    if out:
        path = Path(out)
        atomic_write(path, "```text\n" + "\n".join(lines) + "\n```\n")
        print(f"metrics: wrote {path}", file=sys.stderr)


# ---- output -----------------------------------------------------------------


def table(rows: list) -> str:
    header = ("job", "issue", "stage", "rounds", "gate 1st", "gates", "changes", "esc", "cost", "wall")
    body = [header]
    for r in rows:
        body.append(
            (
                str(r["job"]),
                f"#{r['issue']}" if r["issue"] is not None else "-",
                str(r["stage"]),
                f"{r['round']}/{r['round_limit']}",
                r["gate_first"] or "-",
                f"{r['gates_passed']}/{r['gates_total']}" if r["gates_total"] else "-",
                f"{r['review_changes']}/{r['reviews']}" if r["reviews"] else "-",
                str(r["escalations"]),
                f"${r['cost_usd']:.2f}",
                _hm(r["wall_seconds"]),
            )
        )
    widths = [max(len(row[i]) for row in body) for i in range(len(header))]
    return "\n".join("  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip() for row in body)


def _pct(value) -> str:
    return "-" if value is None else f"{value:.0%}"


def summary_lines(s: dict) -> list:
    return [
        f"jobs {s['jobs']} (merged {s['merged']}, rejected {s['rejected']}, "
        f"escalated {s['escalated']}, active {s['active']})",
        f"first-pass gate success  {_pct(s['first_pass_gate'])} of {s['first_pass_gate_n']} gated jobs",
        f"rework rate              {_pct(s['rework'])}",
        f"escalation rate          {_pct(s['escalation_rate'])}",
        f"autonomous completion    {_pct(s['autonomous_completion'])} of merged",
        f"mean rounds              {s['mean_rounds'] if s['mean_rounds'] is not None else '-'}",
        f"median wall clock        {_hm(s['median_wall_seconds'])}",
        f"total cost               ${s['total_cost_usd']:.2f}",
    ]


def noise_lines(entries: list) -> list:
    if not entries:
        return ["noise: no case has been run twice yet; run the same job 3+ times (same model) and rerun with --noise"]
    lines = ["noise (spread across repeated runs of one case; calibrate thresholds from this):"]
    for e in entries:
        lines.append(
            f"  {e['group_by']} {e['group']}: {e['runs']} runs, gate rates {e['gate_rates']} "
            f"spread {e['gate_spread']} sd {e['gate_sd']}, cost sd {e['cost_sd']}"
        )
    return lines


def markdown(rows: list, summary: dict, noise) -> str:
    lines = [
        "# Latveria metrics report",
        "",
        f"Generated {now()} from `{STATE}`.",
        "",
        "## Summary",
        "",
        "```text",
        *summary_lines(summary),
        "```",
        "",
        "## Jobs",
        "",
        "```text",
        table(rows),
        "```",
        "",
        "## Stage time per job",
        "",
        "| Job | Stage seconds |",
        "| :--- | :--- |",
    ]
    for r in rows:
        stages = ", ".join(f"{k} {_hm(v)}" for k, v in sorted(r["stage_seconds"].items(), key=lambda kv: -kv[1]))
        lines.append(f"| {r['job']} | {stages or '-'} |")
    if noise is not None:
        lines += ["", "## Noise", "", "```text", *noise_lines(noise), "```"]
    return "\n".join(lines) + "\n"


def main(argv) -> None:
    args, as_json, want_noise, out, group_by = [], False, False, None, "issue"
    want_calibrate, cal_runs, cal_checks = False, 3, None
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == "--json":
            as_json = True
        elif arg == "--noise":
            want_noise = True
        elif arg == "--calibrate":
            want_calibrate = True
        elif arg == "--checks" and i + 1 < len(argv):
            cal_checks = argv[i + 1]
            i += 1
        elif arg == "--runs" and i + 1 < len(argv):
            try:
                cal_runs = int(argv[i + 1])
            except ValueError:
                die("metrics", "--runs needs a number")
            i += 1
        elif arg == "--group-by" and i + 1 < len(argv):
            group_by = argv[i + 1]
            i += 1
        elif arg == "--out" and i + 1 < len(argv):
            out = argv[i + 1]
            i += 1
        elif arg.startswith("-"):
            die("metrics", __doc__.strip())
        else:
            args.append(arg)
        i += 1
    if group_by not in ("issue", "title"):
        die("metrics", "--group-by must be issue or title")
    if want_calibrate:
        if cal_runs < 2:
            die("metrics", "--runs needs at least 2 for a calibration")
        calibrate(cal_runs, as_json, out, cal_checks)
        return

    rows, skipped = [], 0
    for job_dir in _job_dirs(args):
        row = job_metrics(job_dir)
        if not row["job"]:
            skipped += 1
            print(f"metrics: skipping {job_dir.name}: job.json is not readable", file=sys.stderr)
            continue
        rows.append(row)
    summary = aggregate(rows)
    noise = noise_report(rows, group_by) if want_noise else None

    if as_json:
        payload = {"state_root": str(STATE), "generated": now(), "skipped": skipped, "jobs": rows, "summary": summary}
        if noise is not None:
            payload["noise"] = noise
            payload["group_by"] = group_by
        print(json.dumps(payload, indent=2))
    else:
        if rows:
            print(table(rows))
            print()
        else:
            print("metrics: no jobs yet")
        print("\n".join(summary_lines(summary)))
        if skipped:
            print(f"{skipped} unreadable job(s) skipped")
        if noise is not None:
            print()
            print("\n".join(noise_lines(noise)))
    if out:
        path = Path(out)
        atomic_write(path, markdown(rows, summary, noise))
        print(f"metrics: wrote {path}", file=sys.stderr)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, OSError) as e:
        die("metrics", str(e))
