# ADR-0002 — Runtime State Location

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 05 (Runtime Engine, Config & Dashboard)
- **Deciders:** Project owner

## Context

Antigravity Marketplace plugins are unpacked into a **read-only** directory
(`~/.gemini/config/plugins/<name>`). The transformation plan's literal layout
put job state at `<plugin>/latveria/jobs/`, which cannot work there. Job state
must also be writable, inspectable, and tied to the repository the jobs belong
to (so the Command Board and reviewers can read the evidence).

## Options

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. Target repo `.latveria/jobs/` | Belongs to the repo; survives plugin updates; easy to inspect/serve | Must be gitignored in every target repo |
| B. `PLUGIN_DATA/jobs/` | Always writable; per-user persistence | Not tied to a repo; evidence harder to share |
| C. Plugin directory `latveria/jobs/` | Matches the transformation plan literally | Fails on read-only installs |

## Decision

**Option A by default, Option B as fallback.** A single `state_root(config)`
function in `latveria/bin/_lib.py` resolves:

1. `LATVERIA_STATE_ROOT` (explicit override), else `config.json` `state_root`;
2. otherwise `<repo>/.latveria/jobs/`;
3. if that location is not writable, `PLUGIN_DATA/jobs/` when `PLUGIN_DATA` is set.

No other code builds state paths by hand.

## Consequences

- `.gitignore` includes `/.latveria/` and `/.worktrees/`.
- The Command Board is served from (or pointed at) the state root
  (`?jobs=<path>` supported).
- Installed plugin directories are never written to.
- Worktrees stay at `<repo>/.worktrees/<job-id>` because git needs them in the
  repository's filesystem neighbourhood.
