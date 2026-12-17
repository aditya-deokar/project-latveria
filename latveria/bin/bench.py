#!/usr/bin/env python3
"""The Latveria benchmark: real tasks with hidden tests (S4 support).

A task is a folder under bench/tasks/: task.md (the issue), seed/ (the starting
repository), hidden/test_hidden.py (never given to the agents) and meta.json.

Usage:
  bench.py list                                  the tasks and their difficulty
  bench.py prepare <task> [--root <dir>]          set up a sandbox repo + Latveria job
  bench.py score <task> <dir> [--label TEXT] [--cost USD] [--record <jsonl>]
                                                 run the hidden tests against a directory
  bench.py report [<results.jsonl>] [--html <path>]
                                                 aggregate results, optionally as a page

`prepare` copies the engine, the seed and a config into <root>/<task> (default
<data_root>/bench), initializes git and creates a dry-run job from an issue
fixture. `score` copies the candidate directory, drops the hidden tests in the
copy and runs them, so the candidate never sees them. `report` reads the
recorded JSONL lines and prints (or renders) the pass rates.
"""

import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import REPO, Refused, atomic_write, data_root, die, git, load_config, now, require  # noqa: E402

CONFIG = load_config()
TASKS = REPO / "bench" / "tasks"
RESULTS = REPO / "bench" / "results.jsonl"


# ---- tasks ------------------------------------------------------------------


def task_dir(task_id: str) -> Path:
    require(bool(re.fullmatch(r"[0-9]+-[a-z0-9-]+", task_id)), f"invalid task id {task_id!r}")
    path = TASKS / task_id
    require(path.is_dir(), f"no task {task_id}; bench.py list shows the tasks")
    return path


def load_task(task_id: str) -> dict:
    path = task_dir(task_id)
    meta = json.loads((path / "meta.json").read_text(encoding="utf-8"))
    meta["id"] = task_id
    meta["task_md"] = (path / "task.md").read_text(encoding="utf-8")
    return meta


def cmd_list() -> None:
    if not TASKS.is_dir():
        print("no tasks yet: add bench/tasks/<id>/")
        return
    rows = [("task", "difficulty", "minutes", "summary")]
    for path in sorted(p for p in TASKS.iterdir() if (p / "meta.json").exists()):
        meta = load_task(path.name)
        rows.append((path.name, str(meta.get("difficulty", "?")), str(meta.get("minutes", "?")),
                     str(meta.get("summary", ""))))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    for row in rows:
        print("  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip())


# ---- prepare ----------------------------------------------------------------


def cmd_prepare(task_id: str, root: Path) -> None:
    task = load_task(task_id)
    source = task_dir(task_id)
    dest = root / task_id
    require(not dest.exists(), f"{dest} exists; remove it or pick another --root")
    dest.mkdir(parents=True)

    seed = source / "seed"
    if seed.is_dir():
        for item in seed.iterdir():
            target = dest / item.name
            if item.is_dir():
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)

    shutil.copytree(REPO / "latveria", dest / "latveria",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    config = dict(CONFIG)
    config["checks_argv"] = [sys.executable, "-m", "unittest", "discover", "-s", "tests"]
    config["swarm"] = {**config.get("swarm", {}), "enabled": False}
    (dest / "latveria" / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    (dest / ".gitignore").write_text(".latveria/\n.worktrees/\n__pycache__/\n", encoding="utf-8")

    issue = {
        "number": 1, "title": task.get("title", task_id), "body": task["task_md"],
        "author": {"login": "benchmark-operator"}, "labels": [{"name": config["labels"]["queue"]}],
        "state": "OPEN", "url": "", "comments": [],
    }
    issue_path = dest / "issue.json"
    issue_path.write_text(json.dumps(issue, indent=2) + "\n", encoding="utf-8")
    git("init", "-b", "main", cwd=dest)
    git("config", "user.name", "Latveria Benchmark", cwd=dest)
    git("config", "user.email", "bench@example.invalid", cwd=dest)
    git("add", "-A", cwd=dest)
    git("commit", "-m", f"seed: {task_id}", cwd=dest)

    env = {**os.environ, "LATVERIA_REPO": str(dest), "LATVERIA_DRY_RUN": "1",
           "LATVERIA_DRY_ISSUE_FILE": str(issue_path)}
    for key in ("LATVERIA_STATE_ROOT", "LATVERIA_DATA_ROOT", "PLUGIN_DATA"):
        env.pop(key, None)  # the prepared repo owns its state, not the caller's
    res = subprocess.run([sys.executable, str(dest / "latveria" / "bin" / "job.py"), "create", "1"],
                         cwd=dest, env=env, capture_output=True, text=True)
    require(res.returncode == 0, f"could not create the benchmark job: {(res.stderr or res.stdout).strip()}")
    print(f"{task_id}: {dest}")
    print(f"job: {res.stdout.strip()}")
    print(f"run the pipeline there, then: python latveria/bin/bench.py score {task_id} {dest}")


# ---- score ------------------------------------------------------------------


def _hidden_output(work: Path, hidden: Path) -> subprocess.CompletedProcess:
    shutil.copy2(hidden / "test_hidden.py", work / "test_hidden.py")
    return subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_hidden.py"],
        cwd=work, capture_output=True, text=True,
    )


def cmd_score(task_id: str, target: Path, label: str, cost: float, record) -> int:
    load_task(task_id)  # validates the id and the task metadata
    hidden = task_dir(task_id) / "hidden"
    require(hidden.is_dir(), f"{task_id} has no hidden tests")
    require(target.is_dir(), f"not a directory: {target}")
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="latveria-bench-") as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(target, work, ignore=shutil.ignore_patterns(
            ".git", ".latveria", ".worktrees", "__pycache__", "*.pyc"))
        res = _hidden_output(work, hidden)
    seconds = round(time.monotonic() - start, 2)
    output = (res.stdout or "") + (res.stderr or "")
    ran = re.search(r"Ran (\d+) tests?", output)
    failed = re.search(r"FAILED \(([^)]*)\)", output)
    row = {
        "ts": now(), "task": task_id, "label": label, "ok": res.returncode == 0,
        "tests": int(ran.group(1)) if ran else 0,
        "failure": failed.group(1) if failed else ("no tests ran" if res.returncode and not ran else None),
        "seconds": seconds, "cost_usd": round(cost, 6),
    }
    if record:
        record.parent.mkdir(parents=True, exist_ok=True)
        with open(record, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(row) + "\n")
    verdict = "PASS" if row["ok"] else "FAIL"
    print(f"{task_id}: {verdict} ({row['tests']} hidden tests, {seconds}s"
          + (f", {row['failure']}" if row["failure"] else "") + ")")
    if not row["ok"]:
        print("\n".join(output.rstrip().splitlines()[-15:]))
    return 0 if row["ok"] else 1


