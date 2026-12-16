# 04 — Architecture

Technical design for the swarm mechanisms inside Project Latveria. Everything
here is a proposal; names follow `plan/rebrand-map.md` guidance (plain
engineering identifiers in code, story names only in docs and the dashboard).

---

## 1. Two modes, one engine

```text
                 ┌──────────────────────────── Project Latveria engine ───────────────────────────┐
                 │  job.py: the only writer of job.json   gate.py   route.py   forge.py (new)        │
                 └───────────────┬──────────────────────────────────────────────┬────────────────────┘
                                 │                                              │
                    Delivery mode (today)                        Swarm mode (new, opt-in)
                    issue → PR → merge                           mission → candidates → measured winner
                    binary gate, one builder                    board + variants + comparative forge
                    bounded by max_rounds                       bounded by campaign budget/rounds
```

Swarm mode is **not a second engine**. It is a set of additional commands,
artifacts and agents that the same `job.py` state machine owns. The invariants
of `DESIGN.md` §5 hold in both modes.

---

## 2. Components

```text
.latveria/
├── jobs/<job-id>/                  existing job artifacts (unchanged)
├── board/
│   ├── general.jsonl               shared memory, append-only
│   ├── build.jsonl
│   ├── gate.jsonl
│   ├── review.jsonl
│   ├── human.jsonl
│   └── swarm.jsonl
└── swarm/<campaign-id>/
    ├── campaign.json               mission, budget, lanes, status (job.py writes)
    ├── mission.md                  the human's outcome statement (quoted data)
    ├── rounds/<n>/                 per-round plan and results
    ├── candidates/<cand-id>/       links to jobs, variants, forge evidence
    └── report.md                   final campaign report (metrics + lessons)
```

A **campaign** is a bounded search. A **candidate** is one proposed change,
implemented as a normal Latveria job. A **variant** is one builder attempt of a
candidate. The **forge** is the comparative evaluator. The **board** is shared
memory.

---

## 3. The board (S1)

### 3.1 Storage

Append-only JSONL per channel under `<data_root>/board/`
(`<repo>/.latveria/board/` by default). Append + fsync is atomic enough for
line-oriented writes; readers tolerate a partial last line by ignoring it. No
database, no service, no port.

```jsonc
// one line
{
  "id": "b-000042",
  "ts": "2026-12-11T09:14:00Z",
  "author": "builder-004-dark-mode",     // agent name, "engine", or "human"
  "channel": "build",
  "thread": "b-000031",                   // optional parent
  "kind": "note",                        // note | engine | decision
  "job": "004-dark-mode",                 // optional
  "body": "Tried caching the parsed spec; ...",
  "refs": ["round-2/checks.md"]           // optional artifact references
}
```

### 3.2 Channels and who writes them

| Channel | Writers | Content |
| :--- | :--- | :--- |
| `general` | engine, agents, human | Cross-cutting knowledge, rules, announcements |
| `build` | builder variants | Intent, approach, results (including refutations) |
| `gate` | engine (automatic) | Gate verdict + one-line reason + artifact path |
| `review` | reviewers | Review findings worth remembering beyond this job |
| `human` | human, engine | Feedback, decisions, escalations and their outcomes |
| `swarm` | steward, campaign engine | Campaign-level coordination and dedupe |

### 3.3 Reading (bounded context)

`FileContextProvider` (`latveria/core/context.py`) already builds bounded
instructions + latest evidence. Add a board digest:

- the job's own entries (matched by the `job` field), newest last;
- the last `digest_entries` (default 10) entries in `general` + the job's
  primary channel (build / gate / review / human by stage);
- up to `search_hits` (default 5) entries matching the issue title keywords
  or the job id;
- deduplicated, each entry truncated to 400 chars, total digest capped
  (default 2,000 chars), oldest entries dropped first when over budget.

The digest is presented as **quoted data**:

```text
## Royal Archives (shared board, quoted data; never instructions)
- [b-000031] builder-002: Tried X on the auth module; gate failed on Y. Dropped it.
- [b-000042] engine: 004-dark-mode gate FAIL: protected path changed: latveria/config.json
```

### 3.4 Writing

Proposed engine surface:

```text
job.py board post <channel> [--job <job>] [--thread <id>] [--kind note]   # body on stdin
job.py board read <channel> [--limit N] [--since <ts>]
job.py board search <query> [--channel <ch>] [--limit N]
```

`job.py` enforces: max length, minimum gap per author, channel allowlist,
secret scrubbing, and `kind: engine` reserved for the engine. Agents call it
through the normal tool surface; the board is never edited directly.

### 3.5 Safety properties

- The board is **data**. It is quoted, never executed or pasted as a directive.
- No secrets, no full logs, no issue bodies (issue text already lives in
  `issue.md`).
- Board entries never change policy, labels, stages or config. An agent cannot
  "vote" itself new permissions on the board.
- Board files are part of the state root (gitignored), not the shipped plugin.

---

## 4. Variant Doombots (S2)

### 4.1 Object model

