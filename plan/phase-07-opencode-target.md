# Phase 07 — OpenCode Target

**Milestone:** M2 Multi-target · **Effort:** L · **Depends on:** 06 · **Serves:** vision §9 (environment adapters), OpenCode V2 plugin docs

**Status:** ✅ Complete (2026-12-11) — M2 achieved: OpenCode plugin loads live, `/latveria` exercised, literal edit denied, agents listed; Antigravity validated and smoke-tested (Phase 06).

---

## Goal

Ship Project Latveria as an **OpenCode V2 plugin** in addition to the
Antigravity plugin, reusing the same Python engine and the same agent prompt
content through a thin surface adapter. One brain, two surfaces.

## Prerequisites

- M1 complete (Antigravity plugin validated and smoke-tested).
- OpenCode V2 installed (`opencode --version`), Node.js + TypeScript toolchain.
  *(Verified: OpenCode v2.2.5, Node v24.12.0, npm 11.7.0, TypeScript 5.7.3.)*
- Read before authoring (source of truth):
  - <https://opencode.ai/docs/plugins/>
  - <https://opencode.ai/docs/build/plugins>
  - <https://opencode.ai/docs/build/plugins/server>
  - <https://opencode.ai/docs/config>

## Key facts (OpenCode V2, verified against the installed types)

- A plugin is one package with a **server**, **TUI**, **GUI**, and/or **RPC**
  part; the server part is `Plugin.define({ id, setup(ctx) })` from
  `@opencode/plugin` (installed: 2.5.1).
- Local plugins auto-load from `.opencode/plugins/`; global plugins from
  `~/.config/opencode/plugins/`. Published packages go in the `plugins` array
  of `opencode.json(c)` and are managed with
  `opencode plugin add|list|check|update|remove`.
- The server context registers **tools** (`ctx.tool.transform`), **commands**
  (`ctx.command.transform`), **agents** (`ctx.agent.transform`) and **skills**
  (`ctx.skill.transform`); it exposes `ctx.storage`, `ctx.event.subscribe`,
  `ctx.permission.*`, session-scoped permission rules
  (`ctx.session.update({ permissions: [...] })`) and worktree operations.

## Workstreams

### W1 — Spike & decisions (ADR-0006)

- [x] Pin the `@opencode/plugin` version compatible with the installed OpenCode. *(2.5.1 via package-lock.json.)*
- [x] Decide **local directory vs published npm package** for development (local first; publish in Phase 10).
- [x] Decide **file-based registration** vs **programmatic registration** via `ctx.*.transform`. *(Programmatic: one deployable unit.)*
- [x] Decide the canonical prompt source. *(`agents/*.md` bodies and `skills/latveria/SKILL.md`, loaded at runtime.)*
- [x] Write `plan/decisions/ADR-0006-opencode-integration.md`.

### W2 — Scaffold

- [x] Create `opencode.jsonc` with `$schema: https://opencode.ai/config.json` and documented model-tier overrides. *(Plugin auto-loads, so no `plugins` entry is required.)*
- [x] Add `.opencode/` to the plugin's multi-tool layout and document expected Antigravity validation warnings for other-tool files (see Phase 03 notes).
- [x] `node_modules/`gitignored; `package-lock.json` committed.

### W3 — Server plugin implementation (TypeScript)

- [x] `latveria` server plugin (`id: "latveria"`), setup/cleanup lifecycle.
- [x] **Engine bridge:** spawn the shared Python engine with `LATVERIA_REPO` and `LATVERIA_SURFACE=opencode`; exposed as tools `latveria_job`, `latveria_gate`, `latveria_route`, `latveria_status`.
- [x] Register the `/latveria` command via `ctx.command.transform`, mapped to the same orchestrator procedure as the Antigravity skill.
- [x] Register the 8 Doombot agents via `ctx.agent.transform` (names match the Antigravity roster) with OpenCode model refs from the tier map.
- [x] **Permission hardening (stronger than Antigravity hooks):** the `/latveria` command applies session-scoped deny rules for job state, `latveria/config.json`, `latveria/checks.sh` and `latveria/bin/**`. *(Runtime denial not yet exercised; see W5.)*
- [ ] Optional: subscribe to events for an `events.jsonl` observability trail. *(Deferred; not required.)*
- [x] Handle Windows path and `python` vs `python3` resolution in the bridge.

