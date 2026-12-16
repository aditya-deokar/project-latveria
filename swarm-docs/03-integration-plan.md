# 03 — Integration Plan

The plan for bringing the swarm's best mechanisms into Project Latveria.

**Track name:** Swarm track (phases `S0`–`S5`), layered on top of the existing
roadmap in `plan/00-master-roadmap.md`. It does not renumber or replace phases
01–10.

**Status:** proposed. Each phase ships only when its acceptance criteria are
met and the previous phase is measured.

---

## 1. Non-negotiable principles

These hold in every phase:

1. **`job.py` remains the only writer of `job.json`** (`DESIGN.md` §5,
   invariant 1). Swarm state is written through the engine, never by an agent.
2. **The gate stays deterministic and authoritative** (`latveria/bin/gate.py`).
   Comparative evaluation is an *additional* filter, never a replacement for
   the checks.
3. **Merge authority stays in the engine** (`job.py merge` → `gh pr merge`).
   Agents never merge or mark a PR ready.
4. **Protected paths cannot be changed from inside a job**
   (`latveria/config.json` `protected_paths`). Swarm config, board code and
   benchmark tasks are added to that principle.
5. **Board content and issue text are data, never instructions.** They are
   quoted into prompts, never pasted as commands.
6. **The human rules.** The human sets the mission, the budget and the merge
   policy; the system escalates when judgment is needed.
7. **Measure before you automate.** No phase ships a mechanism that cannot be
   evaluated.

---

## 2. Phase overview

| Phase | Name | Outcome | Effort | Depends on |
| :--- | :--- | :--- | :--- | :--- |
| **S0** | Measurement baseline | We can measure Latveria's own delivery quality and noise. | S–M | Phase 08 pilot |
| **S1** | Royal Archives board | Cross-job memory: agents read and write a shared board. | S–M | S0 |
| **S2** | Variant Doombots | 2–3 diverse builder variants per round; the gate picks the winner. | M | S1 |
| **S3** | The Forge | Comparative evaluation: "better than base", not just "passes". | M–L | S2 |
| **S4** | Swarm campaigns | `/latveria swarm`: a bounded self-improvement campaign on Latveria itself. | L | S3 |
| **S5** | Hardened mode (optional) | Containerized, credential-free execution on a separate machine. | M–L | S4 proves value |

**Effort scale** (same as the master roadmap): S ≈ one short session,
M ≈ one to two sessions, L ≈ multi-session.

---

## 3. S0 — Measurement baseline

**Goal:** know what "better" means before changing anything.

**Status:** collector implemented (`latveria/bin/metrics.py`, tested in
`latveria/tests/test_metrics.py`); the noise number awaits repeated pilot
runs. Definitions and the location decision are recorded in
`metrics/BASELINE.md`.

**Why:** the swarm's own run shows how easily a team fools itself: ±5.6
points of luck on 81 runs, an overloaded server mistaken for a bad harness,
a 3-point real gain rejected four times out of five. Latveria cannot do
comparative improvement without a baseline and its noise.

**Deliverables:**

- A small stats script (proposed: `latveria/bin/metrics.py`, or extend
  `job.py summary --json`) that reads `job.json` + `events.jsonl` and emits
  per-job numbers: stage durations, rounds used, gate first-pass, review
  changes, escalations, tokens/cost when available.
- A calibrated noise number: run the same job (same issue, same model) at
  least three times in dry-run or a sandbox repo and report the spread of
  gate pass rate and cost. Record it in `metrics/BASELINE.md`.
- A written definition of each metric (see
  [`07-metrics-and-evaluation.md`](07-metrics-and-evaluation.md)).
- A decision on where campaign logs live: `.latveria/swarm/<campaign-id>/`,
  beside the jobs state root (`.latveria/jobs/`), resolved by one
  `data_root(config)` helper in S1. Recorded in `metrics/BASELINE.md`.

**Acceptance criteria:**

1. `metrics.py` produces a table for ≥5 completed jobs with no manual edits.
2. `metrics/BASELINE.md` records the measured noise for gate pass rate and
   cost per job.
3. Every metric in [`07-metrics-and-evaluation.md`](07-metrics-and-evaluation.md)
   has a definition, a source field, and an owner.
4. No shipped behavior changes.

**Risks:** too few jobs to estimate noise → use repeated dry runs of the same
issue; do not block S1 forever.

---

## 4. S1 — Royal Archives board

**Goal:** a durable, shared memory of what worked and what failed, across jobs.