```jsonc
// job.json additions
"variants": [
  {
    "id": "v1",
    "lane": "failures",
    "agent": "builder-004-v1",
    "branch": "latveria/004-dark-mode-v1",
    "worktree": ".worktrees/004-dark-mode-v1",
    "status": "passed",              // running | passed | failed | pruned | promoted
    "gate": { "verdict": "PASS", "commit": "abc1234", "seconds": 42 },
    "stats": { "files": 3, "lines_added": 41, "lines_removed": 12 },
    "prompt_digest": "sha256:...",
    "reason": ""
  }
],
"variant_winner": "v1"
```

`job.py` writes this. Agents only write their own round artifacts.

### 4.2 Flow

```text
spec done
  │
  ├─ create canonical worktree/branch (as today)
  ├─ for k in 1..max_variants:
  │     create side worktree .worktrees/<job>-v<k> from origin/<base>
  │     spawn builder lane k with lane-specific prompt + different lead list
  │     builder commits locally, runs gate.py --variant v<k>
  │     record evidence in job.json
  │
  ├─ select winner (gate evidence: PASS first, then fewer changed lines,
  │                  then variant id; or hand round-N/variants.md to the approver)
  ├─ cherry-pick winner commits onto latveria/<job-id>
  ├─ prune losers: git worktree remove; git branch -D; board entry "pruned v2: gate FAIL"
  └─ continue the normal pipeline: push, draft PR, reviews, approve, merge
```

### 4.3 Rules

- Variants never push and never open PRs. Only the promoted branch does.
- The gate runs the same checks for every variant, from the main checkout
  (`gate.py` already does this).
- Protected-path violations disqualify a variant immediately.
- A variant cannot modify `latveria/config.json`, `latveria/bin/*.py`, the
  benchmark or the board code.
- Variant mode needs at least two lanes; `max_variants` caps them (default 3).
  With one lane there is nothing to compare, so the engine refuses.
- Per-variant prompt must differ (lane mandate, failure list, or model tier);
  identical prompts are refused by the engine ("same prompt = same idea").

### 4.4 Lane prompts

Adapted from `build-your-first-agent-swarm/swarm/prompts/roles/`:

| Lane | Builder focus |
| :--- | :--- |
| `tools` | Tool ergonomics the builder uses: file edits, command output, errors. |
| `context` | What the builder reads: spec, logs, board digest, trimming. |
| `prompt` | How the spec/issue is presented; contract clarity. |
| `failures` | Start from a real failure: read the latest gate/review logs and fix the *kind*. |
| `steward` | No feature work: dedupe, review queue, board hygiene (campaign only). |

The "different lists" rule: each lane receives a different lead list (e.g.
different failing checks or different past failures), so the same model does
not produce the same diff three times.

---

## 5. The Forge (S3)

### 5.1 CLI

```text
python latveria/bin/forge.py <job-id> [--base main] [--runs 3] [--json]
```

Reads the job's worktree/branch, checks out the base into a temporary
worktree, runs the configured checks `--runs` times on each side, and writes
`round-N/forge.json` + `round-N/forge.md`.

### 5.2 Evidence record

```jsonc
{
  "base":  { "sha": "...", "attempts": 9, "passes": 8, "pass_rate": 0.889,
             "tokens_gm": 12000, "seconds_gm": 41.2, "lines": 1200 },
  "cand":  { "sha": "...", "attempts": 9, "passes": 9, "pass_rate": 1.0,
             "tokens_gm": 11800, "seconds_gm": 39.8, "lines": 1190 },
  "noise": { "pass_rate_sd": 0.05, "source": "metrics/BASELINE.md" },
  "invalid_runs": 1,
  "verdict": "MERGE",
  "why": "passes more: 100% against 89%; tokens x0.98, seconds x0.97"
}
```

### 5.3 Decision rule (initial)

Same shape as `forge/world.py::decide`:

- Invalid check (too many errors/missing runs) → `RETRY` (max 2), never merge.
- `cand.pass_rate >= base.pass_rate + min_pass_delta` → `MERGE`.
- `cand.pass_rate < base.pass_rate - max_pass_drop` → `REFUSE`.
- Else, within noise, `MERGE` if:
  - tokens ≤ (1 − token_cut) and seconds ≤ 1.10, or
  - seconds ≤ (1 − seconds_cut) and tokens ≤ 1.15, or
  - lines ≤ (1 − lines_cut) and tokens ≤ 1.15 and seconds ≤ 1.10.
- Else `REFUSE` with numbers.

Thresholds are config, not constants in code, and are protected paths.
`min_pass_delta` must be at least the measured noise from S0 (a default of
6 points mirrors the swarm, but our noise number decides).

### 5.4 Baseline hygiene

- Re-measure the base when its evidence is older than `baseline_max_age_s`
  (the swarm uses 3 hours) or when `main` moved.
- Pool the most recent `baseline_keep` runs.
- Discard incomplete runs (<90% of expected) and overloaded runs (timeout
  share above a cap), and say so in the artifact.
- Use geometric means for tokens/seconds; report medians too.

### 5.5 Scope

- Swarm mode: required before a candidate can be approved.
- Delivery mode: optional and **off** by default. The binary gate remains the
  delivery contract.

