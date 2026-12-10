# Phase 05 — Runtime Engine, Config & Dashboard

**Milestone:** M1 Plugin MVP · **Effort:** L · **Depends on:** 02 (rebrand), state decision; 04 for frozen agent names · **Serves:** TP Phase 5, vision §5.3–5.8/§6 principles 3, 5, 6, 9

---

## Goal

Rewrite `job.py`, `gate.py`, `route.py`, `config.json`, the checks runner, and
the Command Board so the engine is Claude-independent, cross-platform
(Windows/macOS/Linux), and aligned with the vision's lifecycle.

## Prerequisites

- Phase 02 complete; Phase 04 agent names/model tiers frozen.
- Upstream `factory/bin/{job,gate,route}` read for *behavior only* (clean-room notes from Phase 01).

## Key decisions

### ADR-0002 — Where does job state live?

Installed Marketplace plugins are unpacked read-only into
`~/.gemini/config/plugins/<name>`; `latveria/jobs/` cannot be written there.
Options:

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. Target repo `.latveria/jobs/` (recommended) | State belongs to the repo being worked; survives plugin updates; easy to inspect | Must be gitignored per repo |
| B. `${PLUGIN_DATA}/jobs/` | Always writable; per-user persistence | Not tied to the repo; harder to share evidence |
| C. Plugin dir `latveria/jobs/` | Matches TP literally | Breaks when installed read-only |

- [ ] Record the decision. Default: **A for local workspace runs, B as fallback when the plugin dir is read-only**, resolved by `job.py` at startup (one `state_root()` function, no scattered paths).

### ADR-0005 — Cross-platform checks

- [ ] Add `"checks_command"` to `config.json` (default `bash latveria/checks.sh`); allow `checks.ps1` on Windows. `gate.py` executes it via `subprocess.run(..., shell=False)` with `sys.executable` for Python children.

## Workstreams

### W1 — `latveria/config.json`

- [ ] Labels: `{"queue": "latveria", "needs_info": "latveria:needs-info", "needs_human": "latveria:needs-human"}`.
- [ ] `routing` / `surface_reviewers`: Antigravity tiers (`flash`, `inherit`, `pro`) instead of `haiku`/`sonnet`/`opus`.
- [ ] `protected_paths`: `["latveria/checks.sh", "latveria/config.json"]` (plus `latveria/bin/*` if policy requires).
- [ ] Replace `prices_usd_per_mtok` Claude keys with Antigravity/Gemini model IDs, or set `"cost_tracking": false` (ADR X6).
- [ ] Add `checks_command`, `state_root` (default per ADR-0002), `max_parallel_jobs`, `retry` limits.

### W2 — `latveria/bin/job.py` (state machine & GitHub/git orchestration)

- [ ] Remove Claude transcript coupling: `CLAUDE_CONFIG_DIR`, `~/.claude/projects/**/subagents/agent-*.jsonl` scanning. Replace with an explicit `usage.jsonl` written by the orchestrator, or drop cost accounting.
- [ ] Rename every `factory/` path and `factory/` branch prefix to `latveria/`.
- [ ] Remain surface-neutral: detect the calling surface (Antigravity / OpenCode / CLI) via an explicit `--surface` flag or environment variable, never via hardcoded tool names.
- [ ] Load/save `job.json` atomically (write temp + `os.replace`), validate against a schema, and remain the **only** writer.
- [ ] Implement `state_root()` per ADR-0002; all runtime paths derive from it.
- [ ] Cross-platform: `subprocess` calls use `sys.executable` for child Python; no POSIX-only APIs (`os.getuid`, `pwd`, hard `/` paths); path joins via `pathlib`.
- [ ] Worktrees: `git worktree add ../.worktrees/<job-id> -b latveria/<job-id>`; cleanup on failure; lock per job.
- [ ] Recovery: on startup, reconcile `job.json` with git/worktree/GitHub state (vision §5.8); interrupted transitions resume or mark `needs-human`.
- [ ] Add `--dry-run` (no GitHub writes, no merges) for smoke tests.
- [ ] Commands: `queue`, `start <issue>`, `status`, `advance`, `resume`, `recover`, `cleanup`.

### W3 — `latveria/bin/gate.py` (deterministic quality gate)

- [ ] Remove the Claude Stop-hook `hook()` path (`agent_transcript_path` parsing); expose plain CLI flags (`--job`, `--checks`, `--json`).
- [ ] Run `checks_command` from config; capture exit code, stdout/stderr, duration into `gate.json` evidence.
- [ ] Enforce protected paths and clean-worktree rules before running checks.
- [ ] Exit non-zero on failure; write verdict `{"verdict": "pass|fail", "evidence": ...}` readable from line 1.
- [ ] Optional `--security` / `--lint` stages routed by `route.py` output.

### W4 — `latveria/bin/route.py` (risk & surface router)

- [ ] Output Antigravity model tiers and required reviewer set based on changed paths, diff size, and risk heuristics.
- [ ] Emit machine-readable JSON consumed by `job.py`.
- [ ] Document heuristics in `latveria/README.md` (engine section).

### W5 — `latveria/checks.sh`

- [ ] Keep POSIX-compatible for CI; add `checks.ps1` for Windows.
- [ ] Exclude `.worktrees/` and `latveria/jobs/` from repo-wide scans.
- [ ] Baseline command exits 0 on a clean checkout.

### W6 — Command Board (`latveria/dashboard.html`)

- [ ] `<title>`/`<h1>` → `Project Latveria — Command Board`.
- [ ] Replace hardcoded Claude model labels (`intake · fable`, `spec-writer · opus`, …) with Latveria agent names + tiers.
- [ ] Visual identity: Latveria palette (deep green / gold / charcoal), typography, status badges; zero upstream branding.
- [ ] Render from `job.json` fields only (no hidden state); show phase, risk, gate verdict, reviewers, needs-human reason.

## Deliverables

- Updated engine scripts, config, checks runner, dashboard
- `plan/decisions/ADR-0002-state-location.md`, `ADR-0005-cross-platform-checks.md`
- Engine section in README/DESIGN

## Exit criteria

- [ ] `python latveria/bin/job.py queue` exits 0 on Windows (and on macOS/Linux CI in Phase 10).
- [ ] `python latveria/bin/gate.py --job <sample>` produces pass/fail evidence without any Claude hook.
- [ ] No transcript scanning, no `CLAUDE_*` env vars, no POSIX-only assumptions.
- [ ] `job.py --dry-run start <sample-issue>` creates a worktree, writes `job.json`, runs gate, and stops cleanly.
- [ ] Dashboard renders a sample job with Latveria branding.
- [ ] Grep for `factory|claude|fable|opus|sonnet|haiku` in `latveria/` returns nothing.
