# Changelog

All notable changes to Project Latveria are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.4.0] - 2026-12-17

### Added

- `job.py init`: installs the engine into a project (runtime files, config, `.gitignore` excludes), detects the base branch, records the engine source and file hashes in `.latveria/engine.json`, and runs `doctor`. `job.py doctor` now warns about engine drift (`--strict` fails) and `init --sync` restores it.
- `job.py create --local <brief.md>`: a GitHub-free local job (no issue, no `gh`), completed by merging its branch locally; `merge --prune` removes the branch and worktree afterwards.
- `job.py next [--json]` (`resume` is now its alias): the exact agent, prompt header and engine command for a job's stage.
- `job.py dashboard`: serves the Command Board with the job state and shared data on localhost, with quiet polling.
- `worktree_setup_argv` / `worktree_setup_timeout_s`: prepare a fresh worktree (link or install dependencies) right after it is created; a failure is reported but never blocks the job.
- README quickstart for local mode and a "Common confusions" section (state root, dry-run fixture, worktree dependencies, dashboard URL, child sessions, local vs dry-run vs real).

### Changed

- A dry-run merge keeps the worktree and branch by default and prints what it would delete; `merge --prune` performs the deletion.
- The board's time labels carry the absolute timestamp in their title.
- Job state records the repository that owns it; `summary`, `status`, `queue`, `doctor` and the Command Board separate jobs from different repos in a shared state root.
- Engine code resolves from `LATVERIA_ENGINE`, then the project's `latveria/`, then the running engine, so the engine can run against a project before it is installed there.

## [0.3.0] - 2026-12-17

### Added

- `metrics.py --calibrate [--runs N]`: repeated runs of the repository checks on one unchanged tree, reporting pass-rate spread and seconds statistics, so `forge.noise_pass_rate` is measured instead of guessed. Measured on 2026-12-17: 3/3 pass, spread 0.0 (recorded in `metrics/BASELINE.md`).
- Threat model (`docs/THREAT-MODEL.md`), node-based tests for the OpenCode plugin and the Command Board, and a full PR-lifecycle engine test against a bare remote with the fake `gh`.
- `LATVERIA_FAST=1` skips the slow integration tests; a Python 3.10 CI leg; a backup/restore runbook; campaign cards in the Command Board; `doctor` checks for `gh auth`, the dashboard, `checks.ps1` and campaigns.

### Changed

- OpenCode package: the engine and skill references are bundled at pack time (`npm run check-pack`), agent loading merges workspace and bundled prompts, the state/data roots mirror the engine, and `@opencode/plugin` is pinned to `^2.5.1`.
- The gate and forge share one process-tree timeout helper; forge baselines are keyed on the interpreter and installed packages too.
- Ruff widened to `E4,E7,E9,F`; mypy (Python 3.10 target) and a coverage gate (88%) run in CI.

### Fixed

- Audit P0 (2026-12-17):
  - Recovery can always park a stuck job: a forced, journaled `needs-human` escalation replaces the normal transition preconditions when the event log shows an unfinished transition, and the missing-worktree path no longer exits with an uncaught refusal.
  - `job.json` is validated on load everywhere (optional fields, timestamps, reviewer map), and every CLI reports a bad record or a missing `gh` as a one-line error instead of a traceback.
  - The concurrency slot is decided under one engine lock for create, needs-info resume, feedback and recover.
  - Protected paths now include `checks.ps1`, the core and adapters, the hook config and the benchmark tasks; the Antigravity hook matches.
  - Campaigns enforce candidate and wall-clock caps besides the dollar budget (which needs cost tracking); the unused `variant_budget_usd` was removed and `max_variants` defaults to 3.
- Audit P1 (2026-12-17):
  - The gate withholds credential-shaped environment variables from the checks unless `checks_env_allow` names them.
  - The Command Board renders the status line as text, escapes every job field, restricts link schemes and sanitizes reviewer names in URLs.
  - The pilot collector tolerates corrupt job records, orders rounds numerically, derives escalation from the event log, honors the state root and escapes table cells.
  - The variant lifecycle keeps ids unique across rounds, starts in later rounds, rolls back a partial start, promotes within the winner's round, and cleanup removes forge worktrees.
  - The hook guards the `PLUGIN_DATA` fallback, normalizes Windows path case and expands `~`.
