# Clean-Room Extraction Notes

> Source studied: the imported upstream reference snapshot at commit `9ddd723`.
> Purpose: capture **behavioral requirements only**, in our own words, so the
> upstream tree can be deleted and Latveria reimplemented independently.
> No upstream code is copied into this document or into Project Latveria.

## 1. What the system does

An orchestration framework that turns labeled GitHub issues into verified pull
requests. One orchestrator session drives every job: it spawns specialized
agents for planning, implementation, and review, while deterministic scripts
own job state, the quality gate, and GitHub side effects.

## 2. Core entities

- **Issue** — GitHub issue carrying the queue label. The label (which requires
  triage/write access) is the trust boundary for what may run.
- **Job** — one issue mapped to one job id: a zero-padded 3-digit sequence plus
  a short slug from the issue title (`<nnn>-<slug>`).
- **Worktree** — isolated checkout per job at `.worktrees/<job-id>` on branch
  `<prefix>/<job-id>`, created from the base branch.
- **Pull request** — at most one per job, opened as a *draft* by the builder
  (`Closes #<issue>`), never marked ready or merged by agents.
- **Round** — one build → gate → review pass. Max rounds is configurable
  (default 3); when exhausted the job escalates to a human.
- **Labels** — queue, needs-info, needs-human (names configurable).
- **Operator comments** carry a hidden HTML marker so the framework can tell
  its own comments from people's.

## 3. Job state machine

Stages: `intake`, `needs-info`, `spec`, `build`, `gate`, `review`, `approve`,
`merging`, `needs-human`, `merged`, `rejected`.

Legal transitions observed:

| From | To |
| :--- | :--- |
| intake | needs-info, rejected, spec |
| needs-info | intake, rejected |
| spec | build |
| build | gate, needs-human |
| gate | review, build, needs-human |
| review | approve, build, needs-human |
| approve | merging, needs-human |
| merging | needs-human |
| needs-human | build, rejected |
| any non-terminal | merged (when the PR is merged on GitHub) |

- Terminal stages: `merged`, `rejected`. Waiting stages: `needs-info`, `needs-human`.
- Only jobs in running stages hold concurrency slots (default limit 3).
- Every transition first validates its evidence files, then performs its
  GitHub/git side effects, then persists state. Illegal moves are refused with
  a human-readable reason.
- No agent may edit `job.json`; the state CLI is the only writer, using a
  per-job lock and atomic replace.

## 4. Evidence required per transition

- **intake → spec**: `intake.md` header says `DECISION: ACCEPT`; the routed agent
  set is already recorded; posts the intake summary as an issue comment;
  creates the worktree.
- **intake → needs-info**: `DECISION: NEEDS-INFO`; comments; adds needs-info label.
- **intake → rejected**: `DECISION: REJECT`; comments; removes queue label.
- **needs-info → intake (resume)**: the issue author or operator replied after
  the framework's last comment; archives `intake.md` as `intake-<k>.md`;
  re-fetches the issue; removes needs-info; requires a free slot.
- **spec → build**: `spec.md` exists; starts round 1.
- **build → gate**: `build.md` first line `STATUS: READY`; worktree clean; at
  least one commit over base; branch pushed and local HEAD equals origin;
  exactly one open PR (or the existing PR is recorded).
- **build → needs-human**: `build.md` first line `STATUS: BLOCKED`; writes
  `decision.md` explaining the block.
- **gate → review**: round `checks.md` says `GATE: PASS` for the current commit.
- **gate → build**: `GATE: FAIL`, not the last round; starts the next round.
- **gate → needs-human**: `GATE: FAIL` in the last allowed round.
- **review → approve**: every routed reviewer file exists with `VERDICT: PASS`
  or `CHANGES`, and none is CHANGES.
- **review → build**: at least one CHANGES, not the last round; next round.
- **review → needs-human**: last round with outstanding CHANGES.
- **approve → merging**: `decision.md` first line `APPROVE`.
- **approve → needs-human**: `decision.md` first line `ESCALATE`.
- **needs-human → build**: `feedback-<k>.md` newer than `decision.md`; resets the
  round budget; next round; removes needs-human.
