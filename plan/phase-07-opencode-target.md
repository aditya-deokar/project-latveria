# Phase 07 — OpenCode Target

**Milestone:** M2 Multi-target · **Effort:** L · **Depends on:** 06 · **Serves:** vision §9 (environment adapters), OpenCode V2 plugin docs

---

## Goal

Ship Project Latveria as an **OpenCode V2 plugin** in addition to the
Antigravity plugin, reusing the same Python engine and the same agent prompt
content through a thin surface adapter. One brain, two surfaces.

## Prerequisites

- M1 complete (Antigravity plugin validated and smoke-tested).
- OpenCode V2 installed (`opencode --version`), Node.js + TypeScript toolchain.
- Read before authoring (source of truth):
  - <https://opencode.ai/docs/plugins/>
  - <https://opencode.ai/docs/build/plugins>
  - <https://opencode.ai/docs/build/plugins/server>
  - <https://opencode.ai/docs/config>

## Key facts (OpenCode V2, verify against docs at implementation time)

- A plugin is one package with a **server**, **TUI**, **GUI**, and/or **RPC**
  part; the server part is `Plugin.define({ id, setup(ctx) })` from
  `@opencode/plugin`.
- Local plugins auto-load from `.opencode/plugins/` (direct `.ts`/`.js` files
  and immediate package directories); global plugins from
  `~/.config/opencode/plugins/`. Published packages go in the `plugins` array
  of `opencode.json(c)` and are managed with
  `opencode plugin add|list|check|update|remove`.
- The server context can register **tools** (`ctx.tool.transform`),
  **commands** (`ctx.command.transform`), **agents** (`ctx.agent.transform`),
  and **skills** (`ctx.skill.transform`); it exposes `ctx.storage`,
  `ctx.event.subscribe`, `ctx.permission.*`, session-scoped permission rules
  (`ctx.session.update({ permissions: [...] })`), worktree operations, and
  session hooks (e.g. prompt admission).
- The V2 plugin API differs from V1; consult the migration guide if any
  upstream snippet is V1-shaped.

## Workstreams

### W1 — Spike & decisions (ADR-0006)

- [ ] Pin the `@opencode/plugin` version compatible with the installed OpenCode.
- [ ] Decide **local directory vs published npm package** for development (local first; publish in Phase 10).
- [ ] Decide **file-based registration** (`.opencode/agents/`, `.opencode/commands/`, `.opencode/skills/`) vs **programmatic registration** via `ctx.*.transform` in the server plugin. Recommendation: programmatic for agents/commands (single deployable unit), file-based only where the docs make it simpler.
- [ ] Decide the canonical prompt source (see W4).
- [ ] Write `plan/decisions/ADR-0006-opencode-integration.md`.

### W2 — Scaffold

```text
.opencode/
├── plugins/
│   └── latveria/
│       ├── index.ts        # server part: Plugin.define({ id: "latveria", setup })
│       ├── agents.ts       # agent registration (or agent files)
│       ├── bridge.ts       # Python engine bridge
│       └── package.json    # local plugin dir metadata (if required)
├── agents/                 # optional file-based agent definitions
├── commands/               # optional file-based commands
└── skills/                 # optional file-based skills
opencode.jsonc              # $schema, plugins entry, permissions, agent/model config
```

- [ ] Create `opencode.jsonc` with `$schema: https://opencode.ai/config.json`, the `plugins` entry (or rely on `.opencode/plugins/` auto-load), and permission rules (W3).
- [ ] Add `.opencode/` to the plugin's multi-tool layout and document expected Antigravity validation warnings for other-tool files (see Phase 03 notes).

### W3 — Server plugin implementation (TypeScript)

- [ ] `latveria` server plugin (`id: "latveria"`), setup/cleanup lifecycle.
- [ ] **Engine bridge:** spawn the shared Python engine (`python latveria/bin/job.py ...`) with `child_process`, stream stdio, return structured results. Expose as tools (`latveria_job`, `latveria_gate`, `latveria_status`) and/or a `/latveria` command.
- [ ] Register the `/latveria` command via `ctx.command.transform`, mapped to the same orchestrator procedure as the Antigravity skill.
- [ ] Register the 8 Doombot agents via `ctx.agent.transform` (names must match Antigravity roster: `latveria-intake`, `latveria-spec`, `latveria-builder`, `latveria-review-*`, `latveria-approver`) with OpenCode model refs.
- [ ] **Permission hardening (stronger than Antigravity hooks):** deny agent edits to `job.json` and protected paths via session-scoped permission rules and/or `ctx.permission.assert` inside custom tools. Use `ctx.storage` only for plugin settings/cache, never job state (ADR-0002).
- [ ] Optional: subscribe to events for an `events.jsonl` observability trail.
- [ ] Handle Windows path/`python` vs `python3` resolution in the bridge (same rule as Phase 05: `sys.executable` inside Python; `python` on Windows).

### W4 — Prompt parity

- [ ] Establish one source of truth for every agent prompt body: canonical files under `prompts/<agent>.md`, with surface-specific frontmatter generated per surface, **or** explicitly documented mirrored pairs if generation is overkill.
- [ ] Map Antigravity model tiers to OpenCode `provider/model` IDs in one config file:
  - `pro` → strongest available model
  - `flash` → fast model
  - `inherit` → session model
- [ ] Write `plan/pilot/check-prompt-parity.py` (or `scripts/check-prompt-parity.mjs`) that fails when Antigravity and OpenCode prompt bodies diverge.

### W5 — Verification

- [ ] OpenCode starts and loads the plugin with no server-log errors.
- [ ] `/latveria` command is available; all 8 agents are listed; tool namespace is callable.
- [ ] Run a dry-run sandbox job from OpenCode (`job.py --dry-run start <sample>` through the bridge).
- [ ] Attempt to edit `job.json` from an agent → the permission rule blocks it; record evidence.
- [ ] Confirm the Antigravity plugin still validates after `.opencode/` was added (document any expected multi-tool warnings).

### W6 — Packaging preparation

- [ ] `package.json` for the plugin: name (e.g. `latveria-opencode` or `@latveria/opencode-plugin`), version synced with `plugin.json`, `"type": "module"`, `exports: { ".": "./src/index.ts" }`, `files`, dependency on `@opencode/plugin`.
- [ ] README section: install locally (`.opencode/plugins/latveria` or `opencode plugin add ./`) and (later) from npm.

## Deliverables

- `.opencode/` tree, `opencode.jsonc`, TypeScript server plugin, engine bridge
- `plan/decisions/ADR-0006-opencode-integration.md`
- Prompt parity check script
- README OpenCode section

## Exit criteria

- [ ] OpenCode V2 loads the plugin with no errors.
- [ ] `/latveria` command and all 8 agents available.
- [ ] Dry-run job completes from OpenCode; state-file protection verified.
- [ ] Same Python engine is used by both surfaces; parity script passes.
- [ ] Antigravity validation remains acceptable with documented multi-tool warnings.
- [ ] M2 declared complete (both surfaces working).