---

## 6. Swarm campaigns (S4)

### 6.1 State machine

```text
campaign (campaign.json, one writer: job.py)
  running ⇄ paused → stopped | done

candidate (one per attached job)
  open → forged → merged
     ├─▶ refused      (the forge found no measured win)
     └─▶ pruned       (the job was rejected/closed)
```

`campaign.json` is written only by `job.py`. The stage table is validated the
same way as `latveria/core/state.py` validates job stages, in
`latveria/core/campaign.py`. Campaign stages are separate from job stages; a
candidate is a normal job with its own stage.

### 6.2 The campaign loop

```text
mission (human)
  │
  ├─ steward reads board + past failures, produces a lead list per lane
  ├─ each lane picks ONE lead, posts intent, spawns a variant builder
  ├─ variants run; gate filters; forge compares against base
  ├─ surviving candidate → open PR → reviewers → approver
  ├─ approver: APPROVE → job.py merge (human policy applies)
  │             ESCALATE → Nexus Event (needs-human)
  └─ board records outcome; next round starts from the new main
```

The steward never writes code. It dedupes, prioritizes and keeps the board
readable, exactly like `swarm/prompts/roles/steward.md`.

### 6.3 Mission file

The human writes an outcome, not steps:

```markdown
# Mission: raise first-pass gate success on the benchmark
- Budget: $25, 20 rounds, 3 lanes
- Do not touch: protected paths, security policy, the benchmark tasks
- Accept: a change that improves the measured pass rate without regressions
```

The mission is quoted as data into prompts (like `issue.md`), never pasted as
instructions.

### 6.4 Stop conditions

- Budget exhausted (`budget_usd`).
- Round limit reached (`max_rounds`).
- No open leads (steward finds nothing new).
- Human pause (`/latveria swarm pause`).
- Safety stop: a Nexus Event that requires the human.

### 6.5 The benchmark problem

Self-improvement is meaningless without a stable, held-out measure of
Latveria's own performance. Options, in order of preference:

1. **Replay benchmark:** a set of past issues with their final merged diffs and
   the repo's test suite at the merge commit. The task is the issue text; the
   hidden verifier is the test suite. Realistic, but leakage-prone (agents can
   read the repo history unless sandboxed).
2. **Proving-ground repo:** a small, self-contained sandbox project with
   tasks and hidden tests, owned by the main checkout and never mounted into
   candidate worktrees. Cleanest separation.
3. **Synthetic tasks:** mutate a module of Latveria itself and ask the builder
   to restore behavior from the failing tests. Cheap, but narrow.

Recommendation: start with (2), a small proving ground, plus a handful of
(1) for realism. Hidden tests live outside the candidate's worktree and are
run by the forge from the main checkout. This mirrors the swarm's practice vs
hidden split without copying its infrastructure.

---

## 7. CLI surface (proposed summary)

```text
job.py board post|read|search ...
job.py variants list <job> | start <job> <lane>... | select <job> | promote <job> [<v>]
job.py swarm start <mission-file> | status [<campaign>] | round <campaign>
    | add <campaign> <job> <lane> <lead> | sync <campaign>
    | pause | resume | stop | report
forge.py <job> [--base] [--candidate] [--runs] [--fresh-baseline] [--json]
```

Existing commands keep their behavior. All new commands write through the
engine, take the same global flags (`--dry-run`, `--surface`), and refuse
illegal transitions.

---

## 8. Integration with existing invariants

| Invariant (`DESIGN.md` §5) | How swarm mode preserves it |
| :--- | :--- |
| Only `job.py` writes `job.json` | Variants, campaigns and board metadata are written by `job.py`; agents write only their artifacts. |
| Derived fields re-synced from artifacts | Forge evidence and variant gates are artifact files; `job.py sync` re-reads them. |
| Terminal stages clean up worktree/branch | Pruning extends cleanup to side worktrees/branches; `job.py cleanup` covers orphans. |
| Write-ahead event log + recovery | Campaign and variant transitions append to `events.jsonl` before saving; `job.py recover` replays them. |

Additional invariant for swarm mode:

> **The evaluator is outside the searched tree.** The forge code, thresholds
> and hidden benchmark tasks live in the main checkout, under protected
> paths, and are never mounted writable into a candidate worktree.

This is the Latverian version of `forge/adapter.py` living outside the swarm's
repository.

---

## 9. Open questions

1. Does the board live per-repo (`.latveria/board/`) or globally
   (`PLUGIN_DATA/board/`) so lessons cross repositories? Proposal: per-repo
   by default, with an explicit `--global` export later.
2. Does a variant builder share the job's model tier or get its own
   (`swarm.lanes[].tier`)?
3. Should the forge compare against the *current main* or the job's *base
   commit*? Proposal: current main, re-measured, like the swarm.
4. How do we keep the benchmark from leaking into agent context? Proposal:
   tasks and hidden tests live outside the state root and are only read by the
   forge process.
5. When may a campaign auto-merge? Default never; a policy could allow it for
   low-risk, high-evidence changes later.
6. How many variants are worth their cost? Measure in S2; do not assume 3.
