# ADR-0008 — Shared Data Location (board, swarm campaigns)

- **Status:** Accepted
- **Date:** 2026-12-11
- **Phase:** S0/S1 (swarm track)
- **Deciders:** Project owner

## Context

ADR-0002 puts job state in `<repo>/.latveria/jobs/` (or `PLUGIN_DATA/jobs`).
The swarm track adds data that is **not** job state: the Royal Archives board
(S1) and swarm campaigns with their reports (S4). It must not pollute the jobs
directory (`all_jobs()` iterates it), and it must stay gitignored, inspectable
and per repository.

## Decision

Shared data lives beside the jobs state root in the Latveria data directory:

- board: `<data_root>/board/`
- swarm campaigns: `<data_root>/swarm/<campaign-id>/`

`data_root(config, state)` in `latveria/bin/_lib.py` resolves it:

1. `LATVERIA_DATA_ROOT` or `config.json` `data_root`, when set;
2. otherwise the parent of a state root named `jobs`
   (`<repo>/.latveria/jobs` → `<repo>/.latveria`);
3. otherwise the state root itself (an explicit override is its own data root).

No other code builds these paths by hand.

## Consequences

- `.latveria/` stays the single gitignored data directory; jobs remain in
  `.latveria/jobs/` per ADR-0002.
- Board and campaign data are per repository by default. A board shared
  across repositories would need an explicit `data_root`.
- Read-only commands can resolve the state root without creating it
  (`state_root(config, create=False)`).
- Board retention is explicit (`job.py board compact`); archived entries move
  to `<data_root>/board/archive/` and ids never repeat (a counter file).
