# `opencode session list` hides child sessions (subagents)

## What I expected

`opencode session list` should show child sessions, or offer a
`--children` / `--parent <session-id>` filter, so subagent work is inspectable
from the CLI.

## What happens

Subagent sessions are not listed by the CLI. They exist, and the server API
returns them with a `parentID`.

## Reproduction

1. Spawn a subagent in a session (a task, or an orchestrator such as Latveria).
2. `opencode session list` → only top-level sessions.
3. `opencode api GET /api/session` → includes the child sessions with
   `parentID`.

## Evidence (2026-12-17, OpenCode on Windows)

- API: 50 sessions, 37 of them with a `parentID`.
- CLI: 21 sessions listed, 0 of them with a `parentID`.

## Why it matters

When an orchestrator spawns several subagents, the terminal is the only view
for many users, and it looks like nothing is running. The child work is
invisible unless you know the API path.

## Possible fix

Add `--children` and/or `--parent <session-id>` to `opencode session list`, or
print children nested under their parent.
