# ADR-0007 — Core Contracts and the Adapter Boundary

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 09 (Adapter Architecture & Framework Hardening)
- **Deciders:** Project owner

## Context

Latveria now runs on two surfaces (Antigravity and OpenCode) with one Python
engine. The vision (§9) requires a stable core plus environment adapters so a
third surface can be added without rewriting the framework. Before this phase
the engine was a set of scripts that knew about Antigravity-flavoured agent
flow and OpenCode-specific tool names indirectly.

## Options

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. Keep the monolith (`job.py` owns everything) | No refactor risk | Every new surface forks behavior; no testable contract |
| B. Layered core + adapters (recommended) | Testable contracts, one place per surface, matches vision §9 | More modules; needs discipline |

## Decision

**Option B.** The runtime is the Python package `latveria`:

- `latveria/core/` is surface-agnostic: `contracts` (Protocols), `state`
  (stages/transitions/validation), `policy` (routing, protected paths, checks
  resolution), `artifacts` (file store + append-only event log), `context`
  (bounded agent context), `engine` (artifact → job projection) and `recovery`
  (event replay/reconcile).
- `latveria/adapters/` holds `antigravity`, `opencode` and `cli` surface
  descriptors plus a fake in-memory environment for contract tests.
- `latveria/bin/*.py` stay thin CLI entry points over the core.
- The calling surface is explicit (`--surface` / `LATVERIA_SURFACE`), never
  inferred from tool names.
- Every transition is journaled to `events.jsonl` **before** `job.json` is
  saved (write-ahead), enabling replay-based recovery.

## Consequences

- A new surface requires only a new adapter descriptor + contract tests.
- `latveria/tests` covers the state table, policy, artifacts, recovery, adapter
  contracts and core purity (core may not contain surface tool names).
- `hooks.json` adds a PreToolUse guard as defense-in-depth; the deterministic
  gate stays authoritative because hooks fail open.
- ADR-0003 (runtime directory) still applies: the package lives under
  `latveria/` until `agy plugin validate --strict` says otherwise.
