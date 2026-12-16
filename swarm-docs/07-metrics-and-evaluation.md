# 07 — Metrics and Evaluation

How we know whether any of this works. Two scoreboards: one for **delivery**
(does Latveria deliver well?) and one for **self-improvement** (is the swarm
making Latveria better?).

> Status (2026-12-17): the definitions, `metrics.py` and the benchmark tool in
> `bench.py` exist. The hidden exam is not yet wired into the forge, and the only
> measured noise is the check-noise calibration in `metrics/BASELINE.md`. The
> protocol below is the target, not a claim that it all runs.

The guiding rule is the vision's: *measure attention saved, not autonomy
claimed* (`PROJECT_LATVERIA_VISION.md` §7).

---

## 1. Scoreboard A — Delivery metrics (per job)

These already exist in the vision; S0 makes them machine-readable from
`job.json` + `events.jsonl`.

| Metric | Definition | Source |
| :--- | :--- | :--- |
| Human intervention rate | Escalations + human-written feedback per completed job | `job.json` stage history, `feedback-*` |
| Human minutes per delivered feature | Time the human spends on a job (feedback, decisions, reviews) | event log timestamps (approximate) |
| Autonomous completion rate | Jobs reaching `merged` without `needs-human` | `job.json` |
| First-pass gate success | Round-1 gate PASS / jobs with a gate | `round-1/checks.md` |
| Rework rate | Rounds used > 1 / jobs | `job.json` `round` |
| Escalation rate and reasons | `needs-human` / jobs, grouped by cause | `decision.md` |
| Recovery rate | Interrupted jobs that resumed vs were abandoned | `events.jsonl`, `recover` |
| Verified delivery rate | Merged PRs whose final gate PASS matched the merged commit | `merge-checks.md` |

**Noise:** run at least three repeated jobs (same issue, same model) in a
sandbox before trusting any delta. Record the spread in `metrics/BASELINE.md`.

---

## 2. Scoreboard B — Swarm metrics (per campaign)

| Metric | Definition | Why it matters |
| :--- | :--- | :--- |
| **Measured improvement** | Candidate pass rate − base pass rate on the benchmark, with attempts and uncertainty | The only thing that counts |
| **Held-out improvement** | Same, on hidden tasks the agents never saw | Stops overfitting |
| **Merge precision** | Merged candidates that remain better on a later re-check / merged | Were the merges real? |
| **False-negative rate** | Truly better changes that the forge refused | The swarm's #25 problem |
| **Measurement noise** | SD of pass rate for the same code across runs | Sets the minimum detectable effect |
| **Cost per merged improvement** | Campaign spend / merged improvements | Economic sanity |
| **Wall clock per improvement** | Campaign duration / merged improvements | Speed |
| **Human minutes per improvement** | Human time on the campaign / merged improvements | The principle |
| **Board signal ratio** | Merged PRs / board posts | Detects chatter without output |
| **Duplicate-work rate** | Variants or lanes repeating the same lead / leads | Measures the "different lists" rule |
| **Prune rate** | Variants pruned / variants run | Healthy if high, alarming if all |

---

## 3. The benchmark

Self-improvement needs a stable, held-out measure of Latveria's own quality.
Design:

- **Corpus:** a small proving-ground repository plus a handful of replayed
  real issues. Each task has an issue text, a starting commit and hidden
  tests.
- **Practice set:** visible to the campaign agents (they may read the issue
  and run the public tests). Used for search.
- **Hidden set:** never mounted into a candidate worktree; run only by the
  forge from the main checkout. Used for the number that counts.
- **Split:** stratified by difficulty (small/medium/large), fixed seed,
  versioned (`bench/split.json` with a hash).
- **Per-task limits:** agent time cap, attempts cap, token cap.
- **Rotation:** retire tasks that leak (agents memorized the answer) and add
  new ones periodically, so the benchmark stays an exam, not a memory test.
- **Ownership:** benchmark tasks and their tests are protected paths; agents
  cannot edit them.

The swarm's split (`tasks/make_split.py`, 39 practice / 27 hidden) is the
reference pattern, not the content.

---

## 4. Statistics without fooling ourselves

The swarm's hard lesson: on 81 runs, the same code swings ±5.6 points. A
3-point real gain was rejected four times out of five.

Rules:

1. **Always report attempts.** "70%" with 3 runs is not "70%" with 117.
2. **Use the right noise model.** For a pass rate over `n` Bernoulli runs,
   the standard error is `sqrt(p(1−p)/n)`. A 6-point margin on 117 runs is
   roughly one standard error. Do not treat a one-SE difference as proof.
3. **Set the minimum detectable effect from S0's noise**, not from taste.
4. **Repeat before believing.** The same candidate measured twice should
   overlap; if it does not, the measurement is too noisy to decide.
5. **Geometric means for cost.** One runaway run should not decide a merge.
6. **Discard invalid runs, but cap the discards.** If more than ~25% of runs
   are invalid, the check itself is broken; retry or refuse, never merge.
7. **Fresh baseline or no comparison.** Re-measure base when stale or moved.
8. **Never compare runs taken under different server load.** Run base and
   candidate at the same time when possible (the swarm's final-exam trick).
9. **Report uncertainty in artifacts, not just verdicts.** `forge.md` shows
   the numbers, the attempts and the noise.

---

## 5. Anti-overfitting protocol

```text
agents see:     practice tasks, public tests, board history
agents never:   hidden tasks, hidden test files, hidden results mid-campaign
forge sees:     everything (from the main checkout)
human sees:     campaign report + hidden results after the campaign
```

- The gate scans candidate code for practice task names.
- Hidden results are written to a record file but not shown to the steward
  during the campaign.
- A change that only helps practice shows up as no gain on hidden; it is
  reported as such and not celebrated.
- Campaign reports always include both numbers, side by side.

---

## 6. Reporting template

Every campaign ends with `report.md`:

```markdown
# Campaign <id> — report

## Mission
<one paragraph, quoted from mission.md>

## What ran
- Rounds: 12 of 20 · Variants: 21 · PRs opened: 6 · Merged: 2 · Pruned: 19
- Spend: $18.40 · Wall clock: 5h 12m · Human minutes: 24

## Measured results
| Candidate | Practice | Hidden | Tokens | Time | Lines | Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| baseline | 61% (n=117) | 55% (n=81) | x1.00 | x1.00 | 1200 | — |
| #12 | 67% (n=117) | 58% (n=81) | x0.96 | x0.98 | 1192 | merged |
| #15 | 64% (n=117) | 56% (n=81) | x0.89 | x1.02 | 1180 | refused (one run short) |

## What we learned
- <the kinds of failure the lanes diagnosed>
- <what was tried and refuted, so nobody repeats it>

## What needs a human
- <Nexus Events, open questions, budget asks>
```

---

## 7. Baselines to collect in S0

Put these in `metrics/BASELINE.md`:

- Gate first-pass rate over ≥5 jobs.
- Mean rounds per merged job.
- Mean wall clock and (when available) tokens per job.
- Escalation rate and top three reasons.
- Measurement noise: pass-rate SD and cost SD for repeated identical jobs.

Without these, every later claim ("variants are better") is unfalsifiable.
