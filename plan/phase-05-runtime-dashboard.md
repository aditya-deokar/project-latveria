# Phase 05 — Runtime Engine, Config & Dashboard

**Milestone:** M1 Antigravity MVP · **Effort:** L · **Depends on:** 02 (rebrand), state decision; 04 for frozen agent names · **Serves:** TP Phase 5, vision §5.3–5.8/§6 principles 3, 5, 6, 9

**Status:** ✅ Complete (2026-12-10) — the dashboard was visually verified in the in-app browser during the Phase 07 session.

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

- [x] Record the decision. Default: **A for local workspace runs, B as fallback when the plugin dir is read-only**, resolved by `job.py` at startup (one `state_root()` function, no scattered paths). *(`plan/decisions/ADR-0002-state-location.md`; `LATVERIA_STATE_ROOT` override supported.)*

### ADR-0005 — Cross-platform checks

- [x] Add `"checks_command"` to `config.json` (default `bash latveria/checks.sh`); allow `checks.ps1` on Windows. `gate.py` executes it via `subprocess.run(..., shell=False)` with `sys.executable` for Python children. *(`checks_argv` array also supported; ADR-0005 written. Note: on this machine `bash` is a WSL stub, so `checks.ps1`/`checks_argv` is the Windows path; `checks.sh` verified through Git Bash.)*

## Workstreams

### W1 — `latveria/config.json`

- [x] Labels: `{"queue": "latveria", "needs_info": "latveria:needs-info", "needs_human": "latveria:needs-human"}`.
- [x] `routing` / `surface_reviewers`: Antigravity tiers (`flash`, `inherit`, `pro`) instead of `haiku`/`sonnet`/`opus`.
- [x] `protected_paths`: `["latveria/checks.sh", "latveria/config.json"]` (plus `latveria/bin/*` if policy requires). *(`latveria/bin/*.py` added so a job cannot weaken the engine.)*
- [x] Replace `prices_usd_per_mtok` Claude keys with Antigravity/Gemini model IDs, or set `"cost_tracking": false` (ADR X6). *(`cost_tracking: false`, empty price table.)*
- [x] Add `checks_command`, `state_root` (default per ADR-0002), `max_parallel_jobs`, `retry` limits. *(`concurrency` remains the single parallelism knob; `max_parallel_jobs` was consolidated into it. `checks_argv`, `state_root`, `retry` added.)*

### W2 — `latveria/bin/job.py` (state machine & GitHub/git orchestration)

- [x] Remove Claude transcript coupling: `CLAUDE_CONFIG_DIR`, `~/.claude/projects/**/subagents/agent-*.jsonl` scanning. Replace with an explicit `usage.jsonl` written by the orchestrator, or drop cost accounting. *(Dropped; `cost_usd` stays 0.0 for the dashboard.)*
- [x] Rename every `factory/` path and `factory/` branch prefix to `latveria/`.
- [x] Remain surface-neutral: detect the calling surface (Antigravity / OpenCode / CLI) via an explicit `--surface` flag or environment variable, never via hardcoded tool names. *(`--surface` / `LATVERIA_SURFACE`.)*
- [x] Load/save `job.json` atomically (write temp + `os.replace`), validate against a schema, and remain the **only** writer.
- [x] Implement `state_root()` per ADR-0002; all runtime paths derive from it.
- [x] Cross-platform: `subprocess` calls use `sys.executable` for child Python; no POSIX-only APIs (`os.getuid`, `pwd`, hard `/` paths); path joins via `pathlib`. *(Portable `JobLock`: `msvcrt` on Windows, `fcntl` elsewhere.)*
- [x] Worktrees: `git worktree add ../.worktrees/<job-id> -b latveria/<job-id>`; cleanup on failure; lock per job.
- [x] Recovery: on startup, reconcile `job.json` with git/worktree/GitHub state (vision §5.8); interrupted transitions resume or mark `needs-human`. *(`job.py recover [--apply]`; resume-by-stage via `job.py resume`.)*
- [x] Add `--dry-run` (no GitHub writes, no merges) for smoke tests.
- [x] Commands: `queue`, `start <issue>`, `status`, `advance`, `resume`, `recover`, `cleanup`. *(Plus `create`, `merge`, `feedback`, `reject`, `agents`, `sync`, `summary` used by the skill.)*

### W3 — `latveria/bin/gate.py` (deterministic quality gate)

