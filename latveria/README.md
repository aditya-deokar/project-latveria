# Latveria runtime engine

The deterministic core of Project Latveria. Everything here is invoked by the
`/latveria` orchestrator or by the agent pipeline; no agent writes state
directly.

```text
latveria/
├── config.json     runtime configuration (labels, routing, concurrency, limits)
├── checks.sh       this repository's checks (POSIX)
├── checks.ps1      this repository's checks (Windows / PowerShell)
├── dashboard.html  Command Board (reads job state over HTTP)
├── bin/
│   ├── _lib.py     shared helpers (config, paths, locks, git, timeouts, env scrub)
│   ├── job.py      state machine; the only writer of job.json
│   ├── gate.py     deterministic quality gate
│   ├── route.py    risk & surface router
│   ├── forge.py    comparative measurement for swarm mode
│   ├── metrics.py  metrics collector and check-noise calibration
│   ├── bench.py    benchmark corpus tool
│   ├── sandbox.py  hardened container execution
│   └── hook.py     Antigravity PreToolUse guard
├── core/           environment-agnostic modules (state, policy, board, campaign, ...)
├── adapters/       surface descriptors (antigravity, opencode, cli)
└── tests/          the engine, core, adapter, hook, dashboard and parity tests
```

Design contract: `DESIGN.md` §4–§5. Plan: `plan/phase-05-runtime-dashboard.md`.

## Local quickstart

From a project root (the engine may live elsewhere; `LATVERIA_ENGINE` points at
it):

```bash
python latveria/bin/job.py init
python latveria/bin/job.py create --local brief.md
python latveria/bin/job.py next 001-my-brief
python latveria/bin/job.py dashboard
```

`init` is idempotent and never overwrites an existing `config.json`.
`create --local` needs no GitHub issue or fixture. `dashboard` serves the board
and the state/data roots on a free localhost port.

## Common confusions

- `LATVERIA_STATE_ROOT` wins over `<repo>/.latveria/jobs`; `doctor` says when it
  is an override, and jobs from another repo are separated by their recorded
  `repo`.
- `LATVERIA_DRY_ISSUE_FILE` is the legacy dry-run fixture; use
  `create --local` for a real brief.
- Worktrees are separate checkouts: set `worktree_setup_argv` to link or
  install dependencies (a failure is reported, not blocking).
- The board needs HTTP (`job.py dashboard`, or `?jobs=/jobs/&data=/data/`);
  opening it as `file://` fails.
- Child OpenCode sessions are hidden from `opencode session list`; use
  `opencode api GET /api/session`.

## State location (ADR-0002)

`state_root()` resolves, in order:

1. `LATVERIA_STATE_ROOT` env var, then `state_root` in `config.json`;
2. default `<repo>/.latveria/jobs/`;
3. fallback `PLUGIN_DATA/jobs/` when the repo location is not writable
   (read-only plugin installs).

Worktrees live at `<repo>/.worktrees/<job-id>`; branches are
`latveria/<job-id>`. Both are gitignored. Set `worktree_setup_argv` (for example
`["npm", "ci"]`) to prepare each fresh worktree; it runs right after creation
with a timeout, and a failure is reported but never blocks the job.

## Install into a project

```bash
python latveria/bin/job.py init            # copy the engine, write config, excludes, then doctor
python latveria/bin/job.py init --sync     # restore drift from the recorded source
python latveria/bin/job.py doctor --strict # drift is a failure, not a warning
```

`init` targets `LATVERIA_REPO` or the current git root. It detects the base
branch, records the engine source and file hashes in `.latveria/engine.json`
and never overwrites an existing `config.json` (it fills missing keys only;
`--force` overwrites). Engine code resolves from `LATVERIA_ENGINE`, else the
project's `latveria/`, else the engine running the script.

## Backup and restore

Runtime state lives under `.latveria/` (jobs, board, campaigns); worktrees live
under `.worktrees/`. Back up the state before upgrades or before deleting
anything:

```bash
tar -czf latveria-state-$(date +%F).tgz .latveria       # POSIX
```

```powershell
Compress-Archive .latveria latveria-state.zip            # Windows
```

Restore by extracting the archive in the repository root. `job.py cleanup`
removes only finished jobs' worktrees and branches; it never deletes job
folders, the board or campaign records.

## Commands

The full list is in `docs/REFERENCE.md` and `job.py --help`. The core ones:

