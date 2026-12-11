# Sandbox smoke run — 2026-12-11

**What this is:** a single end-to-end smoke run of the swarm track in an
isolated sandbox repository, on Windows, through OpenCode, with
**Muse Ember 1.1 Free** (`opencode/muse-ember-1.1-free`) as the agent model.

**What this is not:** a benchmark. N=2 tasks, one model, one run each, and a
tiny synthetic repository. The numbers below show that the machinery works
with a real model; they do not estimate Latveria's quality. A real benchmark
needs a task corpus with hidden tests and several runs per task
([`swarm-docs/07-metrics-and-evaluation.md`](../swarm-docs/07-metrics-and-evaluation.md)).

## Setup

- Sandbox: a copy of the engine plus a 10-line `stats.py` and its tests,
  `git`-initialized, with the real gate, forge, variants, campaigns and board.
- Job 001: `average([])` crashed. The builder work was played by the
  orchestrator (deterministic), then the variant machinery ran for real:
  2 lanes (one fixed the bug, one only added a comment), both gated,
  v1 selected and promoted, base-vs-candidate forge MERGE
  (candidate 3/3 vs base 0/3), merged.
- Job 002: `Add median() with tests`. The builder was the **Muse Ember 1.1
  subagent** (`latveria-builder`), with the gate as the judge. The review and
  approval artifacts were written by the orchestrator, not by a model.

## Results

| Job | Model-driven step | Rounds | First gate | Reviews | Cost | Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001-average-crashes-on-an | none (deterministic) | 1 | PASS | 1 PASS | $0.20 | merged |
| 002-add-median-with-tests | builder (Muse Ember 1.1) | 1 | PASS | 1 PASS | $0.16 | merged |

Muse Ember's build, verified independently by re-running the gate:

- `median([]) = 0`, `median([3, 1, 2]) = 2`, `median([1, 3, 2, 4]) = 2.5`.
- 3 new unit tests; 5/5 tests pass.
- Gate re-run by the orchestrator: `GATE: PASS`.
- First-pass gate success: 1/1 model-built job, no rework, no escalation.

Campaign `c-001`: 2 candidates merged, $0.36 spent of $25.00, report written.
Board: engine entries for variant selection/promotion, forge verdict and gate
verdicts.

## What it shows

- The full track runs end to end: board → variants → gate → forge → merge →
  campaign → metrics → report.
- Muse Ember 1.1 can act as a Latveria Doombot and produce a correct,
  gate-passing change on a small task in one round.

## What it does not show

- Anything statistical about quality, cost or model comparison.
- Behavior on real repositories, real GitHub issues, or multi-round failures.
- That the reviewer/approver stages work with a model (they were not
  model-driven here).

## Reproduce

The sandbox lived under the session temp directory and is disposable. A
repeatable version is the future benchmark corpus from S4; meanwhile the
engine tests (`python -m unittest discover -s latveria/tests`) cover the same
machinery deterministically.
