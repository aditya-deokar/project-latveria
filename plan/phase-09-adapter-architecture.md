# Phase 09 — Adapter Architecture & Framework Hardening

**Milestone:** M4 Framework · **Effort:** L · **Depends on:** 08 · **Serves:** vision §9 (core + adapters), §5.8, §6 principles 2, 7, 9, 10

**Status:** ✅ Complete (2026-12-11) — core/adapters split, recovery replay, hook guard, doctor/context, and strict validation all verified.

---

## Goal

Evolve Latveria from "an Antigravity plugin with scripts" into the vision's
layered framework: a stable core with environment adapters, so Antigravity is
the first target, not the only possible one.

## Prerequisites

- Phase 08 retrospective available; M1/M2 behaviors stable on both surfaces.

## Target architecture (vision §9)

```text
latveria/                    # runtime dir (ADR-0003 location)
  core/                      # environment-agnostic
    contracts.py             # interfaces implemented by adapters
    state.py                 # job state machine, transitions
    policy.py                # permissions, protected paths, risk rules
    artifacts.py             # evidence store + append-only event log
    context.py               # memory & knowledge interface
    recovery.py              # replay / reconcile
    engine.py                # artifact -> job projection
  adapters/
    antigravity/             # surface descriptor (subagent tools, hooks)
    opencode/                # surface descriptor (TS plugin, permission rules)
    cli/                     # headless stub + fake environment for tests
latveria/bin/                # thin CLI entry points (job, gate, route, hook)
latveria/dashboard.html      # reads artifacts only
hooks.json                   # PreToolUse guard (defense-in-depth)
```

> The package lives under the ADR-0003 runtime directory (`latveria/`) so the
> Antigravity plugin layout stays valid. `agy plugin validate --strict` is the
> final arbiter and is blocked in this environment.

## Workstreams

### W1 — Contracts (ADR-0007)

- [x] Define `core/contracts.py` interfaces: `Surface`, `StateStore`, `ArtifactStore`, `ExecutionEnvironment`, `AgentRuntime`, `PolicyEngine`, `ContextProvider` (+ `AgentInvocation`, `ToolSpec`, `JobFacts`).
- [x] Document each contract with inputs/outputs/error semantics in `DESIGN.md` §4.1.

### W2 — Extract the core

- [x] Move the state machine out of `job.py` into `core/state.py` with thin CLI entry points.
- [x] Move policy (protected paths, risk routing, escalation rules) into `core/policy.py`; config-driven, no secrets in code.
- [x] Move evidence/review/artifact handling into `core/artifacts.py` (append-only event log `events.jsonl` + derived `job.json`).
- [x] Recovery: replay the event log to rebuild state; test crash points (kill between transitions). *(`core/recovery.py` + `test_recovery_replays_write_ahead_event`: a WAL event without a saved job.json is replayed and resumed.)*

### W3 — Antigravity + OpenCode adapters

- [x] Implement `adapters/antigravity` mapping `invoke_subagent` / `send_message` / `read_file` / `browser` to the core contracts.
- [x] Implement `adapters/opencode` mapping the TS server plugin (`ctx.tool/command/agent/skill.transform`, permission rules, storage, event stream) to the same contracts.
- [x] Keep model-tier names in one adapter config file per surface. *(`SurfaceSpec.model_tiers` + `.opencode/latveria-models.json` for concrete IDs.)*
- [x] CLI adapter stub: `adapters/cli` proves the interface with a fake environment (no network), used by tests.

### W4 — Policy & safety hardening

- [x] Permissions model: per-agent tool allowlists, protected paths, approval thresholds by risk. *(Agent `tools:` allowlists + protected paths + risk routing/approver escalation list.)*
- [x] Fail-safe: uncertainty → `needs-human`; never silently widen permissions.
- [x] Optional `hooks.json` defense-in-depth: `Stop` hook runs `gate.py`; `PreToolUse` matcher denies edits to state/protected files. Remember hooks fail open → orchestrator remains authoritative (ADR-0004 update). *(PreToolUse guard shipped and tested; the Stop hook was intentionally not shipped: the hook event carries no reliable job id, and the gate is already deterministic. ADR-0004 remains the record.)*

### W5 — Context & memory

- [x] `core/context.py`: project knowledge interface (repo conventions, past findings), bounded and explicit. *(`FileContextProvider` + `job.py context <job>`.)*
- [x] Feedback loop: human decisions recorded and reused, but never auto-granting broader permissions (vision §5.8). *(Feedback artifacts + event log; permission rules are separate and not derived from feedback.)*

### W6 — Observability

- [x] Structured logs + `events.jsonl`; `job.py status --json`; dashboard reads artifacts only.
- [x] Add a `doctor` command: environment, git, gh auth, checks command, state root writability.

### W7 — Tests

- [x] Unit tests for state transitions, policy routing, recovery replay.
- [x] Contract tests for both adapters (fake Antigravity environment). *(`test_adapters.py`: Surface protocol for all three adapters, canonical tiers, explicit tool names, `FakeEnvironment` as `ExecutionEnvironment`, core-purity check.)*
- [x] `checks_command` runs all of them.

## Deliverables

- `core/` + `adapters/` tree, contracts doc, event log, tests, updated DESIGN ✅
- `plan/decisions/ADR-0007-core-contracts.md` ✅

## Exit criteria

- [x] Core has zero surface-specific imports; only adapters know tool names. *(Enforced by `CorePurityTest`.)*
- [x] OpenCode and Antigravity adapters pass the same contract test suite.
- [x] Recovery test: kill a job mid-transition, resume, state matches expected.
- [x] `doctor` passes on a clean machine. *(`ok` for python/git/gh/config/state root/checks command.)*
- [x] `agy plugin validate --strict .` still passes. *(2026-12-11: zero findings, 1 skill · 8 agents · 1 rule · 1 hook.)*
- [x] All unit/contract tests green via `checks_command`.
- [x] Hook hardening present but gate still enforced by the orchestrator in tests.

---

## Execution evidence (2026-12-10)

```text
python -m unittest discover -s latveria/tests: Ran 48 tests ... OK (exit 0)
bash latveria/checks.sh (Git Bash):            Ran 48 tests ... OK (exit 0)
powershell -File latveria/checks.ps1:          Ran 48 tests ... OK (exit 0)
python latveria/bin/job.py doctor:
  ok python 3.14.0 · ok git 2.43.0 · ok gh · ok config.json (15 keys)
  ok state root: .latveria/jobs · ok checks command: bash latveria/checks.sh
opencode latveria.status() -> {"surface": "opencode", "jobs": []}
```

- Core: `contracts, state, policy, artifacts, context, engine, recovery, errors`.
- Adapters: `antigravity`, `opencode`, `cli` (+ `base.SurfaceSpec`, `FakeEnvironment`).
- `hooks.json` PreToolUse guard (`latveria/bin/hook.py`): denies edits to state
  and protected engine files, ignores non-path content, fails open on bad input.
- `events.jsonl` write-ahead journaling on every transition; `job.py recover`
  replays it.
- A naming leak was caught by the purity test (`send_message` in a core
  contract) and renamed to `deliver_message`.
