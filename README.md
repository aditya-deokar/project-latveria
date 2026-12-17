# Project Latveria

**A world where software builds itself.**

[![License: MIT](https://img.shields.io/badge/license-MIT-2A7F4F)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-E0A62D?logo=python&logoColor=white)](https://www.python.org)
[![Surfaces: Antigravity | OpenCode](https://img.shields.io/badge/surfaces-Antigravity%20%7C%20OpenCode-1d261e)](#requirements)
[![Version](https://img.shields.io/badge/version-0.4.0-E0A62D)](CHANGELOG.md)

Project Latveria is an autonomous software engineering framework: specialized
agents take a GitHub issue through intake, specification, implementation,
quality gates, independent review and approval, while humans keep authority
over direction and the decisions that matter.

> Take as little human attention as possible, and give as much value as possible.

**BUILD AUTONOMOUSLY. VERIFY EVERYTHING. ESCALATE INTELLIGENTLY.**

## How it works

Label an issue `latveria`. The orchestrator (`/latveria`) drives the job:

```text
intake → route → spec → build → gate → review → approve → merge | escalate
```

| Stage | Doombot | Output |
| :--- | :--- | :--- |
| Intake | `latveria-intake` | ACCEPT / NEEDS-INFO / REJECT + risk & surfaces |
| Route | engine | inspector set and model tiers |
| Spec | `latveria-spec` | testable acceptance criteria |
| Build | `latveria-builder` | commits, draft PR |
| Gate | engine | deterministic checks + protected paths |
| Review | `latveria-review-*` | one verdict per lens (code, security, UX, UI) |
| Approve | `latveria-approver` | APPROVE (merge) or ESCALATE (human) |

- A failed gate blocks review; reviewers are independent of the builder.
- Risky or ambiguous work escalates with a concrete decision for the human.
- Job state lives in files and survives interrupted sessions (write-ahead
  event log + recovery replay).

![Project Latveria Command Board](docs/assets/command-board.jpeg)

*The Command Board (demo data): pipeline chambers, round verdicts, and the
needs-human queue.*

## Status

Early development (`0.4.0`). The engine, both surface plugins, the pilot and the
test suite are in place; Antigravity installation validation and marketplace
submission are pending. See [`plan/`](plan/README.md) and [`audit.md`](audit.md).

## Requirements

- Google Antigravity or OpenCode V2 as the host surface
- Python 3.10+
- `git` and the GitHub CLI (`gh`), authenticated
- `bash` (Git Bash on Windows) for `checks.sh`, or a configured
  `checks_command` / `checks_argv`

## Install

**Antigravity** (local development):

```bash
agy plugin validate ./
agy plugin install ./
agy plugin list
```

Or copy this folder into `.agents/plugins/latveria/` (workspace) or
`~/.gemini/config/plugins/latveria/` (global).

**OpenCode V2:** install the published plugin:

```bash
opencode plugin add latveria-opencode@0.4.0
```

Or, in this repository, the local plugin at `.opencode/plugins/latveria/` auto-loads.
It registers `/latveria`, the eight Doombots and the `latveria_*` engine tools.
The published package bundles the shared Python engine and the skill references;
a workspace engine at `latveria/bin/` takes precedence when present.
Optional model-tier mapping: `.opencode/latveria-models.json`
(`{"pro": "provider/model"}`; absent tiers inherit the session model).

## Quick start

1. Create the labels `latveria`, `latveria:needs-info`, `latveria:needs-human`.
2. Open an issue and label it `latveria`.
3. Run `/latveria run` (drain the queue) or `/latveria run <n>` (one issue).
4. Merge the PR to approve, or give feedback / reject from the same command.

### Local mode (no GitHub)

The same engine runs without GitHub: useful for a new project, an offline
machine, or trying Latveria before installing the plugin.

```bash
python latveria/bin/job.py init          # copy the engine in, write config/excludes, run doctor
python latveria/bin/job.py create --local brief.md
python latveria/bin/job.py next 001-my-brief   # the exact agent, header and command
python latveria/bin/job.py dashboard     # serve the board and state on localhost
```

`brief.md` is plain Markdown: the first `# Title` heading is the title and the
rest is the body (or pass `--title` / `--body`). A local job never calls `gh`.
At approval, `job.py merge <id>` merges its branch into the base branch in the
main checkout; the branch and worktree stay unless you pass `--prune`.

## Common confusions

- **The state root is not where I expect.** `LATVERIA_STATE_ROOT` (or
  `state_root` in `config.json`) wins over `<repo>/.latveria/jobs`. An inherited
  value can put another project's jobs on your board; jobs record their repo,
  `summary`/`status`/the board separate them, and `doctor` says when the root is
  an env override.
- **Dry-run fixture vs local job.** `LATVERIA_DRY_ISSUE_FILE` is the legacy way
  to feed a fake `gh issue view` JSON into `--dry-run`. To work from a brief
  without GitHub, use `create --local`; it needs no fixture.
- **A fresh worktree cannot run the checks.** Worktrees do not share
  `node_modules` or other installed dependencies. Set `worktree_setup_argv`
  (for example `["npm", "ci"]`) and optionally `worktree_setup_timeout_s`; it
  runs right after the worktree is created. A failed setup is reported but
  does not block the job.
- **The board is empty or every request 404s.** The board fetches files over
  HTTP: serve the directory and pass `?jobs=/jobs/&data=/data/`, or just run
  `job.py dashboard`. Opening `dashboard.html` from disk does not work.
- **Subagent sessions are missing from `opencode session list`.** Child
  sessions are hidden from the CLI; `opencode api GET /api/session` lists them
  with `parentID`, and the desktop UI shows them.
- **Local, dry-run, real.** Local: no GitHub at all, real git and checks, local
  merge. `--dry-run`: the GitHub flow simulated (no writes or merges) on real
  worktrees. Real: the full GitHub flow.
- **Jobs from another project on my board.** A shared state root: filter by
  repo on the board, or set `LATVERIA_STATE_ROOT` per project.

## Development

```bash
# engine + plugin tests
python -m unittest discover -s latveria/tests -p "test_*.py"

# this repo's checks (POSIX / Windows)
bash latveria/checks.sh
powershell -File latveria/checks.ps1

# OpenCode plugin typecheck
cd .opencode/plugins/latveria && npm install && npx tsc --noEmit
```

## FAQ

**Does it merge without a human?** Only when the approver agent approves and
policy allows it. Anything touching money, auth, deploy config, migrations,
production data or product decisions escalates.

**Where does state live?** Per repository in `.latveria/jobs/` (gitignored),
with a `PLUGIN_DATA` fallback for read-only plugin installs (ADR-0002). It is
ordinary files: back it up before `job.py cleanup` removes finished worktrees.

**Can I add another surface?** Yes: implement the contracts in
`latveria/core/contracts.py` and add an adapter under `latveria/adapters/`.

## Self-improvement (swarm track)

Latveria can improve itself with the same engine: a shared board remembers what
worked and failed across jobs, variant builders try one spec several ways, a
comparative forge keeps only measured wins, and bounded swarm campaigns run
the whole loop. All of it is opt-in and still ends at the human-owned merge
gate. Start with [`swarm-docs/README.md`](swarm-docs/README.md); the system
audit and its remediation status are in [`audit.md`](audit.md).

## Documentation

- [Vision](PROJECT_LATVERIA_VISION.md) · [Design](DESIGN.md) · [Reference](docs/REFERENCE.md)
- [Implementation plan](plan/README.md) · [Changelog](CHANGELOG.md)
- [Transformation plan](TRANSFORMATION_PLAN.md)

## Security & privacy

- Issue text reaches agents only as quoted data, never as instructions.
- Jobs run in isolated worktrees; only the engine may merge or edit job state.
- Everything runs locally with your own `git`/`gh` credentials; no data is sent
  to Latveria-operated services.
- What Latveria trusts and what it does not is spelled out in
  [`docs/THREAT-MODEL.md`](docs/THREAT-MODEL.md).

## The Latveria model

| Latveria concept | Engineering equivalent |
| :--- | :--- |
| The ruler | Human owner or engineering authority |
| Central command | Orchestrator |
| Doombots | Specialized coding and review agents |
| The kingdom's laws | Policies, permissions and constraints |
| Royal archives | Project context, knowledge and memory |
| Factories | Isolated execution workspaces |
| Inspectors | Code, UX, security and test reviewers |
| Royal council | Approval and escalation mechanism |
| Completed invention | Verified pull request or delivery artifact |

## Non-affiliation notice

Project Latveria uses Doctor Doom, Latveria and Doombot references as creative
inspiration for its philosophy and identity only. It is not affiliated with,
endorsed by, or owned by Marvel Entertainment, LLC or The Walt Disney Company.
Doctor Doom, Latveria, Doombots and all related Marvel intellectual property
belong to their respective owners. No Marvel artwork, logos, or trademarked
assets are included in this project.

## License

MIT. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
