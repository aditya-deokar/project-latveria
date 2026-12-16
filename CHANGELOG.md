# Changelog

All notable changes to Project Latveria are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `metrics.py --calibrate [--runs N]`: repeated runs of the repository checks on one unchanged tree, reporting pass-rate spread and seconds statistics, so `forge.noise_pass_rate` is measured instead of guessed. Measured on 2026-12-17: 3/3 pass, spread 0.0 (recorded in `metrics/BASELINE.md`).

### Fixed

- Audit P0 (2026-12-17):
  - Recovery can always park a stuck job: a forced, journaled `needs-human` escalation replaces the normal transition preconditions when the event log shows an unfinished transition, and the missing-worktree path no longer exits with an uncaught refusal.
  - `job.json` is validated on load everywhere (optional fields, timestamps, reviewer map), and every CLI reports a bad record or a missing `gh` as a one-line error instead of a traceback.
  - The concurrency slot is decided under one engine lock for create, needs-info resume, feedback and recover.
  - Protected paths now include `checks.ps1`, the core and adapters, the hook config and the benchmark tasks; the Antigravity hook matches.
  - Campaigns enforce candidate and wall-clock caps besides the dollar budget (which needs cost tracking); the unused `variant_budget_usd` was removed and `max_variants` defaults to 3.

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

[Unreleased]: https://github.com/aditya-deokar/project-latveria/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.2.0
[0.1.1]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.1.1
[0.1.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.1.0
