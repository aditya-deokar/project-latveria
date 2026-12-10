# Phase 09 — Adapter Architecture & Framework Hardening

**Milestone:** M4 Framework · **Effort:** L · **Depends on:** 08 · **Serves:** vision §9 (core + adapters), §5.8, §6 principles 2, 7, 9, 10

---

## Goal

Evolve Latveria from "an Antigravity plugin with scripts" into the vision's
layered framework: a stable core with environment adapters, so Antigravity is
the first target, not the only possible one.

## Prerequisites

- Phase 08 retrospective available; M1/M2 behaviors stable on both surfaces.

## Target architecture (vision §9)

```text
core/                       # environment-agnostic
  state/                    # job state machine, transitions, recovery
  orchestration/            # scheduling, concurrency, retries, escalation
  policy/                   # permissions, protected paths, risk rules
  context/                  # memory & knowledge interfaces
  artifacts/                # evidence store, review findings, gate results
  contracts/                # interfaces implemented by adapters
adapters/
  antigravity/              # skills/agents/rules/hooks wiring, subagent calls
  opencode/                 # TS server plugin: tool/command/agent registration, permission rules
  cli/                      # stub: headless runner for future environments
checks/                     # project-specific checks runner
dashboard/                  # reads artifacts through core
```

> Keep the plugin-facing layout valid: Antigravity only loads
> `skills/`, `agents/`, `rules/`, `hooks.json`, `mcp_config.json`, `scripts/`.
> Put the Python core under `scripts/latveria/` (or the ADR-0003 location) and
> reference it from the skill. Do not break `agy plugin validate --strict`.

## Workstreams

### W1 — Contracts (ADR-0007)

- [ ] Define `core/contracts/` interfaces: `ExecutionEnvironment` (spawn agent, send message, read result), `AgentRuntime` (model tiers, capabilities), `ToolProvider`, `ArtifactStore`, `PolicyEngine`, `StateStore`.
- [ ] Document each contract with inputs/outputs/error semantics in `DESIGN.md`.

### W2 — Extract the core

- [ ] Move the state machine out of `job.py` into `core/state` with thin CLI entry points.
- [ ] Move policy (protected paths, risk routing, escalation rules) into `core/policy`; config-driven, no secrets in code.
- [ ] Move evidence/review/artifact handling into `core/artifacts` (append-only event log `events.jsonl` + derived `job.json`).
- [ ] Recovery: replay the event log to rebuild state; test crash points (kill between transitions).

### W3 — Antigravity + OpenCode adapters

- [ ] Implement `adapters/antigravity` mapping `invoke_subagent` / `send_message` / `read_file` / `browser` to the core contracts.
- [ ] Implement `adapters/opencode` mapping the TS server plugin (`ctx.tool/command/agent/skill.transform`, permission rules, storage, event stream) to the same contracts.
- [ ] Keep model-tier names in one adapter config file per surface.
- [ ] CLI adapter stub: `adapters/cli` proves the interface with a fake environment (no network), used by tests.

### W4 — Policy & safety hardening

- [ ] Permissions model: per-agent tool allowlists, protected paths, approval thresholds by risk.
- [ ] Fail-safe: uncertainty → `needs-human`; never silently widen permissions.
- [ ] Optional `hooks.json` defense-in-depth: `Stop` hook runs `gate.py`; `PreToolUse` matcher denies edits to state/protected files. Remember hooks fail open → orchestrator remains authoritative (ADR-0004 update).

### W5 — Context & memory

- [ ] `core/context`: project knowledge interface (repo conventions, past findings), bounded and explicit.
- [ ] Feedback loop: human decisions recorded and reused, but never auto-granting broader permissions (vision §5.8).

### W6 — Observability

- [ ] Structured logs + `events.jsonl`; `job.py status --json`; dashboard reads artifacts only.
- [ ] Add a `doctor` command: environment, git, gh auth, checks command, state root writability.

### W7 — Tests

- [ ] Unit tests for state transitions, policy routing, recovery replay.
- [ ] Contract tests for both adapters (fake Antigravity environment).
- [ ] `checks_command` runs all of them.

## Deliverables

- `core/` + `adapters/` tree, contracts doc, event log, tests, updated DESIGN

## Exit criteria

- [ ] Core has zero surface-specific imports; only adapters know tool names.
- [ ] OpenCode and Antigravity adapters pass the same contract test suite.
- [ ] Recovery test: kill a job mid-transition, resume, state matches expected.
- [ ] `doctor` passes on a clean machine.
- [ ] `agy plugin validate --strict .` still passes.
- [ ] All unit/contract tests green via `checks_command`.
- [ ] Hook hardening present but gate still enforced by the orchestrator in tests.