- Audit P2 (2026-12-17):
  - `job.py merge` waits for GitHub's merged state and resets the worktree when the post-sync gate fails (tested).
  - Campaign ids are allocated under the engine lock; the gate writes evidence atomically; sandbox containers are named, timed out and removed.
  - Job and campaign `schema` versions are validated; metrics reads tokens from usage events; the benchmark report escapes every field and validates cost.
  - Artifact readers tolerate invalid UTF-8, and the pilot collector does too.
  - The forge retries when the base side is also mostly invalid.

## [0.2.0] - 2026-12-11

### Added

- Swarm track (S0–S5): a shared Royal Archives board with engine auto-posts
  and a bounded, quoted context digest; variant Doombots with gated
  selection, promotion and pruning; a comparative forge (repeated
  base/candidate runs, Wilson intervals, noise floor, baseline cache); bounded
  swarm campaigns; and an opt-in hardened sandbox primitive.
- Metrics baseline collector (`latveria/bin/metrics.py`) with the vision §7
  metric definitions.
- Benchmark corpus and tool (`bench/`, `latveria/bin/bench.py`): three tasks
  with hidden exams, a scorer and an HTML report.
- `job.py cost` to price recorded usage; `gh` reads now retry from the
  `retry` config.
- OpenCode bridge: board, variants, swarm and cost commands; the gate tool
  accepts a variant.
- Swarm documentation (`swarm-docs/`), ADR-0008 (shared data location) and
  the system audit (`audit.md`).

### Fixed

- Audit remediation: bounded-wait locks on Windows; gate timeouts and a
  post-run worktree check; protected paths checked before checks run;
  intent/outcome write-ahead log; create and slot locking; job-id path
  validation; board id counter and compaction; corrupt event-log tolerance;
  sandbox credential-name refusal and non-root default on POSIX; campaign
  cost persistence; forge cache fingerprinting and interleaved runs; metrics
  first-pass measured on round 1 only.
- CI: ruff lint step with an explicit policy (`pyproject.toml`).

### Verified

- 140 engine tests pass (1 Docker-gated test skipped).
- Sandbox smoke run with Muse Ember 1.1 as a builder
  (`metrics/SANDBOX-SMOKE.md`).
- OpenCode package version aligned across `plugin.json`, `package.json` and
  the changelog.

## [0.1.1] - 2026-12-11

### Fixed

- OpenCode package now bundles the canonical prompts (`prompts/`) and loads
  them from the plugin root when the workspace has no `agents/` folder
  (previously target repos got the command/tools but no Doombots).
- Antigravity hook guard: only `job.json`/`events.jsonl` are denied under the
  state root (agent artifacts are allowed) and allows now return the required
  `{"decision":"allow"}`.
- Engine: `config.json` loads with or without a UTF-8 BOM; malformed
  `job.json` refuses cleanly instead of tracebacking.
- Doombots are dual-mode (`mainAgent: true`) so they list in `agy agents` and
  can be driven per-stage in print mode.

### Verified

- Antigravity end-to-end smoke test merged PR #6 in the sandbox repo.
- Phase 08 pilot: 5/5 jobs merged across Antigravity and OpenCode
  (`metrics/BASELINE.md`).

## [0.1.0] - 2026-12-11

### Added

- Clean-room Project Latveria repository with the vision, transformation plan
  and phase-wise implementation plan.
- Antigravity plugin bundle: `plugin.json`, crest logo, always-on rules,
  `/latveria` orchestrator skill and eight Doombot agents.
- Deterministic Python engine: job state machine (`job.py`), quality gate
  (`gate.py`), risk router (`route.py`), Command Board dashboard, and
  cross-platform checks (`checks.sh` / `checks.ps1`).
- Surface-agnostic core (`latveria/core/`) with adapter contracts, crash-safe
  recovery replay (`events.jsonl`) and a PreToolUse hook guard.
- OpenCode V2 server plugin (`.opencode/plugins/latveria/`): `/latveria`
  command, eight subagents and `latveria_*` engine tools.
- Test suite (48 tests): engine integration, core units, adapter contracts,
  hook guard, prompt parity and version sync.

### Known limitations

- Antigravity install/validation checks are pending a machine with the `agy`
  CLI.
- Pilot metrics have not been collected yet (`metrics/BASELINE.md`).

[Unreleased]: https://github.com/aditya-deokar/project-latveria/compare/v0.4.0...HEAD
[0.4.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.4.0
[0.3.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.3.0
[0.2.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.2.0
[0.1.1]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.1.1
[0.1.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.1.0
