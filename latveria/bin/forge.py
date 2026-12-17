#!/usr/bin/env python3
"""The Forge: is the candidate measurably better than the base? (S3)

Runs the repository's configured checks several times on both sides in
throwaway worktrees and applies the comparative rule from config.json
`forge`. Evidence goes to round-N/forge.md and round-N/forge.json; it never
changes job state. Delivery without swarm mode keeps the binary gate.

Usage:
  forge.py <job-id>                    compare the job branch with origin/<base>
  forge.py <job-id> --candidate <ref>   compare another ref (branch, tag, sha)
  forge.py <job-id> --base <ref>        override the base ref
  forge.py <job-id> --runs <n>          override forge.runs
  forge.py <job-id> --fresh-baseline    ignore the cached base measurement
  forge.py <job-id> --json             print machine-readable evidence

Exit codes: 0 MERGE, 1 REFUSE, 2 RETRY (the check itself broke).
"""

import fnmatch
import hashlib
import json
import math
import os
import shutil
import statistics
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import (  # noqa: E402
    REPO,
    JobLock,
    Refused,
    atomic_write,
    atomic_write_json,
    base_ref,
    data_root,
    die,
    git,
    load_config,
    now,
    read_job,
    run_captured,
    safe_name,
    state_root,
)
from latveria.core.board import BoardError, BoardStore  # noqa: E402
from latveria.core.policy import checks_argv, protected_changes  # noqa: E402

CONFIG = load_config()
STATE = state_root(CONFIG)
FORGE = CONFIG.get("forge") or {}
RUNS = int(FORGE.get("runs", 3))
MIN_PASS_DELTA = float(FORGE.get("min_pass_delta", 0.06))
MAX_PASS_DROP = float(FORGE.get("max_pass_drop", 0.04))
TOKEN_CUT = float(FORGE.get("token_cut", 0.30))
SECONDS_CUT = float(FORGE.get("seconds_cut", 0.20))
LINES_CUT = float(FORGE.get("lines_cut", 0.15))
SIZE_MAX_SEC_RATIO = float(FORGE.get("size_max_seconds_ratio", 1.10))
RUN_TIMEOUT = float(FORGE.get("run_timeout_s", 1800))
DEADLINE = float(FORGE.get("deadline_s", 3600))
BASELINE_MAX_AGE = float(FORGE.get("baseline_max_age_s", 10800))
BASELINE_KEEP = int(FORGE.get("baseline_keep", 2))
NOISE = FORGE.get("noise_pass_rate")
SIZE_GLOBS = FORGE.get("size_globs") or ["*.py"]

RULE = (
    f"MERGE if the candidate passes {MIN_PASS_DELTA:.0%} more runs than the base"
    + (f" (raised to the measured noise {float(NOISE):.0%})" if NOISE else "")
    + f"; or passes within {MAX_PASS_DROP:.0%} and is {SECONDS_CUT:.0%} faster"
    + f" or {LINES_CUT:.0%} smaller; REFUSE if it passes clearly less."
)


# ---- measuring --------------------------------------------------------------


def _gm(values):
    """Geometric mean: one runaway run cannot decide a comparison."""
    return math.exp(sum(math.log(max(x, 1e-6)) for x in values) / len(values)) if values else None


def _wilson(p, n, z=1.96):
    """95% Wilson interval for a pass rate; honest about small n."""
    if not n:
        return None
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _stats(runs):
    valid = [r for r in runs if r.get("valid")]
    n = len(valid)
    passes = sum(1 for r in valid if r.get("returncode") == 0)
    seconds = [r["seconds"] for r in valid if r.get("seconds") is not None]
    rate = passes / n if n else None
    return {
        "requested": len(runs),
        "attempts": n,
        "invalid": len(runs) - n,
        "passes": passes,
        "pass_rate": round(rate, 4) if rate is not None else None,
        "pass_rate_ci": _wilson(rate, n) if rate is not None else None,
        "seconds_gm": round(_gm(seconds), 3) if seconds else None,
        "seconds_median": round(statistics.median(seconds), 3) if seconds else None,
        "tokens_gm": None,  # the checks do not report tokens
    }


def _run_checks(tree, argv, timeout):
    try:
        code, _, seconds, timed_out = run_captured(argv, cwd=tree, timeout=timeout)
    except OSError as e:
        return {"valid": False, "returncode": None, "seconds": 0.0, "error": str(e)[:200]}
    if timed_out:
        return {"valid": False, "returncode": None, "seconds": seconds, "error": "timeout"}
    return {"valid": True, "returncode": code, "seconds": seconds, "error": None}


