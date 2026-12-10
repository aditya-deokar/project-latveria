# ADR-0004 — Lifecycle Hooks: Deferred to Phase 09

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 04 (Skills, Agents & Rules Migration)
- **Deciders:** Project owner

## Context

The upstream design used a Claude Code `Stop` hook on the builder to run the
quality gate when the agent finished. Antigravity supports lifecycle hooks via
`hooks.json` (`PreToolUse`, `PostToolUse`, `SessionStart`, `PreInvocation`,
`PostInvocation`, `Stop`), but a non-zero hook exit is logged and **ignored**
(fail open). OpenCode V2 exposes plugin hooks and permission rules instead, some
of which can block tool calls.

The Latveria builder is instructed to run the gate itself, and the orchestrator
runs it deterministically after the builder returns (`job.py advance` refuses a
`build → gate` move without a matching `GATE: PASS`).

## Decision

**No lifecycle hook is required for the MVP.**

- Antigravity: no `hooks.json` in Phase 04. The orchestrator gate stays
  authoritative.
- OpenCode: permission rules that hard-block edits to `job.json`/protected
  paths are added in Phase 07.
- Phase 09 adds defense-in-depth hooks (Antigravity `Stop` → gate,
  `PreToolUse` → deny state/protected-path edits) only if they measurably help.

## Consequences

- The gate cannot be bypassed by a hook failing open, because hooks are never
  the sole enforcement.
- One less Claude-specific mechanism to port; the pipeline works on both
  surfaces without it.
- Revisit if Antigravity introduces blocking hook semantics.