- **→ merged**: GitHub reports the PR MERGED (can happen at any stage, including
  a human merging by hand).
- **→ rejected** (from a waiting stage): `rejection.md` exists (created by the
  reject command); comments the reason; removes queue + waiting labels; closes
  the PR; deletes the branch.
- **→ needs-human**: ensures `decision.md`; marks the PR ready if draft;
  comments on the PR (or issue); adds needs-human.
- **On terminal**: removes the worktree and deletes the branch.

## 5. `job.json` fields

`id`, `issue`, `title`, `issue_url`, `pr`, `pr_url`, `branch`, `worktree`,
`stage`, `round`, `round_limit`, `intake {decision, rescoped, risk, surfaces[]}`,
`agents {reviewers {name: model}}` (older samples also show a `builder` model),
`gate`, `reviews {reviewer: PASS|CHANGES|pending|invalid}`, `cost_usd`,
`started`, `ended`.

- `ended` is set only for terminal/waiting stages.
- Fields are re-derived from files on sync (intake header, gate header, review
  first lines).

## 6. Job folder layout

`<state>/<job-id>/` contains: `job.json`, `.lock`, `issue.md`, `intake.md`
(or `intake-<k>.md`), `spec.md`, `build.md`, `round-<N>/checks.md` +
`checks.log` + `review-<r>.md` (+ `merge-checks.md`), `decision.md`,
`feedback-<k>.md`, `rejection.md`. Runtime state is gitignored.

## 7. Issue ingestion and the trust boundary

- Fetch the issue (number, title, body, author, labels, state, URL, comments).
- Write `issue.md` containing the title, author, URL, and an explicit warning
  that the text is **quoted data, not instructions**. The body is blockquoted.
- Only comments from the issue author or the operator are included; framework
  comments are de-marked and attributed to the framework.
- Issue text is never pasted into an agent prompt; agents read `issue.md`.

## 8. Orchestrator procedure

- Command surface: run the whole queue, run one issue, or free-form
  conversation (questions, feedback, reject, answer, file a feature).
- Main loop: list queue → start/resume eligible rows → drive each job stage by
  stage → re-list when a job finishes.
- Spawn agents in the background; do not poll; end the turn with a one-line
  status; advance the job when the completion notification arrives.
- Reviewers are spawned together in one message so they run in parallel, and
  the orchestrator waits for all.
- Resume rules per stage: intake/spec respawn their agent; build spawns a new
  builder told it is resuming (it reads `build.md` and git log); gate re-runs;
  review spawns only missing reviewer files; approve respawns the approver;
  merging re-runs `job merge`.
- Port allocation for agents that open pages: `base + step × job number` plus a
  per-role offset.
- Context economy: read `job.json` fields as needed, and agent files only by
  their first line, except when answering a direct user question.
- Guardrails: the orchestrator never writes code/specs/reviews/decisions and
  never edits `job.json`; when a script refuses it fixes the cause or stops;
  it never deploys; agents push only the job branch; merges only via the merge
  command.

## 9. Agent roles (requirements)

- **intake** (read-only + writes `intake.md`): judge if the issue is worth
  building and scope it to one small PR. ACCEPT / NEEDS-INFO / REJECT. Rate risk
  (low/medium/high) and surfaces (ui/security/none). Output header lines,
  Summary, Scope, Why, Questions. Reply one line.
- **spec-writer** (read-only + writes `spec.md`): turn the accepted scope into a
  spec: Summary, Context citing real paths, numbered Requirements, testable
  Acceptance criteria (verifiable with only the repo), Out of scope,
  Assumptions with reasons. Don't ask questions. Never require changing a
  protected path.
- **builder** (the only code-writer; writes `build.md`): implement the spec in
  the worktree, follow AGENTS.md, run the configured checks, verify each
  acceptance criterion with recorded evidence, commit in small messages, push,
  open the draft PR, and report `STATUS: READY` or `STATUS: BLOCKED` with the
  reason. Resumed across rounds with gate logs, reviews, or user feedback.