def _checks_in(tree, argv, runs, timeout, deadline=None):
    out = []
    for _ in range(runs):
        if deadline is not None and time.monotonic() >= deadline:
            out.append({"valid": False, "returncode": None, "seconds": 0.0, "error": "the forge deadline was reached"})
            continue
        out.append(_run_checks(tree, argv, timeout))
    return out


def _worktree(sha, tag):
    path = STATE / f"_forge-wt-{tag}-{uuid.uuid4().hex[:8]}"
    git("worktree", "add", "--detach", str(path), sha)
    return path


def _drop_worktree(path):
    git("worktree", "remove", "--force", str(path), check=False)
    shutil.rmtree(path, ignore_errors=True)


def _size_lines(tree, globs):
    total = 0
    for path in Path(tree).rglob("*"):
        if not path.is_file() or ".git" in path.parts:
            continue
        rel = path.relative_to(tree).as_posix()
        if any(fnmatch.fnmatch(rel, pattern) for pattern in globs):
            try:
                total += len(path.read_text(encoding="utf-8", errors="replace").splitlines())
            except OSError:
                continue
    return total


def _diff_lines(base_sha, cand_sha):
    res = git("diff", "--numstat", f"{base_sha}..{cand_sha}", cwd=REPO, check=False)
    total = 0
    for line in (res.stdout or "").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
            total += int(parts[0]) + int(parts[1])
    return total


# ---- the base measurement cache ---------------------------------------------


def _cache_path(sha):
    return STATE / "_forge" / f"base-{sha[:12]}.json"


def _package_fingerprint() -> str:
    """Hash of the installed distribution set: catches dependency drift inside the cache window."""
    try:
        from importlib import metadata

        names = sorted(
            f"{dist.metadata['Name']}=={dist.version}"
            for dist in metadata.distributions()
            if dist.metadata["Name"]
        )
    except Exception:  # best effort: metadata trouble must never break the forge
        return "unknown"
    return hashlib.sha256("\n".join(names).encode("utf-8")).hexdigest()[:16]


def _fingerprint(argv) -> dict:
    """What a cached baseline is only valid for: same command, interpreter, platform, packages."""
    return {
        "python": sys.version.split()[0],
        "executable": sys.executable,
        "platform": sys.platform,
        "packages": _package_fingerprint(),
        "argv": list(argv),
    }


def _load_baseline(sha, fingerprint):
    path = _cache_path(sha)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if data.get("sha") != sha or data.get("fingerprint") != fingerprint:
        return []
    if time.time() - data.get("at", 0) > BASELINE_MAX_AGE:
        return []
    runs = [r for m in (data.get("measurements") or [])[-BASELINE_KEEP:] for r in m]
    return runs if any(r.get("valid") for r in runs) else []


def _save_baseline(sha, fingerprint, runs):
    path = _cache_path(sha)
    measurements = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("sha") == sha and data.get("fingerprint") == fingerprint:
            measurements = data.get("measurements") or []
    except (OSError, ValueError):
        pass
    atomic_write_json(path, {"sha": sha, "fingerprint": fingerprint, "at": time.time(),
                              "measurements": (measurements + [runs])[-BASELINE_KEEP:]})


# ---- the rule ---------------------------------------------------------------


