# Phase 08 — Pilot & Metrics Baseline

**Milestone:** M3 Validated System · **Effort:** M · **Depends on:** 07 · **Serves:** vision §7 (measure attention saved), §10 (success), §6 principle 10

**Status:** ◐ Harness implemented (2026-12-10) — the pilot run itself awaits real issues, human time and both surfaces.

---

## Goal

Run Latveria on real issues and measure the only thing that matters:
**human attention saved without sacrificing quality**. Establish the
baseline the framework will be judged against.

## Prerequisites

- M2 complete: plugin working on both surfaces (Antigravity + OpenCode), end-to-end sandbox run passed.
  *(OpenCode verified live; Antigravity validation still blocked on `agy`.)*
- A pilot repository (small, real, non-critical) with 5–10 issues of varying
  risk (docs-only, small bug, feature, risky refactor). **Not yet selected.**

## Workstreams

### W1 — Pilot protocol

- [x] Define the protocol in `plan/pilot/PROTOCOL.md`:
  - Issue selection criteria and expected risk class.
  - What counts as "human intervention" (prompt, clarification, manual fix, approval, abort).
  - When to stop a job (unsafe, ambiguous, repeated gate failure ×2).
  - Evidence collected per job (job.json, gate evidence, review findings, PR link, human minutes).
- [x] Instrument: `job.py status --json` and a small `plan/pilot/collect.py` (or manual log) capturing per-job: start/end, gate attempts, review cycles, escalations, human minutes. *(`collect.py` reads job state + `human-log.csv`; `selftest.py` asserts the metric math on a synthetic fixture.)*

### W2 — Run the pilot

- [ ] Process each issue through the full pipeline.
- [ ] Run at least one job through OpenCode and one through Antigravity to validate cross-surface parity.
- [ ] Record human minutes per job (stopwatch or timestamped log entries).
- [ ] Log every escalation with reason and outcome.
- [ ] For failures: capture root cause class (spec gap, gate flake, agent error, permission, environment).

### W3 — Metrics

Compute and record in `metrics/BASELINE.md`:

| Metric | Definition |
| :--- | :--- |
| Human intervention rate | interventions ÷ completed jobs |
| Human minutes per delivered feature | total human minutes ÷ verified deliveries |
| Autonomous completion rate | jobs finished without mid-run human input ÷ started |
| First-pass gate success rate | jobs passing gate on attempt 1 ÷ jobs |
| Rework rate after review | jobs requiring post-review changes ÷ reviewed |
| Escalation rate & reasons | escalations ÷ jobs, grouped by reason |
| Recovery rate | interrupted jobs resumed successfully ÷ interrupted |
| Verified delivery rate | PRs judged correct ÷ PRs produced |

- [ ] Compare against the pre-pilot manual baseline (estimate per issue before starting, in the same log).
- [ ] Write a retrospective: what the system did well, what ate human attention, top 10 improvements.

*Template ready in `metrics/BASELINE.md`; values await the pilot.*

### W4 — Backlog feed

- [ ] File the retrospective findings as GitHub issues labeled `latveria:needs-info` or plain backlog issues.
- [ ] Classify each into Phase 09 (architecture/policy) or Phase 10 (release/docs) scope.

## Deliverables

- `plan/pilot/PROTOCOL.md`, per-job evidence folders, `metrics/BASELINE.md`, retrospective
  *(`PROTOCOL.md`, `human-log.csv`, `collect.py`, `selftest.py` and the `BASELINE.md` template are done; evidence and retrospective follow the pilot.)*

## Exit criteria

- [ ] ≥5 finished jobs with evidence.
- [ ] All eight metrics computed and recorded.
- [ ] Every failure has a root-cause class.
- [ ] At least one job executed on each surface with comparable outcomes.
- [ ] Retrospective accepted; Phase 09 backlog prioritized.
- [ ] Acceptance check against vision §10: a developer can hand over a mission and return to "what was requested / changed / why / checks passed / unresolved / approval needed".

---

## Execution evidence (2026-12-10)

```text
$ python plan/pilot/selftest.py
OK: collector metrics match the fixture
{ "jobs_started": 2, "human_intervention_rate": 1.0,
  "human_minutes_per_delivery": 12.0, "autonomous_completion_rate": 0.5,
  "first_pass_gate_success_rate": 0.5, "rework_rate_after_review": 0.5,
  "escalation_rate": 0.5, "recovery_rate": 0.0,
  "verified_delivery_rate": 1.0, "manual_baseline_minutes": 65.0,
  "surfaces": ["antigravity", "opencode"] }
```

- Created: `plan/pilot/PROTOCOL.md`, `plan/pilot/human-log.csv`,
  `plan/pilot/collect.py`, `plan/pilot/selftest.py`, `metrics/BASELINE.md`.
- No pilot data exists yet, and none is fabricated: the collector reports
  `awaiting data` for anything the human log has not provided.
