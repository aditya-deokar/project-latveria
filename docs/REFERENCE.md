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
queue · create <issue> · start <issue> · advance <job> <stage> · resume <job>
merge <job> · feedback <job> · reject <job> · agents <job> <json> · sync <job>
summary [<job>...] · status [<job>] [--json] · context <job> · doctor
recover [--apply] · cleanup
```

Global flags: `--dry-run`, `--surface <antigravity|opencode|cli>`.
`gate.py <job> [--merge] [--json] [--checks "<cmd>"]` and
`route.py <job> [--json]` complete the engine.

## OpenCode tools

`latveria_job`, `latveria_gate`, `latveria_route`, `latveria_status` (namespace
`latveria`), registered by `.opencode/plugins/latveria/`.

## Configuration (`latveria/config.json`)

`concurrency`, `max_rounds`, `base_branch`, `merge_method`,
`labels{queue,needs_info,needs_human}`,
`routing{risk: {inspector: tier}}`,
`surface_reviewers{surface: {inspector: tier}}`, `protected_jobs`,
`protected_paths`, `ports{base,step}`, `checks_command`, `checks_argv`,
`state_root`, `retry`, `cost_tracking`, `prices_usd_per_mtok`.