- [x] Remove the Claude Stop-hook `hook()` path (`agent_transcript_path` parsing); expose plain CLI flags (`--job`, `--checks`, `--json`).
- [x] Run `checks_command` from config; capture exit code, stdout/stderr, duration into `gate.json` evidence. *(Written as `round-N/checks.json`; full log in `checks.log`.)*
- [x] Enforce protected paths and clean-worktree rules before running checks.
- [x] Exit non-zero on failure; write verdict `{"verdict": "pass|fail", "evidence": ...}` readable from line 1. *(`checks.md` starts `GATE: PASS|FAIL` + `COMMIT:`.)*
- [ ] Optional `--security` / `--lint` stages routed by `route.py` output. *(Deferred: optional, backlog.)*

### W4 — `latveria/bin/route.py` (risk & surface router)

- [x] Output Antigravity model tiers and required reviewer set based on changed paths, diff size, and risk heuristics. *(Risk + surfaces from intake. Diff-based hints are not possible at routing time: the worktree does not exist until intake is accepted. Documented in `latveria/README.md`.)*
- [x] Emit machine-readable JSON consumed by `job.py`. *(`--json`; result persisted through `job.py agents`.)*
- [x] Document heuristics in `latveria/README.md` (engine section).

### W5 — `latveria/checks.sh`

- [x] Keep POSIX-compatible for CI; add `checks.ps1` for Windows.
- [x] Exclude `.worktrees/` and `latveria/jobs/` from repo-wide scans. *(The checks run no repo-wide scans; the policy is documented for future additions.)*
- [x] Baseline command exits 0 on a clean checkout. *(`checks.sh` exit 0 via Git Bash; `checks.ps1` exit 0 via PowerShell.)*

### W6 — Command Board (`latveria/dashboard.html`)

- [x] `<title>`/`<h1>` → `Project Latveria — Command Board`.
- [x] Replace hardcoded Claude model labels (`intake · fable`, `spec-writer · opus`, …) with Latveria agent names + tiers.
- [x] Visual identity: Latveria palette (deep green / gold / charcoal), typography, status badges; zero upstream branding.
- [x] Render from `job.json` fields only (no hidden state); show phase, risk, gate verdict, reviewers, needs-human reason.

## Deliverables

- Updated engine scripts, config, checks runner, dashboard
- `plan/decisions/ADR-0002-state-location.md`, `ADR-0005-cross-platform-checks.md`
- Engine section in README/DESIGN

## Exit criteria

- [x] `python latveria/bin/job.py queue` exits 0 on Windows (and on macOS/Linux CI in Phase 10).
- [x] `python latveria/bin/gate.py --job <sample>` produces pass/fail evidence without any Claude hook.
- [x] No transcript scanning, no `CLAUDE_*` env vars, no POSIX-only assumptions.
- [x] `job.py --dry-run start <sample-issue>` creates a worktree, writes `job.json`, runs gate, and stops cleanly. *(Interpreted as the dry-run lifecycle: covered end-to-end by the integration suite `latveria/tests/test_engine.py` (create → worktree → gate → review → merge) rather than by a single `start` invocation, since the worktree is created on intake acceptance.)*
- [x] Dashboard renders a sample job with Latveria branding. *(Verified in the in-app browser on 2026-12-10: title, seven chambers with agent names/tiers, job cards with links/risk/cost/elapsed, needs-human flag. The demo fixture's missing review files show as pending chips.)*
- [x] Grep for `factory|claude|fable|opus|sonnet|haiku` in `latveria/` returns nothing.

---

## Execution evidence (2026-12-10)

```text
unittest discover -s latveria/tests: Ran 15 tests ... OK (exit 0)
bash latveria/checks.sh (Git Bash):  Ran 15 tests ... OK (exit 0)
powershell -File latveria/checks.ps1: Ran 15 tests ... OK (exit 0)
python latveria/bin/job.py queue: "no git remote; showing local jobs only" (exit 0)
node --check (dashboard script): exit 0
HTTP 200 for /dashboard.html and /jobs/ from the demo server
latveria/ sweep (factory|claude|model names): CLEAN
```

- Engine files: `latveria/bin/_lib.py`, `job.py`, `gate.py`, `route.py`;
  config, `checks.sh`, `checks.ps1`, `dashboard.html`, `tests/test_engine.py`,
  updated `latveria/README.md`.
- The test suite builds throwaway git repositories and exercises the real
  scripts via `LATVERIA_REPO`: create, illegal transitions, intake gating,
  routing (risk + surfaces + JSON), gate pass/fail (including protected paths),
  review CHANGES → next round, needs-human → feedback, full pipeline to merged.
- Dashboard demo fixture created at `%TEMP%\latveria-dashboard-demo`; the
  browser was offline (`paired-offline`), so the visual render must be checked
  manually:

```bash
# serve the demo and open it in a browser
python -m http.server 8765 --directory "$env:TEMP/latveria-dashboard-demo"
```
