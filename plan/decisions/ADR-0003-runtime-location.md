# ADR-0003 — Runtime Directory Location (provisional)

- **Status:** Provisional — blocked on `agy` CLI availability
- **Date:** 2026-12-10
- **Phase:** 03 (Antigravity Plugin Scaffold)
- **Deciders:** Project owner

## Context

The transformation plan places the runtime engine at `<plugin-root>/latveria/`
(`config.json`, `checks.sh`, `dashboard.html`, `bin/job.py`, `gate.py`,
`route.py`). Antigravity's loader loads plugin components from `skills/`,
`agents/`, `rules/`, `mcp_config.json`, `hooks.json` and `scripts/`. Its
validator warns under `--strict` about files that the loader ignores.

The `agy` CLI is **not installed** in the current development environment, so
`agy plugin validate --strict .` could not be executed in Phase 03.

## Options

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. `latveria/` at plugin root (as specified) | Matches TRANSFORMATION_PLAN §3; clear product namespace | May produce `--strict` warnings as a non-component directory |
| B. `scripts/latveria/` | `scripts/` is a documented component dir; helper scripts keep executable bits in Marketplace bundles | Deviates from the transformation plan layout; slightly less discoverable |

## Decision

**Provisional Option A** (`latveria/`) per the transformation plan. If
`agy plugin validate --strict .` reports warnings for it once the CLI is
available, relocate the engine to `scripts/latveria/` (Option B) and update all
references in one change.

## Consequences

- All current references use `latveria/` (README, DESIGN, skill, rules, plan).
- Path resolution must be centralized (one constant/helper) so relocation is a
  one-file change.
- Phase 06 (verification) must run the strict validation on a machine with
  Antigravity installed and either confirm this ADR or supersede it.
