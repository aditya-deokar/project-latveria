# Latveria pipeline reference

Loaded on demand by the `/latveria` skill. The skill body defines the roles;
this file is the step-by-step procedure for advancing one job.

`<id>` is the job id (`004-dark-mode`) or issue number (`12`).

## 1. Intake

Spawn `latveria-intake` with the job header. When it returns, read the first
line of `intake.md`:

- `DECISION: ACCEPT` — run `python latveria/bin/route.py <id>`, then
  `python latveria/bin/job.py advance <id> spec`. The engine comments on the
  issue and creates the worktree. Go to **Spec**.
- `DECISION: NEEDS-INFO` — `job.py advance <id> needs-info`. The job parks until
  the author replies.
- `DECISION: REJECT` — `job.py advance <id> rejected`.

Never decide an issue's fate yourself.

## 2. Spec

Spawn `latveria-spec` with the header. When it returns, run
`job.py advance <id> build` and go to **Build**.

## 3. Build

Spawn or continue `builder-<id>` with:

```text
<header> Build round <N>. Port: <port>.
```

plus what this round is for: the gate's `round-<N-1>/checks.md`, the reviews in
`round-<N-1>/`, or `feedback-<k>.md`.

When it returns, read the first line of `build.md`:

- `STATUS: READY` — `job.py advance <id> gate`, then go to **Gate**. If advance
  refuses (nothing pushed, no PR, dirty tree), send the refusal to the builder
  once. If it refuses again, stop this job and tell the user.
- `STATUS: BLOCKED` — `job.py advance <id> needs-human`.

## 4. Gate

Run `python latveria/bin/gate.py <id>`. It prints `GATE: PASS` or `GATE: FAIL`.

- PASS → `job.py advance <id> review`, go to **Review**.
- FAIL → `job.py advance <id> build`. If it refuses because this was the last
  round, run `job.py advance <id> needs-human` instead. Otherwise send the
  builder: "The gate failed: read round-<N-1>/checks.md and checks.log, fix it,
  push, and update build.md." No inspector runs on a failing build.

## 5. Review

Spawn every inspector in `job.json` `agents.reviewers` **in one message**, so
they run in parallel: agent `latveria-review-<r>`, model from the same map,
prompt `<header> Review round <N>.` plus the port for `ux` and `ui`.

**WAIT FOR ALL.** Each time one finishes, run `job.py sync <id>` so the Command
Board fills in. When every inspector has finished:

- All PASS → `job.py advance <id> approve`, then spawn `latveria-approver` with
  `<header> PR: #<pr>. Final round: <N>.`
- Any CHANGES → `job.py advance <id> build` (or `needs-human` when it refuses
  because this was the last round), then send the builder: "Round <N-1>
  reviews are in round-<N-1>/. Address every VERDICT: CHANGES, push, and update
  build.md for round <N>."

## 6. Approve

When the approver returns, read the first line of `decision.md`:

- `APPROVE` → `python latveria/bin/job.py merge <id>`. It syncs the branch with
  the base, runs the gate again, pushes and merges the PR, ending in `merged`.
  If any step fails it moves the job to `needs-human` and says why.
- `ESCALATE` → `job.py advance <id> needs-human`. The engine marks the PR ready,
  comments the decision on it, and labels the issue `latveria:needs-human`.

## Queue loop

1. `job.py queue` → rows `action issue job stage note`.
2. Start every `resume` and `new` row; `job.py create <n>` for new issues.
3. After each job finishes, re-run `job.py queue`.
4. When idle: `job.py summary <ids>` plus what waits on a human.

## Resume by stage

| Stage | Action |
| :--- | :--- |
| `intake` | respawn `latveria-intake` |
| `spec` | respawn `latveria-spec` |
| `build` | spawn a new builder told it is resuming |
| `gate` | run `gate.py` |
| `review` | spawn only inspectors missing `round-N/review-<r>.md` |
| `approve` | respawn `latveria-approver` |
| `merging` | run `job.py merge <id>` |
| `needs-info` (author replied) | `job.py advance <id> intake`, go to intake |