# ---- report -----------------------------------------------------------------


def _wilson(p, n, z=1.96):
    if not n:
        return None
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]


def _read_results(path: Path) -> list:
    require(path.exists(), f"no results file {path}")
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _summary(rows: list) -> dict:
    groups: dict = {}
    for row in rows:
        groups.setdefault(row.get("task", "?"), []).append(row)
    per = {}
    for task, runs in sorted(groups.items()):
        ok = sum(1 for r in runs if r.get("ok"))
        per[task] = {
            "runs": len(runs), "passed": ok, "rate": ok / len(runs),
            "cost_usd": round(sum(float(r.get("cost_usd") or 0) for r in runs), 4),
            "seconds": round(sum(float(r.get("seconds") or 0) for r in runs), 2),
        }
    total = len(rows)
    passed = sum(1 for r in rows if r.get("ok"))
    return {"runs": total, "passed": passed, "rate": passed / total if total else 0.0,
            "ci": _wilson(passed / total, total) if total else None,
            "cost_usd": round(sum(float(r.get("cost_usd") or 0) for r in rows), 4),
            "per_task": per}


def _html(summary: dict, rows: list) -> str:
    def bar(rate):
        width = round(rate * 100)
        return (f'<div class="bar"><span style="width:{width}%"></span></div>'
                f'<span class="pct">{rate:.0%}</span>')
    cards = "".join(
        f'<article class="card"><h2>{html.escape(task)}</h2>'
        f'<p class="meta">{s["passed"]}/{s["runs"]} runs · ${s["cost_usd"]:.2f} · {s["seconds"]:.0f}s</p>'
        f'{bar(s["rate"])}</article>'
        for task, s in summary["per_task"].items()
    )
    runs = "".join(
        f'<tr class="{ "ok" if r.get("ok") else "bad" }"><td>{html.escape(str(r.get("task", "")))}</td>'
        f'<td>{html.escape(str(r.get("label", "")))}</td>'
        f'<td>{"PASS" if r.get("ok") else "FAIL"}</td>'
        f'<td>{html.escape(str(r.get("tests", 0)))}</td><td>{html.escape(str(r.get("seconds", 0)))}s</td>'
        f'<td>${float(r.get("cost_usd") or 0):.2f}</td>'
        f'<td>{html.escape(str(r.get("failure") or ""))}</td></tr>'
        for r in rows
    )
    ci = summary["ci"]
    ci_text = f"{ci[0]:.0%}–{ci[1]:.0%}" if ci else "–"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Latveria benchmark</title>
