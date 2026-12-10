# Project Latveria

**A world where software builds itself.**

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

- A failed gate blocks review; reviewers are independent of the builder.
- Risky or ambiguous work escalates to a human with a concrete decision to make.
- Job state lives in files and survives interrupted sessions.

## Status

Early development (M1). The repository currently contains the plugin scaffold,
rules, design and implementation plan; the engine and agents are implemented in
Phases 04–06 of [`plan/`](plan/README.md).

## Requirements

- Google Antigravity (first surface; OpenCode V2 support planned in Phase 07)
- Python 3.10+
- `git` and the GitHub CLI (`gh`), authenticated
- `bash` (Git Bash on Windows) for the checks script, or a configured
  `checks_command`

## Install (local development)

Antigravity:

```bash
agy plugin validate ./
agy plugin install ./
agy plugin list
```

Or copy this folder into `.agents/plugins/latveria/` (workspace) or
`~/.gemini/config/plugins/latveria/` (global).

OpenCode: planned for Phase 07 (`.opencode/plugins/latveria/`).

## Quick start (when M1 lands)

1. Create the labels `latveria`, `latveria:needs-info`, `latveria:needs-human`.
2. Open an issue and label it `latveria`.
3. Run `/latveria run` (drain the queue) or `/latveria run <n>` (one issue).
4. Merge the PR to approve, or give feedback / reject from the same command.

## Documentation

- [Vision](PROJECT_LATVERIA_VISION.md) — philosophy, lifecycle, principles.
- [Design](DESIGN.md) — architecture, engine, state model, security.
- [Implementation plan](plan/README.md) — phase-wise roadmap.
- [Transformation plan](TRANSFORMATION_PLAN.md) — migration blueprint.

## Security & privacy

- Issue text reaches agents only as quoted data, never as instructions.
- Jobs run in isolated worktrees; only the engine may merge or edit job state.
- Everything runs locally with your own `git`/`gh` credentials; no data is sent
  to Latveria-operated services.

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
