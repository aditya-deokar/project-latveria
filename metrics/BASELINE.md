# Project Latveria — Pilot Metrics Baseline

Status: **pilot complete (2026-12-11)** — 5/5 jobs merged across both surfaces.

- Protocol: [`plan/pilot/PROTOCOL.md`](../plan/pilot/PROTOCOL.md)
- Human log: [`plan/pilot/human-log.csv`](../plan/pilot/human-log.csv)
- Collector: `python plan/pilot/collect.py` for the human-log report
  (`metrics/REPORT.md`); `python latveria/bin/metrics.py` for engine metrics
  (add `--json`, `--noise`, `--out metrics/REPORT.md`)
- Pilot repository: `aditya-deokar/latveria-sandbox-smoke` (private throwaway calculator repo)
- Pilot slate: #1 subtract (Antigravity), #2 README (OpenCode), #3 power (OpenCode), #4 divide (Antigravity), #5 docstrings (OpenCode) — all merged in round 1

## Attention & quality metrics (vision §7)

Every metric has one definition, one source and one owner so a number can
always be traced back to a file.

| Metric | Definition | Source | Owner |
| :--- | :--- | :--- | :--- |
| Human intervention rate | interventions ÷ jobs completed for a run | human log + `events.jsonl` | pilot operator |
| Human minutes per delivered feature | total human minutes ÷ verified deliveries | human log | pilot operator |
| Autonomous completion rate | merged without escalation or feedback ÷ started | `job.json` stage + `events.jsonl` | engine |
| First-pass gate success rate | round-1 gate PASS ÷ jobs reaching the gate | `round-1/checks.md` header | engine |
| Rework rate after review | jobs with review CHANGES ÷ reviewed | `round-N/review-*.md` first line | engine |
| Escalation rate & reasons | escalated ÷ started, grouped by reason | `events.jsonl` + `decision.md` | engine |
| Recovery rate | interrupted jobs recovered ÷ interrupted | `events.jsonl` + `job.py recover` | engine |
| Verified delivery rate | human-verified deliveries ÷ delivered PRs | human log + merge evidence | pilot operator |

Supporting numbers the collector also reports: cost per job
(`job.json` `cost_usd`), wall clock (`started` → `ended`), rounds used
(`round` / `round_limit`), and stage time (`events.jsonl` transitions).

| Metric | Value | Manual baseline |
| :--- | :--- | :--- |
| Human intervention rate | 0.4 (2 nudges ÷ 5 jobs) | — |
| Human minutes per delivered feature | 3.0 (15 human min ÷ 5) | 11.0 avg pre-estimate (55 total) |
| Autonomous completion rate | 1.0 (5/5, no escalation/feedback) | — |
| First-pass gate success rate | 1.0 (5/5) | — |
| Rework rate after review | 0.0 (0/5) | — |
| Escalation rate & reasons | 0.0 — none recorded | — |
| Recovery rate | 1.0 (2/2 interrupted jobs recovered) | — |
| Verified delivery rate | 1.0 (5/5 human-verified) | — |

"Manual baseline" is the pre-registered estimate of doing each issue by hand
(`pre_estimate_min` in the human log), summed.

## Noise calibration (S0)

Why: the swarm experiment showed the same code swinging by ±5.6 points on 81
runs, and a real 3-point gain being rejected four times out of five. Latveria
must not set merge margins from taste.

How:

1. Pick one representative issue and pin one model.
2. Run it at least **3 times** (sandbox repo; dry-run where the model is not
   involved). Because `job.py create` refuses a second job for the same
   issue, either use separate state roots or keep the issue number but give
   the jobs a shared title and group by it.
3. Run `python latveria/bin/metrics.py --noise --json` (add
   `--group-by title` when repeats share a title instead of an issue).
4. Record the gate-pass-rate spread / standard deviation and the cost
   standard deviation below.
5. Use the largest observed spread as the floor for any future
   `min_pass_delta` (S3, the comparative forge; `forge.noise_pass_rate`).

Status: **measured once (2026-12-17)** on the Latveria repository itself: three
runs of the full test suite on the same tree, all passed.