```text
job.py queue                        what `/latveria run` should do with each labeled issue
job.py create <issue>               new job; prints the job id
job.py create --local <brief.md>     new job from a local brief: no GitHub, no fixture
job.py start <issue>                create if needed, then report the stage
job.py advance <job> <stage>        move a job, or refuse with the reason
job.py merge <job> [--prune]        APPROVE -> sync base, gate, merge the PR
                                    (local job: merge the branch; --prune deletes it)
job.py feedback <job>               needs-human -> build (stdin becomes feedback-<k>.md)
job.py reject <job>                 waiting -> rejected (stdin becomes rejection.md)
job.py agents <job> <json>          record the routed inspector set (called by route.py)
job.py agent-start <job> <stage> <session>  record the running agent (--name, --url)
job.py agent-done <job> <stage>     clear it (--session refuses a mismatch)
job.py cost <job> <model> <in> <out>  add a priced turn to cost_usd
job.py sync <job>                   re-derive gate/reviews from the job files
job.py summary [<job>...]            table: issue, stage, PR, cost, time
job.py status [<job>] [--json]       machine-readable status
job.py context <job>                bounded context digest for an agent
job.py next <job> [--json]          the exact agent, header and command for the stage
job.py init [--source DIR] [--base BRANCH] [--force] [--sync] [--no-doctor]
                                    install the engine into this project
job.py dashboard [--host H] [--port N] [--no-open]
                                    serve the board and state on localhost
job.py doctor [--strict]            check the toolchain, config, state root and engine drift
job.py recover [--apply]             reconcile with git/worktree/GitHub
job.py cleanup                      remove worktrees/branches of finished jobs
job.py board post|read|search|compact ...
job.py variants list|start|select|promote|clean <job> ...
job.py swarm start|status|round|add|sync|pause|resume|stop|report ...
```

`<job>` is a job id (`004-dark-mode`) or an issue number (`12`).
Global flags: `--dry-run` (no GitHub writes or merges), `--surface <name>`.

`gate.py <job> [--merge] [--variant <id>] [--json] [--checks "<cmd>"]` writes
`round-N/checks.md`, `checks.log` and `checks.json` (or `merge-checks.*`), and
exits 0 on PASS, 1 on FAIL, 2 on errors. Checks run with credential-shaped
environment variables withheld unless `checks_env_allow` names them.

`route.py <job> [--json]` merges `routing[risk]` with every `surface_reviewers`
entry for the job's surfaces and records the result through `job.py agents`.
Unknown risk or surface values are hard errors.

## Routing heuristics

- `low` risk → one code inspector on `flash`.
- `medium` → code inspector on `inherit`.
- `high` → code inspector on `pro`.
- `ui` surface adds `ux: inherit` and `ui: flash`.
- `security` surface adds `security: pro`.

Tiers are surface-neutral (`pro`, `flash`, `inherit`, `flash_lite`); each
surface adapter maps them to concrete models.

## The gate

- Runs the configured checks **from the main checkout** with the job worktree
  as working directory, so a branch cannot change the checks that judge it.
- Fails when the branch modified or deleted a file matching `protected_paths`
  (glob where `*` also matches `/`); new files are fine.
- Fails when the worktree is dirty.
- Records `GATE: PASS|FAIL` and `COMMIT: <sha>` on the first lines so the
  orchestrator can read a verdict with one `read_file`.

## Cross-platform checks (ADR-0005)

`checks_argv` (JSON array) wins over `checks_command` (string). The default is
`bash latveria/checks.sh`. On Windows without Git Bash, set for example:

```json
"checks_argv": ["powershell", "-NoProfile", "-File", "latveria/checks.ps1"]
```

Note: on some Windows machines `bash` resolves to the WSL launcher, which
fails when no WSL distro is installed. `checks.ps1` is the native path.

Child Python processes use `sys.executable`; file locks use `msvcrt` on Windows
and `fcntl` elsewhere.

## Command Board

`dashboard.html` polls the state directory over HTTP every 2s. Serve it next to
`jobs/`, or point it anywhere:

```bash
# from the state root's parent (contains jobs/ and dashboard.html)
python -m http.server 8765
# open http://127.0.0.1:8765/dashboard.html
# or, serving the repo root:
# http://127.0.0.1:8765/latveria/dashboard.html?jobs=/.latveria/jobs/
```

It renders only `job.json` fields plus the job markdown files (gate and review
verdicts are read from their first lines).

## Tests

```bash
python -m unittest discover -s latveria/tests -p "test_*.py"
```

Set `LATVERIA_FAST=1` to skip the slow engine and forge integration tests.
Every test builds a throwaway git repository and runs the real scripts against
it via `LATVERIA_REPO`, so the developer's repo is never touched.
