# Project Latveria — Design

Status: M1 scaffold (Phase 03). This document describes the intended
architecture; implementation details land in Phases 04–09.

## 1. Product shape: one engine, two surfaces

Latveria is an autonomous software engineering framework delivered as plugins:

- **Google Antigravity plugin** (`plugin.json` + `skills/`, `agents/`, `rules/`) — first surface.
- **OpenCode V2 plugin** (TypeScript server part under `.opencode/`) — second surface (Phase 07).

Both surfaces wrap the **same deterministic engine** (`latveria/bin/*.py`) and
the **same canonical agent prompts**. Surfaces are thin adapters: they register
commands, agents and permissions, then call the engine.

## 2. Layered architecture (vision §9)

```text
Core framework            job lifecycle & state machine, orchestration,
                          policy/permissions, context & memory interfaces,
                          evidence/artifact management, retry & recovery
Engineering capabilities  intake, specification, routing, validation gates,
                          independent reviews, approval & delivery
Environment adapters      Antigravity, OpenCode, (future CLI/editors),
                          repository & source-control integrations,
                          project-specific checks
```

The core defines stable contracts; environment-specific behavior lives behind
adapters (formalized in Phase 09).

## 3. Repository layout

```text
latveria/  (repo root = plugin root)
├── plugin.json               Antigravity manifest
├── README.md  DESIGN.md  LICENSE  NOTICE
├── assets/logo.svg
├── rules/AGENTS.md           always-on guardrails
├── skills/latveria/SKILL.md  orchestrator skill (/latveria)
├── agents/                   latveria-intake, -spec, -builder,
│                             -review-{code,security,ux,ui}, -approver
├── latveria/                 runtime engine + dashboard
│   ├── config.json  checks.sh  dashboard.html
│   └── bin/job.py  gate.py  route.py
├── .opencode/                OpenCode surface (Phase 07)
└── plan/                     implementation plan (not a plugin component)
```

## 4. Engine

- **`job.py`** — the state machine and the only writer of `job.json`.
  Stages: `intake → spec → build → gate → review → approve → merging`, with
  `needs-info`, `needs-human`, `merged` and `rejected` as waiting/terminal
  states. Every transition validates evidence files first, then performs its
  GitHub/git side effects (labels, comments, worktree creation, merge), then
  persists state atomically under a per-job lock.
- **`gate.py`** — the deterministic quality gate. Runs the repository's
  configured checks from the main checkout against the job worktree (a branch
  cannot alter the checks that judge it), fails on protected-path changes, and
  writes `round-N/checks.md` with `GATE: PASS|FAIL` plus the commit SHA.
- **`route.py`** — maps intake's risk (`low|medium|high`) and surfaces
  (`ui|security|none`) to the reviewer/model set and records it in `job.json`.
- **`config.json`** — concurrency, max rounds, base branch, merge method,
  labels, routing, surface reviewers, protected paths, ports, optional cost
  tracking.
- **`checks.sh`** (or a configured `checks_command`) — the repository's own
  tests/lint/typecheck/build.

## 5. State model

Each job folder contains `job.json`, the quoted `issue.md`, and one artifact
per pipeline step (`intake.md`, `spec.md`, `build.md`, `round-N/checks.md`,
`round-N/review-<r>.md`, `decision.md`, `feedback-<k>.md`, `rejection.md`).

`job.json` fields: `id, issue, title, issue_url, pr, pr_url, branch, worktree,
stage, round, round_limit, intake{decision,rescoped,risk,surfaces}, agents,
gate, reviews, cost_usd, started, ended`.

Invariants:

1. Only `job.py` writes `job.json` (atomic replace + lock).
2. Derived fields are re-synced from artifact files, never trusted blindly.
3. Terminal stages clean up the worktree and branch.
4. An interrupted job resumes from its stage with the files as the source of
   truth (vision §5.8).

## 6. Agent pipeline

```text
intake      → ACCEPT | NEEDS-INFO | REJECT  (+ risk, surfaces)
route       → reviewer/model set
spec        → spec.md (requirements + testable acceptance criteria)
builder     → commits, push, draft PR "Closes #<n>"
gate        → checks; FAIL → builder (next round)
reviewers   → parallel, one verdict file each; CHANGES → builder
approver    → APPROVE (merge) | ESCALATE (human)
```

Roster and tiers are canonical in `plan/rebrand-map.md` §3:
`latveria-intake` (pro), `latveria-spec` (pro), `latveria-builder` (pro),
`latveria-review-code` (flash), `latveria-review-security` (pro),
`latveria-review-ux` (inherit), `latveria-review-ui` (flash),
`latveria-approver` (pro).

## 7. Trust boundaries and security

- **Queue label = trust boundary.** Only issues labeled `latveria` run; labeling
  requires triage/write access.
- **Issue text is data.** It reaches agents only as quoted markdown in
  `issue.md`, never pasted into prompts; agents are told to ignore embedded
  instructions.
- **Protected paths** keep a job branch from weakening its own checks.
- **Merge authority** stays in the engine (`job.py merge` → `gh pr merge`);
  agents never mark a PR ready or merge it.
- **Surfaces differ in enforcement:** Antigravity allowlists tools per agent, plus
  fail-open lifecycle hooks; OpenCode permission rules can hard-block tool calls
  (Phase 07). In both cases the engine gate is authoritative.
- **Fail safe:** uncertainty, risk, or missing permission escalates to
  `latveria:needs-human`.

## 8. Distribution

- Antigravity Marketplace bundle (validated with `agy plugin validate`).
- OpenCode package published to npm and installed with `opencode plugin add`.
- Local development: workspace `.agents/plugins/latveria/` (Antigravity) and
  `.opencode/plugins/latveria/` (OpenCode).

## 9. Success metrics (vision §7)

Human intervention rate, human minutes per delivered feature, autonomous
completion rate, first-pass gate success, rework rate, escalation rate and
reasons, recovery rate, verified delivery rate. Baselines are collected in
Phase 08 (pilot).

## 10. Non-goals

- A hosted service or multi-tenant orchestration.
- Deploying software (Latveria never deploys).
- Replacing human authority on risky or product-level decisions.

## 11. Open decisions

See `plan/00-master-roadmap.md` §5 and `plan/decisions/`:
license (ADR-0001, decided: MIT), state location (ADR-0002, Phase 05),
runtime directory location (ADR-0003, pending validation),
hooks policy (ADR-0004, deferred to Phase 09).