| Case | Runs | Gate rate SD | Cost SD | Date |
| :--- | :--- | :--- | :--- | :--- |
| Latveria's own checks (full suite) | 3 | 0.0 (spread 0.0) | n/a (no cost capture) | 2026-12-17 |

Method: `python latveria/bin/metrics.py --calibrate --runs 3 --checks
"python -m unittest discover -s latveria/tests -p test_*.py" --json`.
The default `bash latveria/checks.sh` cannot run on this Windows host (bash
resolves to a WSL launcher with no distro), so the equivalent unittest argv was
used. The pass rate was 1.0 in every run (spread 0.0, SD 0.0): Latveria's checks
are deterministic, so `forge.noise_pass_rate` is now `0.0`. Model-output noise
still needs the benchmark.

Seconds were `[310.5, 567.4, 569.4]`, median 567.4, SD 148.9. That is large
(the machine was shared during the run) and it is a warning: a 20% speed win
judged from 3 runs is inside the time noise. Use more runs or medians before
trusting the forge's speed rule.

## Per-job evidence

From `metrics/REPORT.md` (collector run 2026-12-11 over the sandbox state
root + `plan/pilot/human-log.csv`):

| Job | Surface | PR | Gate | Review | Human min | Verified |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 001-add-a-subtract-function | antigravity | #6 merged | first-pass PASS | PASS | 3 | yes |
| 002-add-readme-with-usage | opencode | #7 merged | first-pass PASS | PASS | 3 | yes |
| 003-add-a-power-function | opencode | #8 merged | first-pass PASS | PASS | 3 | yes |
| 004-add-a-divide-function | antigravity | #9 merged | first-pass PASS | PASS | 3 | yes |
| 005-add-docstrings-to-add | opencode | #10 merged | first-pass PASS | PASS | 3 | yes |

## S0 decisions

- **Shared data location (provisional, for ADR-0008 in S1):** jobs stay in
  the state root (`.latveria/jobs/`, ADR-0002). Shared data lives beside
  them under the same `.latveria/` directory: the board in
  `.latveria/board/` and swarm campaigns in `.latveria/swarm/<campaign-id>/`.
  A single `data_root(config)` helper in `_lib.py` will resolve this in S1
  (default: the parent of a state root named `jobs`; `LATVERIA_DATA_ROOT`
  as the planned override). No code builds these paths by hand.
- **Metrics are per repo:** each repository's state root carries its own
  numbers; campaigns do not mix across repositories.
- **Swarm campaign metrics** (improvement over baseline, merge precision,
  false negatives, cost per merged improvement, human minutes per
  improvement) are defined in
  [`swarm-docs/07-metrics-and-evaluation.md`](../swarm-docs/07-metrics-and-evaluation.md)
  and will be collected by the same collector once S4 exists.

## Retrospective

Pilot complete 2026-12-11: 5/5 merged, both surfaces, all first-pass gates,
no rework or escalations, human-verified. Total human time ~15 min against a
55-minute manual pre-estimate.

What worked:

- The deterministic engine held every boundary cleanly: no agent edited
  `job.json`, protected paths never changed, every merge went through
  `job.py merge`.
- Cross-surface parity held: the same engine, prompts and verdict files drove
  Antigravity and OpenCode jobs to identical outcomes.
- Fail-safe behavior worked twice: job #1 stopped on the BOM config crash and
  the hook over-block, both fixed and resumed without state corruption.

What consumed attention:

- Two engine defects found live (BOM-tolerant config load; hook guard scope
  and the PreToolUse `decision` protocol) — both fixed with regression tests.
- `agy -p` print mode ends the session while background subagents are still
  running; per-stage `--agent` drives were used instead.
- Headless reviewer needed `--dangerously-skip-permissions` for `read_file`.
- The OpenCode adapter reads prompts only from the workspace `agents/` folder,
  so target repos need that folder copied (or bundled prompts).

Top improvements (filed as issues):

1. Bundle canonical prompts inside the OpenCode plugin package and load them
   from the plugin root (fix published-package completeness).
2. Document/guard the print-mode background-subagent limitation.
3. Document headless permission allow-rules for unattended reviewer runs.
