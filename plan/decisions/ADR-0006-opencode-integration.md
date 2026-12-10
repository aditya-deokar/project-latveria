# ADR-0006 — OpenCode Integration

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 07 (OpenCode Target)
- **Deciders:** Project owner

## Context

Project Latveria must run on OpenCode V2 as well as Antigravity, sharing one
engine and one set of prompts. OpenCode V2 plugins are packages with a server
part (`Plugin.define({ id, setup(ctx) })` from `@opencode/plugin`) that can
register tools, commands, agents and skills, apply permission rules, and
subscribe to events. `@opencode/plugin` 2.5.1 is the version installed during
this phase.

## Options

| Decision | Options | Chosen |
| :--- | :--- | :--- |
| Distribution during development | auto-load dir vs `plugins` array | **`.opencode/plugins/latveria/` auto-load**; npm package in Phase 10 |
| Agent registration | file-based (`.opencode/agents/`) vs programmatic (`ctx.agent.transform`) | **Programmatic** — one deployable unit, prompts loaded from canonical files |
| Prompt source | duplicate prompts in TS vs reuse `agents/*.md` + `skills/latveria/SKILL.md` | **Reuse** (frontmatter stripped at load) |
| Model mapping | hardcode IDs vs tier map | **Tier map**: `options.models` then `.opencode/latveria-models.json`; absent tier inherits |
| State protection | prompt-only vs session permission rules | **Session-scoped deny rules** on state/protected paths when `/latveria` runs |
| Engine bridge | reimplement in TS vs spawn the Python engine | **Spawn** `job.py`/`gate.py` with `LATVERIA_REPO` + `LATVERIA_SURFACE=opencode` |

## Decision

Build a thin TypeScript server plugin that:

1. Registers the `/latveria` command, which hardens the session (deny edits to
   job state, `latveria/config.json`, `latveria/checks.sh`, `latveria/bin/**`)
   and then prompts the session with the canonical orchestrator procedure
   (`skills/latveria/SKILL.md`, frontmatter stripped) plus OpenCode surface
   notes and the user request.
2. Registers the eight Doombots as subagents from `agents/*.md` (body = system
   prompt, tier from the canonical roster).
3. Registers engine tools (`latveria_job`, `latveria_gate`, `latveria_status`)
   that spawn the shared Python engine.

## Consequences

- Zero duplicated prompt text: the parity test (`latveria/tests/test_prompt_parity.py`) enforces the roster/file match.
- The `.opencode/` tree is a multi-tool file in the Antigravity plugin; Antigravity warns on such files under `--strict` and CI must filter them (documented in Phase 10).
- `node_modules/` must be gitignored.
- OpenCode's plugin API is V2-only and can drift; the package version is pinned by the lockfile and checked in CI.
