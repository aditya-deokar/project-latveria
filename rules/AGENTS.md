# Project Latveria rules

These rules are always on while the Latveria plugin is enabled.

## Jobs and state

- A job lives under the state root: `<repo>/.latveria/jobs/<job-id>/` by default
  (see ADR-0002 in Phase 05), with isolated worktrees at `.worktrees/<job-id>/`
  and branches named `latveria/<job-id>`.
- `latveria/bin/job.py` is the **sole writer** of `job.json`. Never edit job
  state files by hand; every stage change goes through the engine, which
  refuses illegal moves with a reason.
- When the engine refuses a move, fix the cause or stop and report it. Never
  work around the state machine.

## Isolation

- Exclude `.worktrees/` and the runtime state directory from repo-wide
  linters, scanners and checks.
- Each agent works only in its job's worktree and writes only the file(s) its
  role designates (for example `round-<N>/review-code.md`).

## Protected paths

- Never modify or delete files matching `protected_paths` in
  `latveria/config.json` (initially `latveria/checks.sh` and
  `latveria/config.json`) from a job branch. The gate fails such a branch.
  Adding new files is allowed.
- Changing protected paths is a human decision made on `main`, not in a job.

## Evidence

- Never claim completion without fresh, verifiable evidence: gate output,
  review verdicts, or commands you actually ran.
- Report uncertainty honestly; do not manufacture success.

## Escalation

- Stop and label the issue `latveria:needs-human` when a decision needs human
  authority, the environment is unsafe, or permissions are missing.
- Ask only questions that the author or owner can answer.
