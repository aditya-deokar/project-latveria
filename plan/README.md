# Project Latveria — Implementation Plan

> **BUILD AUTONOMOUSLY. VERIFY EVERYTHING. ESCALATE INTELLIGENTLY.**

This folder is the operational plan that turns the governing documents into
executable, phase-wise work. Latveria ships as **two plugins over one engine**:
a **Google Antigravity plugin** and an **OpenCode V2 plugin**.

| Document | Role |
| :--- | :--- |
| [`PROJECT_LATVERIA_VISION.md`](../PROJECT_LATVERIA_VISION.md) | **Why** — philosophy, lifecycle, principles, success definition. |
| [`TRANSFORMATION_PLAN.md`](../TRANSFORMATION_PLAN.md) | **What** — concrete migration tasks for the imported upstream reference. |
| This `plan/` folder | **How / when** — ordered phases, exit criteria, verification, and the bridge from migration to the full vision. |

Supporting references:

- Antigravity Marketplace: <https://antigravity.google/docs/marketplace/>
- Antigravity plugin authoring: <https://antigravity.google/docs/build-plugins/>
- Marketplace launch post: <https://antigravity.google/blog/plugin-marketplace-in-antigravity/>
- OpenCode plugins: <https://opencode.ai/docs/plugins/>
- OpenCode plugin authoring (V2): <https://opencode.ai/docs/build/plugins>

---

## 1. Plan structure

| File | Milestone | Outcome |
| :--- | :--- | :--- |
| [`00-master-roadmap.md`](00-master-roadmap.md) | — | Milestones, dependency graph, traceability, global risks, v1.0 Definition of Done |
| [`phase-01-legal-and-ip.md`](phase-01-legal-and-ip.md) | **M0 Foundation** | Legally clean codebase, license decision, IP hygiene |
| [`phase-02-rebranding.md`](phase-02-rebranding.md) | **M0 Foundation** | 100% Project Latveria terminology, zero upstream/Claude branding |
| [`phase-03-plugin-scaffold.md`](phase-03-plugin-scaffold.md) | **M1 Antigravity MVP** | Valid Antigravity plugin skeleton (`plugin.json`, logo, rules) |
| [`phase-04-skills-agents-rules.md`](phase-04-skills-agents-rules.md) | **M1 Antigravity MVP** | `/latveria` orchestrator skill + 8 migrated Doombot agents |
| [`phase-05-runtime-dashboard.md`](phase-05-runtime-dashboard.md) | **M1 Antigravity MVP** | Cross-platform engine (`job`, `gate`, `route`), config, Command Board |
| [`phase-06-verify-package-install.md`](phase-06-verify-package-install.md) | **M1 Antigravity MVP** | Validated, installable plugin + smoke-tested end-to-end run |
| [`phase-07-opencode-target.md`](phase-07-opencode-target.md) | **M2 Multi-target** | OpenCode V2 plugin (TS server part) sharing the engine and prompts |
| [`phase-08-pilot-and-metrics.md`](phase-08-pilot-and-metrics.md) | **M3 Validated System** | Real-issue pilot, attention/quality baseline, retrospective |
| [`phase-09-adapter-architecture.md`](phase-09-adapter-architecture.md) | **M4 Framework** | Core/adapters split, contracts, memory, recovery, policy hardening |
| [`phase-10-release-marketplace.md`](phase-10-release-marketplace.md) | **M5 Distribution** | Release engineering, CI, npm + Marketplace distribution |
| [`phase-11-ux-reliability.md`](phase-11-ux-reliability.md) | **Post-0.3.0 hardening** | Truthful board liveness, project init, local jobs, orchestration ergonomics (from the 2026-12-17 real-job report) |

## 2. How to execute the plan

1. **Work phases strictly in order** unless a phase declares parallel-safe
   workstreams. A phase begins only when every exit criterion of its
   predecessor is met and recorded.
2. **Tick checkboxes as you go** (`- [ ]` → `- [x]`) and append evidence
   (command output, file paths, metrics) below each exit criterion.
