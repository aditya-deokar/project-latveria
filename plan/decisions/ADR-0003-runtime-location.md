# ADR-0003 — Runtime Directory Location

- **Status:** Accepted (confirmed by `agy plugin validate --strict`, 2026-12-11)
- **Date:** 2026-12-10 (confirmed 2026-12-11)
- **Phase:** 03 (Antigravity Plugin Scaffold)
- **Deciders:** Project owner

## Context

The transformation plan places the runtime engine at `<plugin-root>/latveria/`
(`config.json`, `checks.sh`, `dashboard.html`, `bin/job.py`, `gate.py`,
`route.py`). Antigravity's loader loads plugin components from `skills/`,
`agents/`, `rules/`, `mcp_config.json`, `hooks.json` and `scripts/`. Its
validator warns under `--strict` about files that the loader ignores.

The `agy` CLI (1.5.25) is installed at `~/.gemini/bin/agy.exe` on this machine
(it was simply not on `PATH`). `agy plugin validate --strict .` passes with
zero findings, so the loader accepts the `latveria/` runtime directory.

## Options

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. `latveria/` at plugin root (as specified) | Matches TRANSFORMATION_PLAN §3; clear product namespace | May produce `--strict` warnings as a non-component directory |
| B. `scripts/latveria/` | `scripts/` is a documented component dir; helper scripts keep executable bits in Marketplace bundles | Deviates from the transformation plan layout; slightly less discoverable |

## Decision

**Option A** (`latveria/`) per the transformation plan — confirmed. No
relocation to `scripts/latveria/` is needed.

## Consequences

- All current references use `latveria/` (README, DESIGN, skill, rules, plan).
- Path resolution is centralized (one constant/helper) so a future relocation
  would still be a small change.
- `agy plugin validate --strict .` and on a clean staged copy both pass with
  zero findings (Phase 06 evidence).
