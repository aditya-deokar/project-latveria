# Changelog

All notable changes to Project Latveria are documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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

[Unreleased]: https://github.com/aditya-deokar/project-latveria/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/aditya-deokar/project-latveria/releases/tag/v0.1.0