3. **Record decisions in ADR form.** Each phase that makes an architectural or
   legal decision writes it to `plan/decisions/ADR-XXXX-<slug>.md`
   (context → options → decision → consequences).
4. **No scope smuggling.** Anything discovered mid-phase that is not needed for
   that phase's exit criteria goes to the *Backlog* section of
   `00-master-roadmap.md`.
5. **Validation is a gate, not a formality.** `agy plugin validate --strict`
   (or the documented filtered variant) must pass for Antigravity, and the
   OpenCode package must typecheck and load, before a phase is considered done.

## 3. Current state snapshot (start of plan)

- Working directory: `C:\Users\adity\Documents\Project Latveria` (not yet a git repo).
- Imported upstream reference present: `factory/` (`bin/job`, `bin/gate`,
  `bin/route`, `checks.sh`, `config.json`, `dashboard.html`), `.claude/agents/`
  (8 agents), `.claude/skills/factory/`, `examples/jobs/` (4 sample jobs),
  `docs/assets/`, `DESIGN.md`, `INSTALL.md`, `LICENSE` (GPLv3), `README.md`.
- Governing docs present: `PROJECT_LATVERIA_VISION.md`, `TRANSFORMATION_PLAN.md`.
- No `plugin.json`, no `latveria/` runtime, no `.opencode/` tree, no logo, no chosen license for the derivative work.

## 4. Locked starting decisions (revisit only via a recorded ADR)

| # | Decision | Rationale |
| :--- | :--- | :--- |
| D1 | **Clean-room path (Path A)** from `TRANSFORMATION_PLAN.md` §1.1, targeting **MIT** (fallback Apache-2.0) | Keeps Latveria independently licensable and distributable as plugins. |
| D2 | **Dual target: Antigravity (first surface) + OpenCode V2 (second surface)** | Vision §9: environment adapters, not a single-environment design; user requirement. |
| D3 | **Plugin name `latveria`**, runtime directory `latveria/`, slash command `/latveria` | `TRANSFORMATION_PLAN.md` §2 terminology mapping. |
| D4 | **Engine language stays Python 3** (`job.py`, `gate.py`, `route.py`), dashboard stays static HTML/JS | Minimal rewrite risk; cross-platform via `sys.executable`. |
| D5 | **`job.py` remains the sole writer of `job.json`** | Deterministic state machine; agents never hand-edit job state. |
| D6 | **One engine, two surfaces**: surface plugins are thin adapters around the shared engine and canonical prompts | Prevents behavior drift; enables the vision's adapter architecture. |

> ⚠️ This plan is engineering guidance, not legal advice. Have counsel review
> the clean-room process and license choice before any public/commercial
> release (Phase 01, W5).

## 5. Status board

| Phase | Status |
| :--- | :--- |
| 01 Legal & IP | ✅ Complete (2026-12-10) |
| 02 Rebranding | ✅ Complete (2026-12-10) |
| 03 Antigravity scaffold | ◐ Implemented; `agy` validation pending (CLI not installed) |
| 04 Skills, agents & rules | ◐ Implemented; runtime checks pending (`agy` not installed) |
| 05 Runtime & dashboard | ✅ Complete (2026-12-10) |
| 06 Verify, package, install | ✅ Complete (Antigravity e2e merged PR #6) |
| 07 OpenCode target | ✅ Complete (M2: both surfaces working) |
| 08 Pilot & metrics | ✅ Complete (5/5 merged, baseline recorded) |
| 09 Adapter architecture | ✅ Complete (strict validation passes) |
| 10 Release & distribution | ◐ v0.2.0 published on npm; v0.4.0 prepared on `ux-reliability-2026-12-17` (publish pending); v1.0/Marketplace submission pending |
| 11 UX & reliability | ✅ Phases 0–6 complete: PR [#5](https://github.com/aditya-deokar/project-latveria/pull/5) open (stacked on #4); publish pending |
