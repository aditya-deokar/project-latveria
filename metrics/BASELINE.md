# Project Latveria — Pilot Metrics Baseline

Status: **awaiting pilot data** (harness ready, Phase 08).

- Protocol: [`plan/pilot/PROTOCOL.md`](../plan/pilot/PROTOCOL.md)
- Human log: [`plan/pilot/human-log.csv`](../plan/pilot/human-log.csv)
- Collector: `python plan/pilot/collect.py --out metrics/REPORT.md`
- Pilot repository: _TBD_
- Pilot slate: _TBD (5–10 issues, see protocol §2)_

## Attention & quality metrics (vision §7)

| Metric | Definition | Value | Manual baseline |
| :--- | :--- | :--- | :--- |
| Human intervention rate | interventions ÷ jobs completed for a run | awaiting data | — |
| Human minutes per delivered feature | total human minutes ÷ verified deliveries | awaiting data | — |
| Autonomous completion rate | merged without escalation or feedback ÷ started | awaiting data | — |
| First-pass gate success rate | round-1 gate PASS ÷ jobs reaching the gate | awaiting data | — |
| Rework rate after review | jobs with review CHANGES ÷ reviewed | awaiting data | — |
| Escalation rate & reasons | escalated ÷ started, grouped by reason | awaiting data | — |
| Recovery rate | interrupted jobs recovered ÷ interrupted | awaiting data | — |
| Verified delivery rate | human-verified deliveries ÷ delivered PRs | awaiting data | — |

"Manual baseline" is the pre-registered estimate of doing each issue by hand
(`pre_estimate_min` in the human log), summed.

## Per-job evidence

_Filled from `metrics/REPORT.md` after the pilot._

## Retrospective

_Write after the pilot: what worked, what consumed attention, top 10 improvements._
