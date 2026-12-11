# Phase 06 smoke test — Antigravity end-to-end (2026-12-11)

Sandbox: private repo `aditya-deokar/latveria-sandbox-smoke`, issue #1
“Add a subtract function”, driven stage-by-stage with the installed
Antigravity plugin (`agy` 1.5.25, plugin `latveria` 0.1.0).

## Result

| Stage | Evidence |
| :--- | :--- |
| Queue/create | `job.py queue` → `new 1`; job `001-add-a-subtract-function` created at `intake` |
| Intake | `DECISION: ACCEPT`, `RISK: low`, `SURFACES: none` (`intake.md`) |
| Route | `inspectors code flash` recorded by `route.py` |
| Spec | `SPEC: Add subtract function to calculator` (`spec.md`, 3 testable criteria) |
| Build | `STATUS: READY` (`build.md`); draft PR #6 opened |
| Gate | `GATE: PASS (round 1, checks exit 0)` (`round-1/checks.md`) |
| Review | `VERDICT: PASS`, no findings (`round-1/review-code.md`) |
| Approve | `APPROVE` with all criteria verified (`decision.md`) |
| Merge | Engine merged PR #6; issue #1 closed; job stage `merged` |

PR: https://github.com/aditya-deokar/latveria-sandbox-smoke/pull/6 (MERGED)

## Bugs found by the smoke test (all fixed)

1. **UTF-8 BOM config crash** — PowerShell-written `config.json` started with a
   BOM; the engine read strict UTF-8 and crashed. Fixed: `load_config` uses
   `utf-8-sig`; regression test `test_config_with_bom_loads`.
2. **Hook denied agent artifacts** — the PreToolUse guard blocked every write
   under the state root, including legitimate `intake.md`/`spec.md`/reviews.
   Fixed: guard only `job.json`/`events.jsonl` under the state root.
3. **Hook allow protocol** — returning `{}` for allow was treated as deny.
   Fixed: always return `{"decision":"allow"}` (and `deny` with reason);
   relative paths resolve against the event `cwd`.
4. **Print-mode background subagents** — a single `agy -p "/latveria run 1"`
   session ends before background subagents finish. Workaround used here:
   drive stages with explicit `--agent latveria-*` print calls (agents are
   dual-mode `mainAgent: true`), with engine commands between stages.
5. **Malformed state crash** — a truncated `job.json` tracebacked `status`.
   Fixed: `load` validates and refuses cleanly; regression test added.
