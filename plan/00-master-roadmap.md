# 00 — Master Roadmap

Milestones, dependencies, traceability, and global risks for Project Latveria.

---

## 1. Milestones

| Milestone | Name | Phases | Exit definition |
| :--- | :--- | :--- | :--- |
| **M0** | Foundation | 01–02 | Legally clean, fully rebranded repository. |
| **M1** | Antigravity Plugin MVP | 03–06 | `latveria` Antigravity plugin validates, installs, and runs one sandboxed job end-to-end. |
| **M2** | Multi-target | 07 | OpenCode V2 plugin loads, shares the engine/prompts, and runs the same sandboxed job. |
| **M3** | Validated System | 08 | ≥5 real issues processed across both surfaces; attention/quality baseline recorded; retrospective accepted. |
| **M4** | Framework | 09 | Core/adapters split with stable contracts; recovery, policy, and observability hardened. |
| **M5** | Distribution | 10 | CI green, v1.0 released on npm + Antigravity Marketplace submission. |

## 2. Phase overview

| Phase | Name | Milestone | Effort | Depends on | Primary outcome |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 01 | Legal & IP compliance | M0 | M | — | License path decided; upstream files removed; IP notices in place |
| 02 | Rebranding & terminology | M0 | M | 01 | Zero `factory`/`Claude`/`ZazenCodes` references |
| 03 | Antigravity plugin scaffold | M1 | S–M | 02 | `plugin.json`, logo, `rules/AGENTS.md`, validated skeleton |
| 04 | Skills, agents & rules migration | M1 | L | 03 | `/latveria` orchestrator + 8 Doombot agents usable in Antigravity |
| 05 | Runtime engine & dashboard | M1 | L | 02 (state decision), 04 (agent names frozen) | Cross-platform `job/gate/route` + Command Board |
| 06 | Verify, package, install | M1 | M | 03–05 | Strict validation, local install, end-to-end smoke test |
| 07 | OpenCode target | M2 | L | 06 | OpenCode V2 TS server plugin sharing engine + prompt parity |
| 08 | Pilot & metrics | M3 | M | 07 | Real-issue evidence, baseline metrics, backlog |
| 09 | Adapter architecture | M4 | L | 08 | Vision §9 architecture with Antigravity + OpenCode adapters |
| 10 | Release & distribution | M5 | M | 06 (v0.x), 07–09 (v1.0) | Tagged releases, CI, npm publish, Marketplace submission |

**Effort scale:** S ≈ one short session, M ≈ one to two sessions, L ≈ multi-session.

## 3. Dependency graph

```text
01 ──▶ 02 ──▶ 03 ──▶ 04 ──▶ 06 ──▶ 07 ──▶ 08 ──▶ 09 ──▶ 10 (v1.0)
               │            ▲
               └──▶ 05 ─────┘
02 ─────────────────▲ (05 needs the rebrand + state-location ADR)
06 ─────────────────────────────▶ 10 (v0.1 local release can precede 08/09)
```

Parallel-safe notes:

- 03 and the *design* of 05 are parallel-safe after 02; 05 implementation
  waits for 04 because agent names/model tiers are frozen there.
- 07 (OpenCode) can start once 06's engine and prompt content are stable.
- 08 pilot harness can be prepared during 07.
- 09 architecture spikes may start during 08 without changing shipped behavior.

## 4. Traceability

### 4.1 TRANSFORMATION_PLAN.md → this plan

| Transformation Plan section | Covered by |
| :--- | :--- |
| Phase 1 — Legal, Licensing & IP | `phase-01-legal-and-ip.md` (W1–W5) |
| Phase 2 — Rebranding & Terminology | `phase-02-rebranding.md` |
| Phase 3 — Target plugin structure | `phase-03-plugin-scaffold.md` |
| Phase 4 — Skills, Agents & Rules | `phase-04-skills-agents-rules.md` |
| Phase 5 — Runtime, Config & Dashboard | `phase-05-runtime-dashboard.md` |
| Phase 6.1 — Git & GitHub setup | `phase-06-verify-package-install.md` W1 (git init moved earlier to Phase 01 as a safety net) |
| Phase 6.2 — Verification & packaging | `phase-06-verify-package-install.md` W2–W4 |

### 4.2 PROJECT_LATVERIA_VISION.md → this plan

| Vision section | Realized by |
| :--- | :--- |
| §2 Philosophy (attention is scarce) | All phases; enforced by 08 metrics |
| §3.1 Autonomous engineering framework | 05 (engine), 09 (architecture) |
| §3.2 A way of working with agents | 04 (Antigravity), 07 (OpenCode), 09 (shared core) |
| §3.3 Human-governed delivery | 04 (approver, escalation), 09 (policy engine) |
| §5.1–5.4 Intake → implementation | 04, 05 |
| §5.5 Validation & quality gates | 05 (`gate`), 09 (hook/permission defense-in-depth) |
| §5.6 Independent review | 04 (reviewer roster) |
| §5.7 Approval & delivery | 04 (`latveria-approver`), 05 |
| §5.8 Learning & recovery | 05 (state), 09 (event log, recovery) |
| §6 Principle 1 — outcome over instructions | 04, 07 (agent prompts) |
| §6 Principle 2 — autonomy with boundaries | 03 (`rules/AGENTS.md`), 07 (OpenCode permissions), 09 (policy) |
| §6 Principle 3 — evidence over confidence | 05 (`gate`), 08 (evidence metrics) |
| §6 Principle 4 — specialization | 04, 07 (agent roster) |
| §6 Principle 5 — persistent execution | 05 (`job.py` state machine) |
| §6 Principle 6 — isolation by default | 05 (worktrees) |
| §6 Principle 7 — quality before progression | 05 (`gate`), 09 (defense-in-depth hooks) |
| §6 Principle 8 — human attention is expensive | 04 (`approver`), 08 |
| §6 Principle 9 — fail safely | 05 (`route` risk), 09 (permissions) |
| §6 Principle 10 — continuous improvement | 08 (retro), 09 (learning loop) |
| §7 Attention metrics | 08 |
| §9 Architectural direction (core + adapters) | 07 (second surface proves the seam), 09 (formalized) |
| §10 What success looks like | 08 acceptance criteria |