<style>
  :root {{ --bg:#10140f; --card:#1c241b; --line:#2b3729; --text:#ece8da; --muted:#9aa590;
           --pass:#58c98b; --fail:#d96a5f; --gold:#d9a62e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:32px; background:var(--bg); color:var(--text);
          font:14px/1.5 -apple-system, "Segoe UI", sans-serif; }}
  h1 {{ margin:0 0 4px; font-size:24px; }}
  .lead {{ color:var(--muted); margin:0 0 24px; }}
  .lead b {{ color:var(--text); }}
  .cards {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(240px, 1fr)); gap:16px; margin-bottom:32px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px; }}
  .card h2 {{ margin:0 0 4px; font-size:15px; }}
  .meta {{ margin:0 0 10px; color:var(--muted); font-size:12px; }}
  .bar {{ display:inline-block; width:70%; height:8px; background:#0c0f0b; border-radius:4px; overflow:hidden; vertical-align:middle; }}
  .bar span {{ display:block; height:100%; background:var(--pass); }}
  .pct {{ margin-left:8px; font-weight:600; }}
  table {{ width:100%; border-collapse:collapse; background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); font-size:13px; }}
  th {{ color:var(--muted); font-weight:600; }}
  td.ok {{ color:var(--pass); }} td.bad {{ color:var(--fail); }}
  tr:last-child td {{ border-bottom:none; }}
</style></head>
<body>
  <h1>Latveria benchmark</h1>
  <p class="lead"><b>{summary['passed']}/{summary['runs']}</b> runs passed
     (<b>{summary['rate']:.0%}</b>, 95% CI {ci_text}) · ${summary['cost_usd']:.2f} · generated {html.escape(now())}</p>
  <section class="cards">{cards}</section>
  <table><thead><tr><th>Task</th><th>Label</th><th>Result</th><th>Tests</th><th>Seconds</th><th>Cost</th><th>Failure</th></tr></thead>
  <tbody>{runs}</tbody></table>
</body></html>
"""


def cmd_report(results: Path, out) -> None:
    rows = _read_results(results)
    summary = _summary(rows)
    ci = summary["ci"]
    print(f"runs {summary['runs']}  passed {summary['passed']}  rate {summary['rate']:.0%}"
          + (f"  95% CI {ci[0]:.0%}-{ci[1]:.0%}" if ci else "") + f"  cost ${summary['cost_usd']:.2f}")
    rows_table = [("task", "runs", "passed", "rate", "cost", "seconds")]
    for task, s in summary["per_task"].items():
        rows_table.append((task, str(s["runs"]), str(s["passed"]), f"{s['rate']:.0%}",
                           f"${s['cost_usd']:.2f}", f"{s['seconds']:.0f}"))
    widths = [max(len(row[i]) for row in rows_table) for i in range(len(rows_table[0]))]
    for row in rows_table:
        print("  ".join(c.ljust(w) for c, w in zip(row, widths)).rstrip())
    if out:
        atomic_write(Path(out), _html(summary, rows))
        print(f"bench: wrote {out}")


# ---- main -------------------------------------------------------------------


def main(argv) -> None:
    if not argv or argv[0] in {"-h", "--help"}:
        print(__doc__.strip())
        return
    action, rest = argv[0], list(argv[1:])
    if action == "list" and not rest:
        cmd_list()
    elif action == "prepare":
        root = None
        if "--root" in rest:
            i = rest.index("--root")
            require(i + 1 < len(rest), "--root needs a value")
            root = Path(rest[i + 1])
            del rest[i:i + 2]
        require(len(rest) == 1, "prepare takes one task")
        cmd_prepare(rest[0], root or (data_root(CONFIG) / "bench"))
    elif action == "score":
        label, cost, record = "", 0.0, None
        for flag in ("--label", "--cost", "--record"):
            if flag not in rest:
                continue
            i = rest.index(flag)
            require(i + 1 < len(rest), f"{flag} needs a value")
            value = rest[i + 1]
            del rest[i:i + 2]
            if flag == "--label":
                label = value
            elif flag == "--cost":
                cost = float(value)
            else:
                record = Path(value)
        require(len(rest) == 2, "score takes a task and a directory")
        require(math.isfinite(cost) and cost >= 0, "--cost must be a non-negative number")
        sys.exit(cmd_score(rest[0], Path(rest[1]), label, cost, record))
    elif action == "report":
        out = None
        if "--html" in rest:
            i = rest.index("--html")
            require(i + 1 < len(rest), "--html needs a path")
            out = rest[i + 1]
            del rest[i:i + 2]
        require(len(rest) <= 1, "report takes at most one results file")
        cmd_report(Path(rest[0]) if rest else RESULTS, out)
    else:
        die("bench", __doc__.strip())


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, OSError) as e:
        die("bench", str(e))
