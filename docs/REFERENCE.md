# Project Latveria — Reference

Quick reference for the shipped surfaces. Canonical names live in
`plan/rebrand-map.md`.

## Slash command

`/latveria` — orchestrator entry point on both surfaces.

```text
/latveria run          drain the queue (concurrency-limited), resumes work
/latveria run <n>      run one issue now
/latveria <anything>   questions, feedback, reject, answer, new feature
```

## Doombots (agents)

| Agent | Tier | Writes |
| :--- | :--- | :--- |
| `latveria-intake` | `pro` | `intake.md` |
| `latveria-spec` | `pro` | `spec.md` |
| `latveria-builder` | `pro` | code on the job branch + `build.md` |
| `latveria-review-code` | `flash` | `round-N/review-code.md` |
| `latveria-review-security` | `pro` | `round-N/review-security.md` |
| `latveria-review-ux` | `inherit` | `round-N/review-ux.md` |
| `latveria-review-ui` | `flash` | `round-N/review-ui.md` |
| `latveria-approver` | `pro` | `decision.md` |

## Engine commands (`latveria/bin/job.py`)

```text
queue · create <issue> · create --local <brief> · start <issue> · advance <job> <stage> · resume <job>
merge <job> [--prune] · feedback <job> · reject <job> · agents <job> <json>
agent-start <job> <stage> <session> · agent-done <job> <stage> · sync <job>
summary [<job>...] · status [<job>] [--json] · context <job> · next <job> [--json] (resume is an alias)
init [--source] [--base] [--force] [--sync] · doctor [--strict]
dashboard [--host H] [--port N] [--no-open] · recover [--apply] · cleanup
board post <channel> [--job] [--thread] [--kind] [--author] [--ref]   (body on stdin)
board read <channel> [--limit] [--since] · board search <query> [--channel] [--limit]
variants list <job> · variants start <job> <lane>... · variants select <job>
variants promote <job> [<variant>] · variants clean <job>
forge.py <job> [--base <ref>] [--candidate <ref>] [--runs N] [--fresh-baseline] [--json]
metrics.py [--json] [--noise] [--group-by issue|title] [--out <path>]
metrics.py --calibrate [--runs N] [--checks "<command>"] [--json] [--out <path>]
swarm start <mission-file> [--budget] [--rounds] [--candidates] [--hours] [--lanes]
swarm status [<campaign>] [--json]
swarm round <campaign> · swarm add <campaign> <job> <lane> <lead> · swarm sync <campaign>
swarm pause|resume|stop <campaign> · swarm report <campaign>
sandbox.py <job> [--variant <v>] [--network none|bridge] [--env NAME] [--allow-secret NAME] [--dry-run] -- <command...>
bench.py list · bench.py prepare <task> [--root] · bench.py score <task> <dir> [--label] [--cost] [--record]
bench.py report [<results.jsonl>] [--html <path>]
```

The Royal Archives board is shared memory across jobs: the engine records
gate, review, escalation and merge outcomes automatically, and agents post
what they tried (including failures). Entries are quoted into agent context as
data; they never change policy or job state.

Variant Doombots are opt-in (`swarm.enabled`): several builders try the same
spec in side worktrees, each gated separately, and the engine promotes exactly
one winner onto the job branch and prunes the rest.

The Forge (`forge.py`) is the comparative check used in swarm mode: it runs
the repository checks several times on the base and on the candidate and
merges only a measured improvement (better pass rate, or about the same with
fewer lines / less time). Delivery without swarm mode keeps the binary gate.

A swarm campaign (`job.py swarm`) is a bounded self-improvement mission:
candidates are ordinary jobs, tracked against a budget and a round limit,
with the board as memory and the forge as judge. Merges still go through the
normal approve flow.

Hardened mode (`sandbox.py`, opt-in with `swarm.sandbox.enabled`) runs a
command in a container with no credentials, no host network by default, a
read-only worktree and a scratch workspace. The engine stays on the host.

Global flags: `--dry-run`, `--surface <antigravity|opencode|cli>`.
`gate.py <job> [--merge] [--variant <id>] [--json] [--checks "<cmd>"]` and
`route.py <job> [--json]` complete the engine.

## OpenCode tools

`latveria_job`, `latveria_gate`, `latveria_route`, `latveria_status` (namespace
`latveria`), registered by `.opencode/plugins/latveria/`.

## Configuration (`latveria/config.json`)

`concurrency`, `max_rounds`, `base_branch`, `merge_method`,
`labels{queue,needs_info,needs_human}`,
`routing{risk: {inspector: tier}}`,
`surface_reviewers{surface: {inspector: tier}}`,
`protected_paths`, `ports{base,step}`, `checks_command`, `checks_argv`,
`checks_timeout_s`, `checks_env_allow`, `worktree_setup_argv`,
`worktree_setup_timeout_s`,
`state_root`, `data_root`, `board{max_len,min_post_gap_s,digest_entries,search_hits,digest_chars}`,
`swarm{enabled,max_variants,pick,lanes,campaign{budget_usd,max_rounds,max_candidates,max_wall_clock_h,require_human_merge,lanes},sandbox{enabled,image,network,cpus,memory_mb,pids_limit,user,timeout_s}}`,
`forge{runs,min_pass_delta,max_pass_drop,token_cut,seconds_cut,lines_cut,size_max_seconds_ratio,run_timeout_s,deadline_s,baseline_max_age_s,baseline_keep,noise_pass_rate,size_globs}`,
`retry`, `cost_tracking`, `prices_usd_per_mtok`.