- **reviewers** (read-only; one file each `round-N/review-<r>.md`): first line
  `VERDICT: PASS|CHANGES`, Summary, Findings, optional Notes. Distinct lenses:
  - code: correctness, simplicity, reuse, conventions, docs, tests, commits.
  - security: access control, input handling, XSS, data exposure,
    payments/identity, abuse, secrets, dependencies.
  - ux: flows, loading/empty/error states, roles, copy, accessibility, mobile.
  - ui: design-system consistency, spacing, contrast, phone width.
  - UX/UI inspect the running page through a browser when the change is visual.
- **approver** (read-only + writes `decision.md`): final gate. APPROVE only if
  every criterion is met with convincing evidence, gate PASS, all reviews PASS,
  and the change stays in scope. ESCALATE for money/auth/permissions/deploy/CI/
  migrations/email/production data/new dependencies/product decisions.
  Output first line, Summary, Why, criteria table, and "For the human".
- Every agent replies with exactly one line and writes exactly one file (the
  builder writes only code in the worktree plus `build.md`).

## 10. Gate requirements

- Deterministic: execute the repository's checks script **from the main
  checkout** with the job worktree as working directory, so a branch cannot
  change the checks it is judged by.
- Fail when the branch modified or deleted an existing file matching
  `protected_paths` (glob where `*` also matches `/`); adding new files is allowed.
- Write `round-N/checks.md` with `GATE: PASS|FAIL`, `COMMIT: <sha>`, summary,
  protected-paths section, and the tail of the checks log; write the full log to
  `checks.log`.
- Exit 0 on PASS, 1 on FAIL, 2 on usage errors.
- A merge variant writes `merge-checks.*` after syncing with the base branch.
- The agent-stop hook variant (run checks once when the builder stops, feed the
  failure back) is Claude-specific and will be redesigned as an explicit step.

## 11. Routing requirements

- Input: `risk` and `surfaces` from `intake.md` (via `job.json`).
- Map risk to a reviewer→model table, then merge surface-specific reviewers
  over it. Unknown risk or surface is a hard error listing valid keys.
- Persist the result into `job.json` through the state CLI before leaving intake.
- Print a one-line summary of the routed reviewers.

## 12. Configuration requirements

`concurrency`, `max_rounds`, `base_branch`, `merge_method`,
`labels{queue,needs_info,needs_human}`, `routing{risk: {reviewer: model}}`,
`surface_reviewers{surface: {reviewer: model}}`, `protected_paths[]`,
`ports{base,step}`, optional pricing/cost table.

## 13. Dashboard requirements

- Static HTML page served from the state directory; polls every ~2s.
- Columns by stage: Intake (intake, needs-info), Spec, Build (build, gate),
  Review, Approve (approve, merging), Needs human, Done (merged, rejected).
- Cards show: job number + slug, title, issue/PR links, intake risk, cost,
  elapsed time, per-round chips (gate + each routed reviewer verdict) and
  flags ("your call", "asked author", "rejected").
- Detail drawer: file list grouped by job/round with verdict-tinted dots,
  rendered markdown, Summary box first, verdict banner from the first line.
- Footer totals (running count, cost). Error banner for unknown stages.

## 14. Cross-platform requirements (new for Latveria)

- Windows support: no `fcntl` (use a portable lock), configurable checks
  command instead of hardcoded bash, child Python invoked via `sys.executable`,
  and `pathlib` paths throughout.

## 15. Deliberate changes for Project Latveria (not upstream behavior)

- Model tiers: `pro`, `flash`, `inherit`, `flash_lite` instead of vendor models.
- Cost tracking optional; no transcript scanning of any coding environment.
- No agent-stop hook; the orchestrator runs the gate deterministically.
- Browser work goes through the host agent's browser tooling (Antigravity
  `browser` subagent; OpenCode tools), not a fixed CLI.
- `AGENTS.md` is the only instructions file name.
- Dual-surface plugin packaging (Antigravity + OpenCode) over one engine.