### 4.3 Surface documentation → this plan

| Reference | Used in |
| :--- | :--- |
| Antigravity plugin/marketplace docs | 03, 04, 06, 10 |
| OpenCode V2 plugins/build/server/config docs | 07, 09, 10 |

## 5. Cross-cutting decisions to resolve

| ID | Decision | Needed by | Recommended default |
| :--- | :--- | :--- | :--- |
| X1 | License: MIT vs Apache-2.0 (clean-room) | Phase 01 | MIT for simplicity; Apache-2.0 if patent grant matters |
| X2 | Runtime state location: plugin dir vs workspace vs `PLUGIN_DATA`/`ctx.storage` | Phase 05 | Per-target-repo `.latveria/` (see Phase 05 ADR-0002) |
| X3 | Cross-platform checks: `checks.sh` vs `checks.ps1` vs `checks_command` in config | Phase 05 | `checks_command` in `config.json`, default `bash latveria/checks.sh` |
| X4 | Whether a plugin-level `hooks.json` enforces the gate | Phase 09 | Add a `Stop` hook as defense-in-depth; the orchestrator gate remains authoritative (Antigravity hooks fail open) |
| X5 | Runtime directory location that survives `--strict` validation | Phase 03 checkpoint | `latveria/` if accepted; else `scripts/latveria/` |
| X6 | Cost tracking: real price table vs optional | Phase 05 | Optional (disabled by default) |
| X7 | OpenCode package name & publish timing | Phase 07 / 10 | `latveria-opencode` (or `@latveria/opencode-plugin`); publish at v0.1.0 after Phase 07 |
| X8 | Model mapping per surface | Phase 07 | One config file per surface; `pro`/`flash`/`inherit`/`flash_lite` → concrete model IDs |

## 6. Global risk register

| Risk | Likelihood | Impact | Mitigation |
| :--- | :--- | :--- | :--- |
| GPL contamination from upstream code snippets | Medium | High | Phase 01 clean-room discipline; never copy code; extraction log; counsel review |
| Antigravity plugin/model API drift | Medium | Medium | Validate against docs each phase; `agy plugin validate` in CI |
| OpenCode V2 plugin API drift | Medium | Medium | Pin `@opencode/plugin` version; typecheck + load test in CI; migration guide on upgrade |
| Two-surface drift (prompts, tool mapping, model tiers) | High | Medium | Prompt-parity script, shared engine, contract tests, one adapter config per surface |
| Windows incompatibility (shebangs, bash checks) | High | Medium | `sys.executable`, configurable checks command, Windows smoke test in Phase 06/10 |
| Plugin install dir is read-only → state writes fail | High | High | ADR-0002: state lives in the target workspace (or plugin storage for settings), never in the installed plugin |
| Hooks fail open → false sense of enforcement | Medium | High | Gate stays deterministic in the orchestrator; hooks/permissions are defense-in-depth only |
| Over-autonomy: silent wrong changes | Medium | High | Risk routing, approver agent, evidence requirements, fail-safe escalation |
| Marketplace strict-mode warnings from non-component dirs | Medium | Low | Early validation checkpoint; relocate into `scripts/` if needed; document multi-tool filters |
| Model tier mapping churn | Medium | Low | Central model-tier table per surface adapter |

## 7. Backlog (out of scope for the phases above)

- OpenCode TUI/GUI plugin parts (this plan targets the server part only).
- Web UI beyond the static Command Board dashboard.
- Multi-repo / multi-tenant orchestration.
- Non-Antigravity, non-OpenCode adapters beyond the CLI stub in Phase 09.
- Billing/cost optimization across model providers.
- Localization of documentation.

## 8. Definition of Done — v1.0

1. `agy plugin validate --strict .` passes (or the documented filtered variant with zero non-multitool warnings).
2. Antigravity plugin installs in a workspace (`.agents/plugins/latveria`) and globally (`~/.gemini/config/plugins/latveria`) and appears in `agy plugin list`.
3. OpenCode plugin installs (`opencode plugin add` or local `.opencode/plugins/latveria`), loads in V2, and exposes `/latveria` + the 8 agents.
4. `/latveria` orchestrates intake → spec → build → gate → review → approval on a real issue, producing a verified PR draft, on both surfaces.
5. At least 5 pilot jobs completed with evidence; the §7 attention/quality metrics are recorded in `metrics/`.
6. `job.json` is written only by `job.py`; interrupted jobs recover.
7. Core/adapters boundary exists with documented contracts; Antigravity and OpenCode adapters pass the same contract tests.
8. README, DESIGN, CHANGELOG, and LICENSE are complete and contain no upstream or third-party branding.
9. npm package published and Antigravity Marketplace submission sent (or plugin published) with logo, suggested prompts, and deep-link docs.