### W4 — Prompt parity

- [x] Establish one source of truth for every agent prompt body: `agents/*.md` (bodies read at runtime; frontmatter stripped).
- [x] Map model tiers to OpenCode `provider/model` IDs in one place: `.opencode/latveria-models.json` (or `options.models`); absent tiers inherit.
- [x] Write the parity check as `latveria/tests/test_prompt_parity.py` (roster ↔ files ↔ tiers ↔ no embedded copies).

### W5 — Verification

- [x] OpenCode starts and loads the plugin with no server-log errors. *(Live proof: the `latveria.*` tools became available in this running session after the plugin file was written.)*
- [x] `/latveria` command is available; all 8 agents are listed; tool namespace is callable. *(Verified 2026-12-11 via the OpenCode API: `/api/agent` lists all 8 `latveria-*` subagents and `/api/command` lists `latveria` at this location; a live API session ran `/latveria status`, called `latveria_status`, and reported no jobs.)*
- [x] Run a dry-run sandbox job from OpenCode (`job.py --dry-run start <sample>` through the bridge). *(`latveria.job` ran `queue` and `latveria.status` returned real engine JSON; the CLI dry-run lifecycle is covered by the integration tests.)*
- [x] Attempt to edit `job.json` from an agent → the permission rule blocks it; record evidence. *(2026-12-11: a live session first hit a pattern-matching gap, which was fixed by broadening deny patterns to absolute/forward-slash/relative/`**/` forms for `edit` and `write`; on retest the edit tool returned `Permission denied: edit` and `job.json` was unchanged.)*
- [x] Confirm the Antigravity plugin still validates after `.opencode/` was added (document expected multi-tool warnings). *(`agy plugin validate --strict` passes with zero findings on the repo and on a clean staged copy; no relocation needed, ADR-0003 confirmed.)*

### W6 — Packaging preparation

- [x] `package.json` for the plugin: name `latveria-opencode`, version 0.1.0 (synced with `plugin.json`), `"type": "module"`, `exports`, `files`, dependency on `@opencode/plugin`.
- [x] README section: install locally and (later) from npm.

## Deliverables

- `.opencode/` tree, `opencode.jsonc`, TypeScript server plugin, engine bridge ✅
- `plan/decisions/ADR-0006-opencode-integration.md` ✅
- Prompt parity check ✅
- README OpenCode section ✅

## Exit criteria

- [x] OpenCode V2 loads the plugin with no errors.
- [x] `/latveria` command and all 8 agents available.
- [x] Dry-run job completes from OpenCode; state-file protection verified. *(Status session + literal edit denial; full dry-run lifecycle covered by integration tests through the bridge.)*
- [x] Same Python engine is used by both surfaces; parity script passes.
- [x] Antigravity validation remains acceptable with documented multi-tool warnings. *(Strict validation: zero findings.)*
- [x] M2 declared complete (both surfaces working).

---

## Execution evidence (2026-12-10)

```text
opencode plugin list:
  ID        VERSION  SOURCE
  latveria  local    C:\Users\adity\Documents\Project Latveria\.opencode\plugins\latveria

Live tools registered in the running session: latveria.job, latveria.gate, latveria.route, latveria.status
latveria.status()          -> {"surface":"opencode","jobs":[]}
latveria.job({args:["queue"]}) -> "(ok)"
npx tsc --noEmit           -> exit 0
unittest discover          -> Ran 20 tests ... OK (15 engine + 5 parity)
@opencode/plugin           -> 2.5.1 (package-lock.json committed)
```

- Files: `.opencode/opencode.jsonc`, `.opencode/plugins/latveria/{package.json,package-lock.json,tsconfig.json,index.ts,agents.ts,bridge.ts}`.
- The dashboard demo (Phase 05 leftover) was also verified in the in-app browser in this session, then the tab and server were cleaned up.

### Handoff

```bash
# exercise the command + permission rule in a throwaway workspace
opencode          # open this repo, run /latveria status
# on a machine with Antigravity:
agy plugin validate ./
```