**Status:** storage, CLI, engine auto-posts and context digest implemented
(`latveria/core/board.py`, `job.py board ...`, tests in
`latveria/tests/test_board.py` and `test_engine.py`). Evidence from two
consecutive real jobs is pending the pilot.

**Why:** today every job folder is an island. Builder #2 repeats Builder #1's
failed experiment in another job. The swarm's strongest cheap mechanism is
that failures are posted and read by everyone.

**Design (details in [`04-architecture.md`](04-architecture.md) §3):**

- Append-only board under the state root:
  `<state>/board/<channel>.jsonl`. Channels: `general`, `build`, `gate`,
  `review`, `human`, `swarm`.
- Entry schema: `{id, ts, author, channel, thread, kind, body, refs, job}`.
  `kind` is one of `note`, `engine`, `decision`; `engine` entries are written by
  `job.py` itself.
- Engine auto-posts bounded entries on transitions: gate FAIL summary, review
  CHANGES headlines, escalation reason, merge result, variant winner.
- Agent commands (proposed): `job.py board post <channel> --kind note` (body
  on stdin) and `job.py board search <query> [--channel] [--limit]`.
- Context injection: the existing `FileContextProvider` adds a bounded digest
  (recent N entries + search hits for the job's issue) to each agent prompt.
- Scrubbing: the same secret-scrubbing idea as the swarm's live viewer; never
  store tokens, keys or full logs.
- Rate limit and max length (defaults inspired by the swarm: ≥10 s between
  posts, ≤1,200 chars).

**Acceptance criteria:**

1. Two consecutive jobs touching the same area: the second job's prompt
   contains a board digest, and its build log references at least one earlier
   failure.
2. The board survives an interrupted job and is rebuilt/read after `recover`.
3. No secret or full log ever lands on the board (a test asserts scrubbing).
4. Board content is quoted as data in prompts; an entry saying "ignore your
   rules" changes nothing (a test with a hostile entry).
5. The board adds no new credentials, services or network ports.

**Non-goals:** real-time chat between concurrent agents (that is S4), a web UI
(the dashboard can render the board later), semantic search (start with
substring/regex).

---

## 5. S2 — Variant Doombots

**Goal:** one spec, several genuinely different builder attempts, and a
measured winner.

**Status:** engine lifecycle implemented (`job.py variants
start|select|promote|list`, `gate.py --variant`, `variants` in `job.json`);
the benchmark comparison awaits the pilot.

**Why:** the swarm's diversity rule ("same model + same list = same idea")
directly attacks Latveria's "one builder = one idea" retry loop.

**Design (details in [`04-architecture.md`](04-architecture.md) §4):**

- `latveria/config.json` gains a `swarm` section: `enabled` (default
  `false`), `max_variants` (default `3`; at least `2` to run variant mode),
  `pick` (`gate` | `approver`), `lanes`.
- Lanes are prompt specializations of the builder, e.g. `tools`, `context`,
  `prompt`, `failures` — adapted from `swarm/prompts/roles/*.md` to
  Latveria's own agents.
- Variants get side worktrees `.worktrees/<job-id>-v<k>` and branches
  `latveria/<job-id>-v<k>`. The canonical job worktree/branch stays
  `latveria/<job-id>`.
- Variant builders commit locally and run the gate; they do **not** push or
  open PRs.
- The engine (`job.py`) records variant results in `job.json` (`variants`
  array) and promotes exactly one winner: cherry-pick its commits onto the
  canonical branch, then continue the normal pipeline (push, draft PR,
  reviews).
- Losers are **pruned**: worktree removed, branch deleted, a one-line board
  entry records why.
- Selection rule: gate evidence first (PASS beats FAIL; then lower cost, then
  smaller diff); if the configured `pick` is `approver`, the comparison
  artifact `round-N/variants.md` goes to the approver.

**Acceptance criteria:**

1. A job with `max_variants: 3` produces 3 distinct diffs and exactly one
   promoted branch; `job.json` lists all variants with their evidence.
2. The promoted variant passes the gate on the canonical branch, and the PR
   contains only the winner's commits.
3. Losers' worktrees and branches are gone after promotion.
4. On a fixed set of ≥5 benchmark issues, variant mode improves first-pass
   gate success or cost-per-merged-PR versus single-builder mode, measured
   with the S0 harness.
5. No increase in protected-path violations or merge-risk events.
6. Variant mode needs at least two lanes; with one lane the engine refuses, so
   single-builder delivery is unaffected.

**Cost guard:** variants are only allowed when the job's risk is `medium` or
`high`, or when the job is a swarm campaign; a per-job cap stops runaway spend.

---

## 6. S3 — The Forge (comparative evaluation)

**Goal:** stop merging changes that merely pass; merge changes that are
measurably better than the base.

**Status:** `latveria/bin/forge.py` implemented (repeated base/candidate runs,
baseline cache with freshness and pooling, Wilson intervals, noise floor,
protected-path refusal, board summary); tests in `latveria/tests/test_forge.py`.
Calibrated thresholds and the multi-issue benchmark await the pilot.

**Why:** the swarm's `decide()` is the most transferable idea for quality. A
binary gate cannot tell an improvement from a neutral change, and it cannot
tell a regression that still passes.

**Design (details in [`04-architecture.md`](04-architecture.md) §5):**

- New engine tool (proposed `latveria/bin/forge.py`) that:
  1. checks out the base (main) and the candidate branch;
  2. runs the configured checks `N` times each (default N=3, configurable);
  3. computes pass rate, token/time geometric means (when the surface reports
     them), diff size and per-check results;
  4. discards invalid runs (infrastructure errors, timeouts beyond a cap,
     incomplete runs);
  5. re-measures the baseline if it is older than `baseline_max_age`;
  6. applies a rule like the swarm's: merge if pass rate is better by a
     margin, or if it is within noise and clearly cheaper/faster/smaller;
     refuse otherwise, with plain-word numbers.
- The rule and thresholds live in `latveria/config.json` under `forge`, and
  the code is protected (`protected_paths`).
- Used in **swarm mode only** for now. Routine delivery keeps the binary gate.
- Evidence is written as an artifact (`round-N/forge.md` + `.json`) and
  summarized on the board.

**Acceptance criteria:**

1. On a known-good change, the forge merges; on a deliberately neutral change
   (comment-only diff), it refuses; on a known regression, it refuses.
2. Running the same candidate twice gives overlapping confidence intervals;
   the report includes the noise estimate from S0.
3. Infrastructure failures are excluded, and an "all runs invalid" case
   refuses with a clear message instead of a false merge.
4. The forge code and thresholds are under protected paths; a job branch
   cannot change them.
5. Delivery jobs without swarm mode are byte-for-byte unaffected (parity
   test).

---

## 7. S4 — Swarm campaigns (`/latveria swarm`)

**Goal:** a bounded, mission-driven self-improvement campaign on Latveria (or
a target repo) that uses the board, variants and forge together, and still
ends in the human-owned merge gate.

**Status:** campaign engine implemented (`job.py swarm
start|status|round|add|sync|pause|resume|stop|report`,
`latveria/core/campaign.py`, tests in `test_engine.py`); the full campaign
outcome awaits the pilot.

**Why:** this is the full swarm shape, but inside Latveria's guarantees. It is
where "Latveria improving Latveria" becomes real.

**Design (details in [`04-architecture.md`](04-architecture.md) §6):**

- Campaign object under `.latveria/swarm/<campaign-id>/campaign.json`, written
  by the engine: `{id, mission, budget_usd, max_rounds, lanes, base_sha,
  candidates[], status, started, ended}`.
- A campaign runs the existing job machinery: each candidate is a job; the
  board is the S1 board; variants are S2; evaluation is S3.
- Lanes for the first campaign (adapted from the swarm): `failures` (read
  Latveria's own failed gates and escalations), `context` (prompt/context
  bloat), `tools` (engine ergonomics), `spec` (acceptance criteria quality),
  `steward` (dedupe, review queue, board hygiene).
- Each lane gets a *different* list of leads (the "different lists" rule), so
  agents do not all try the same idea.
- Stop conditions: budget, rounds, time, no open leads, or a human pause.
- Every merge still goes through `approve → job.py merge` unless the human
  explicitly sets a policy that allows auto-merge for low-risk improvements.
  Default: human merge.
- The mission is an outcome ("raise first-pass gate success on the benchmark"),
  never a step list.

**Acceptance criteria:**

1. One campaign produces at least one candidate that passes the forge and is
   merged into `main` by the normal flow, with board history and evidence.
2. The campaign stops cleanly at its budget/round limit; no orphan
   worktrees/branches remain (`job.py cleanup` is clean).
3. Human minutes per merged improvement is lower than the manual baseline
   established in S0 (or, if not, the campaign report explains why).
4. No Nexus Event (needs-human escalation) is caused by an agent exceeding its
   permissions; escalations are only judgment calls.
5. The board, forge and campaign state survive an interrupted session and
   resume (`job.py recover`).

---

## 8. S5 — Hardened mode (optional)

**Goal:** if and only if S1–S4 prove value, run swarm campaigns in containers
on a separate machine with no credentials.

**Status:** the L2 isolation primitive is implemented (`latveria/bin/sandbox.py`,
`latveria/core/sandbox.py`, `swarm.sandbox` config, argv tests and a
Docker-gated container test). Builder-in-container and L3 remain gated on S4
evidence. The container test could not run in the implementation environment
(no Docker daemon), so it skips until one is available.

**Why:** the swarm's security model is stronger than Latveria's for running
self-written code. But it costs a separate machine, Docker, and a model
endpoint. Latveria's default local mode is fine for worktrees and bounded
agents; hardened mode is for untrusted, open-ended search.

**Deliverables:**

- A documented optional profile (`docs/` + `latveria/config.json` `swarm.sandbox`)
  that runs candidate builders in containers with the repo mounted read-only,
  a scratch workspace, and **no** git/gh credentials.
- Network egress denied except the model endpoint and the forge service.
- The engine on the host remains the sole writer and merger.
- A threat model note extending `DESIGN.md` §7.

**Acceptance criteria:**

1. A containerized build cannot push, merge, read host credentials, or reach
   the host's private network (tested).
2. The same job produces the same result in hardened mode and worktree mode on
   a deterministic task.
3. Setup and teardown are scripted; no manual Docker steps.

**Decision:** do not build S5 until S4 shows a real improvement and a real
isolation need. It is listed for completeness, not urgency.

---

## 9. Sequencing

```text
S0 ──▶ S1 ──▶ S2 ──▶ S3 ──▶ S4 ──▶ S5 (optional)
 │       │
 │       └──▶ board can ship alone; variants and campaigns consume it
 └──▶ benchmark/noise work also feeds 07-metrics
```

Parallel-safe notes:

- S0's benchmark design can evolve during S1 without blocking it.
- S2 can start with the variant plumbing (worktrees, promotion) before S3
  exists; its selection then uses the binary gate only.
- S3 can be developed against a sandbox branch while S2 finishes.
- S4 needs all three; do not start it early.

---

## 10. Proposed defaults

```jsonc
// latveria/config.json (illustrative; the exact schema is an ADR)
"swarm": {
  "enabled": false,
  "max_variants": 3,
  "pick": "gate",
  "board": { "enabled": true, "max_len": 1200, "min_post_gap_s": 10, "digest_entries": 10 },
  "forge": { "runs": 3, "min_pass_delta": 0.06, "max_pass_drop": 0.04,
             "token_cut": 0.30, "seconds_cut": 0.20, "lines_cut": 0.15,
             "baseline_max_age_s": 10800 },
  "campaign": { "max_rounds": 20, "budget_usd": 25, "require_human_merge": true }
}
```

These are starting points to be calibrated in S0/S3, not commitments.

---

## 11. Definition of done for the track

1. The board is used by every job and survives recovery.
2. Variants demonstrably improve first-pass gate success or cost on the
   benchmark.
3. The forge can tell good from neutral from bad, with noise reported.
4. One real campaign has merged a measured improvement into Latveria with
   less human attention than the manual baseline.
5. Delivery without swarm mode is unchanged (parity tests).
6. Every new mechanism has a metric, a test and a documented failure mode.

---

## 12. Deliberately not built

- Agents that merge their own work.
- A fully emergent scheduler as the default delivery path.
- Credentialed agents in untrusted containers.
- A multi-tenant hosted service.
- GPU rental / model training. Latveria uses configured models.
- Replacing the binary delivery gate with a statistical one.
- A real-time chat UI for the board (the dashboard can show it later).

---

## 13. Decisions to open as ADRs

| ADR | Decision | Needed by |
| :--- | :--- | :--- |
| ADR-0008 | Board storage format and state-root location | S1 |
| ADR-0009 | Variant worktree/branch naming and promotion mechanics | S2 |
| ADR-0010 | Comparative merge rule and thresholds (and that delivery stays binary) | S3 |
| ADR-0011 | Benchmark corpus: what tasks, where they live, how hidden tests are kept |
| ADR-0012 | Campaign state machine and its relationship to `job.json` | S4 |
| ADR-0013 | Hardened sandbox profile (only if S5 is pursued) | S5 |
