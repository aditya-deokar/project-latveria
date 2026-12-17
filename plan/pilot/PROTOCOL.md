# Project Latveria — Pilot Protocol

Status: harness ready; the pilot has since run (see `metrics/BASELINE.md`).
This protocol is kept as the record of how it was run.

Purpose: measure the only thing that matters (vision §7) — **human attention
saved without sacrificing quality** — over 5–10 real issues, on both surfaces.

## 1. Preconditions

- M2 complete: `/latveria` works through OpenCode and Antigravity.
- A pilot repository that is small, real and **non-critical** (no production
  secrets, no customer data, backup/branch protection as appropriate).
- The `latveria`, `latveria:needs-info` and `latveria:needs-human` labels exist.
- This repository's engine + plugin are installed for the pilot workspace.

## 2. Pilot slate (5–10 issues)

Choose issues across classes so routing is exercised:

| # | Class | Expected risk | Example |
| :--- | :--- | :--- | :--- |
| 1–2 | Docs/typo | low | fix a README section |
| 3–4 | Small bug | low–medium | off-by-one in a helper |
| 5–6 | Feature | medium | add a small option or endpoint |
| 7 | UI change | medium (ui) | button state on a page |
| 8 | Security-adjacent | high (security) | input validation on one route |

Rules: one PR-sized outcome each; no issue that needs secrets or deploys;
each issue must be worth doing anyway (no throwaway work).

## 3. Pre-registration (before starting each issue)

Record in `plan/pilot/human-log.csv`:

- `job_id` (filled after `job.py create`), `issue`, `surface` (`opencode` or `antigravity`)
- `pre_estimate_min` — how long the same change would take done manually
- expected risk class (in `notes`)

Never edit the pre-registration after the run starts.

## 4. What counts as a human intervention

Count every time a human reads the job and acts (stopwatch starts when they
open it, stops when they hand control back):

- writing feedback to a `needs-human` job
- answering a `needs-info` question
- manually fixing code in the worktree
- approving/escalating a final decision
- retrying, aborting, or killing a run due to a stall

**Not counted:** one-time setup, final PR skim when no decision is needed,
this protocol's own bookkeeping.

## 5. Stop conditions

Stop the job (and label `latveria:needs-human`) when: the work is unsafe or
ambiguous; the same gate failure repeats twice; a protected path must change;
secrets or credentials appear; the human wants out.

## 6. Evidence per job

- the job folder (`job.json`, `round-*/`, `decision.md`, `feedback-*.md`)
- the PR link
- one row in `plan/pilot/human-log.csv` with `human_minutes`, `interventions`,
  `outcome`, `verified`, `interrupted`, `recovered`, `root_cause`, `notes`

## 7. Procedure

1. Label the issue `latveria`; pre-register it in the log.
2. Run `/latveria run <n>` on the chosen surface.
3. Watch only as the stop conditions require; record interventions.
4. When the job stops (merged / needs-human / rejected), fill the log row.
5. After 5–10 jobs: `python plan/pilot/collect.py --out metrics/REPORT.md`,
   update `metrics/BASELINE.md`, write the retrospective.
6. File findings as issues and classify them into Phase 09/10 scope.

## 8. Root-cause classes (for failures)

`spec gap` · `gate flake` · `agent error` · `permission` · `environment` ·
`scope` · `github` · `unknown`

## 9. Metrics

Computed by `collect.py` from job state + the human log:

| Metric | Definition |
| :--- | :--- |
| Human intervention rate | interventions ÷ jobs completed for a run |
| Human minutes per delivered feature | total human minutes ÷ verified deliveries |
| Autonomous completion rate | jobs merged without escalation or feedback ÷ started |
| First-pass gate success rate | round-1 gate PASS ÷ jobs that reached the gate |
| Rework rate after review | jobs with any review CHANGES ÷ reviewed jobs |
| Escalation rate & reasons | escalated jobs ÷ started, grouped by `## Why` |
| Recovery rate | interrupted jobs recovered ÷ interrupted |
| Verified delivery rate | human-verified deliveries ÷ delivered PRs |

`awaiting data` means the collector did not have the human column it needs;
it never guesses values.