def decide(base, cand, lines_base, lines_cand):
    """(verdict, why) from the measured stats. Mirrors forge/world.py::decide."""
    if base["attempts"] == 0 or cand["attempts"] == 0:
        return "RETRY", "the check itself broke: no valid runs on one side; nothing was compared"
    if cand["attempts"] < max(1, cand["requested"] // 2):
        return "RETRY", f"the check itself broke ({cand['invalid']} of {cand['requested']} runs invalid); nothing was compared"
    if base["attempts"] < max(1, base["requested"] // 2):
        return "RETRY", f"the base check itself broke ({base['invalid']} of {base['requested']} runs invalid); nothing was compared"
    pm, pc = base["pass_rate"], cand["pass_rate"]
    margin = max(MIN_PASS_DELTA, float(NOISE or 0))
    if pc >= pm + margin:
        return "MERGE", f"passes more: {pc:.0%} against the base's {pm:.0%} (margin {margin:.0%})"
    if pc < pm - MAX_PASS_DROP:
        return "REFUSE", f"passes less: {pc:.0%} against the base's {pm:.0%}"
    sec = cand["seconds_gm"] / base["seconds_gm"] if cand.get("seconds_gm") and base.get("seconds_gm") else None
    tok = None  # the checks report no tokens
    if tok is not None and tok <= 1 - TOKEN_CUT and (sec is None or sec <= 1.10):
        return "MERGE", f"passes about the same ({pc:.0%} against {pm:.0%}) with {1 - tok:.0%} fewer tokens"
    if sec is not None and sec <= 1 - SECONDS_CUT:
        return "MERGE", f"passes about the same ({pc:.0%} against {pm:.0%}) and is {1 - sec:.0%} faster"
    if lines_base and lines_cand <= (1 - LINES_CUT) * lines_base and (sec is None or sec <= SIZE_MAX_SEC_RATIO):
        return "MERGE", f"passes about the same ({pc:.0%} against {pm:.0%}) in {lines_base - lines_cand} fewer lines"
    return "REFUSE", (
        f"not better than the base on anything that counts: pass rate {pc:.0%} against {pm:.0%}"
        + (f", seconds x{sec:.2f}" if sec is not None else "")
        + f", size {lines_cand} against {lines_base}"
    )


# ---- output -----------------------------------------------------------------


def _board_note(job_id, verdict, why, refs):
    """Best-effort engine entry: shared memory must never break the forge."""
    try:
        settings = CONFIG.get("board") or {}
        board = BoardStore(
            data_root(CONFIG) / "board",
            max_len=settings.get("max_len", 1200),
            min_gap_s=settings.get("min_post_gap_s", 10),
        )
        with JobLock(data_root(CONFIG) / "board" / ".lock"):
            board.append("gate", f"{job_id}: forge {verdict}: {why}", author="engine",
                         kind="engine", job=job_id, refs=refs)
    except (BoardError, OSError) as e:
        print(f"forge: board entry skipped ({e})", file=sys.stderr)


def _resolve(arg):
    if arg.isdigit():
        if STATE.exists():
            for path in sorted(STATE.iterdir()):
                manifest = path / "job.json"
                if manifest.exists():
                    data = read_job(manifest)
                    if data.get("issue") == int(arg):
                        return data
        die("forge", f"no job for issue #{arg}")
    arg = safe_name(arg, "job id")
    path = STATE / arg / "job.json"
    if not path.exists():
        die("forge", f"no job {arg}")
    return read_job(path)


def forge(job_id, base, candidate, runs, fresh, as_json) -> int:
    job = _resolve(job_id)
    if job.get("round", 0) < 1:
        die("forge", f"{job['id']} hasn't started a build round")
    base_name = base or base_ref(CONFIG)
    base_sha = git("rev-parse", base_name, cwd=REPO).stdout.strip()
    cand_name = candidate or job["branch"]
    cand_sha = git("rev-parse", cand_name, cwd=REPO).stdout.strip()
    if base_sha == cand_sha:
        die("forge", "the candidate is the base; there is nothing to compare")
    diff = git("diff", "--name-status", f"{base_sha}...{cand_sha}", cwd=REPO).stdout
    protected = protected_changes(diff, CONFIG["protected_paths"])
    argv = checks_argv(CONFIG, posix=(os.name != "nt"))

    round_path = STATE / job["id"] / f"round-{job['round']}"
    round_path.mkdir(parents=True, exist_ok=True)

    fingerprint = None
    if protected:
        verdict = "REFUSE"
        why = "protected paths changed: " + ", ".join(protected) + "; a branch cannot change what judges it"
        base_stats = cand_stats = None
        lines_base = lines_cand = 0
        source = "none"
    else:
        fingerprint = _fingerprint(argv)
        cached = [] if fresh else _load_baseline(base_sha, fingerprint)
        source = "cache" if cached else "fresh"
        base_tree = cand_tree = None
        deadline = time.monotonic() + DEADLINE
        try:
            base_tree = _worktree(base_sha, "base")
            cand_tree = _worktree(cand_sha, "cand")
            lines_base = _size_lines(base_tree, SIZE_GLOBS)
            lines_cand = _size_lines(cand_tree, SIZE_GLOBS)
            if cached:
                base_runs = list(cached)
                cand_runs = _checks_in(cand_tree, argv, runs, RUN_TIMEOUT, deadline)
            else:
                # Interleave the two sides: load drifts over minutes, and running
                # all of one side first would bias the comparison (the swarm's
                # "an overloaded server looks like a bad harness" lesson).
                base_runs, cand_runs = [], []
                for _ in range(runs):
                    if time.monotonic() >= deadline:
                        broken = {"valid": False, "returncode": None, "seconds": 0.0,
                                  "error": "the forge deadline was reached"}
                        base_runs.append(dict(broken))
                        cand_runs.append(dict(broken))
                        continue
                    base_runs.append(_run_checks(base_tree, argv, RUN_TIMEOUT))
                    cand_runs.append(_run_checks(cand_tree, argv, RUN_TIMEOUT))
                if any(r.get("valid") for r in base_runs):
                    _save_baseline(base_sha, fingerprint, base_runs)
        finally:
            for tree in (base_tree, cand_tree):
                if tree is not None:
                    _drop_worktree(tree)
        base_stats, cand_stats = _stats(base_runs), _stats(cand_runs)
        verdict, why = decide(base_stats, cand_stats, lines_base, lines_cand)

    evidence = {
        "job": job["id"],
        "round": job["round"],
        "verdict": verdict,
        "why": why,
        "rule": RULE,
        "checked_at": now(),
        "base": {"ref": base_name, "sha": base_sha, "source": source, "stats": base_stats, "size_lines": lines_base},
        "candidate": {"ref": cand_name, "sha": cand_sha, "stats": cand_stats, "size_lines": lines_cand,
                      "diff_lines": _diff_lines(base_sha, cand_sha)},
        "noise": {"pass_rate": NOISE, "source": "forge.noise_pass_rate (from metrics/BASELINE.md)"},
        "margin": max(MIN_PASS_DELTA, float(NOISE or 0)),
        "fingerprint": fingerprint,
        "runs": runs,
        "deadline_s": DEADLINE,
        "protected_paths": protected,
    }

    header = (
        f"FORGE: {verdict}\nWHY: {why}\nCOMMIT: {cand_sha}\nBASE: {base_sha}\n"
    )
    summary = [
        f"base {base_name} {base_sha[:7]} ({source}): "
        + (f"{base_stats['passes']}/{base_stats['attempts']} runs passed, seconds gm {base_stats['seconds_gm']}, "
           f"95% CI {base_stats['pass_rate_ci']}, size {lines_base} lines" if base_stats else "not compared"),
        f"candidate {cand_name} {cand_sha[:7]}: "
        + (f"{cand_stats['passes']}/{cand_stats['attempts']} runs passed, seconds gm {cand_stats['seconds_gm']}, "
           f"95% CI {cand_stats['pass_rate_ci']}, size {lines_cand} lines" if cand_stats else "not compared"),
        f"noise from S0: {NOISE if NOISE is not None else 'not measured yet'} (margin used: {evidence['margin']:.0%})",
        f"runs per side: {runs}; diff lines: {evidence['candidate']['diff_lines']}",
    ]
    body = (
        f"{header}\n## Summary\n" + "\n".join(f"- {line}" for line in summary)
        + f"\n\n## Rule\n{RULE}\n"
        + ("\n## Protected paths\n" + "\n".join(f"- {p}" for p in protected) if protected else "")
    )
    atomic_write(round_path / "forge.md", body)
    atomic_write_json(round_path / "forge.json", evidence)
    _board_note(job["id"], verdict, why, [f"round-{job['round']}/forge.md"])

    if as_json:
        print(json.dumps(evidence, indent=2))
    else:
        print(f"FORGE: {verdict} ({job['id']} round {job['round']})")
        print(why)
    return {"MERGE": 0, "REFUSE": 1, "RETRY": 2}[verdict]


def main(argv) -> None:
    args, base, candidate, runs, fresh, as_json = [], None, None, RUNS, False, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--base" and i + 1 < len(argv):
            base = argv[i + 1]
            i += 1
        elif a == "--candidate" and i + 1 < len(argv):
            candidate = argv[i + 1]
            i += 1
        elif a == "--runs" and i + 1 < len(argv):
            try:
                runs = int(argv[i + 1])
            except ValueError:
                die("forge", "--runs needs a number")
            i += 1
        elif a == "--fresh-baseline":
            fresh = True
        elif a == "--json":
            as_json = True
        elif a.startswith("-"):
            die("forge", __doc__.strip())
        else:
            args.append(a)
        i += 1
    if len(args) != 1 or runs < 1:
        die("forge", __doc__.strip())
    sys.exit(forge(args[0], base, candidate, runs, fresh, as_json))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except (Refused, OSError) as e:
        die("forge", str(e))
