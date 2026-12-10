# Rebrand Map — Canonical Terminology

Status: **authoritative** from Phase 02 onward. Every phase, file, prompt,
config, dashboard string and doc uses these names. When a later phase needs a
name, take it from here; do not invent variants.

## 1. Product & command names

| Concept | Upstream name | Project Latveria name |
| :--- | :--- | :--- |
| Product / plugin | Software Factory (`factory`) | **Project Latveria** (`latveria`) |
| Runtime directory | `factory/` | `latveria/` |
| Slash command / skill | `/factory` | `/latveria` |
| GitHub queue label | `factory` | `latveria` |
| Needs-info label | `factory:needs-info` | `latveria:needs-info` |
| Needs-human label | `factory:needs-human` | `latveria:needs-human` |
| Job branch prefix | `factory/<job-id>` | `latveria/<job-id>` |
| Worktree directory | `.worktrees/<job-id>` | `.worktrees/<job-id>` (unchanged) |
| Dashboard title | `Software Factory` | `Project Latveria — Command Board` |

## 2. Runtime naming contract

| Thing | Name | Notes |
| :--- | :--- | :--- |
| Plugin id / manifest `name` | `latveria` | lowercase kebab-case, globally unique |
| Display name | `Project Latveria` | never prefixed with Antigravity/Gemini/Claude/Cursor |
| Orchestrator skill | `skills/latveria/SKILL.md` | frontmatter `name: latveria` must match folder |
| Engine entry points | `latveria/bin/job.py`, `gate.py`, `route.py` | invoked with `python` / `sys.executable` |
| Job state root | per ADR-0002 (Phase 05) | default per-repo `.latveria/`; fallback `PLUGIN_DATA` |
| Job folders | `<state>/<job-id>/` | job id `<nnn>-<slug>` |
| Worktrees | `.worktrees/<job-id>/` | gitignored |
| Branch prefix | `latveria/<job-id>` | one branch per job |
| Bot comment marker | `<!-- latveria -->` | never the upstream marker |
| Environment variables | `LATVERIA_*` | never `FACTORY_*` or `CLAUDE_*` |
| OpenCode plugin package | `latveria-opencode` (X7) | or `@latveria/opencode-plugin` |
| Dashboard | `latveria/dashboard.html` | title "Project Latveria — Command Board" |

## 3. Agent roster

| Role | Agent name | Model tier |
| :--- | :--- | :--- |
| Intake | `latveria-intake` | `pro` |
| Spec writer | `latveria-spec` | `pro` |
| Builder | `latveria-builder` | `pro` |
| Code reviewer | `latveria-review-code` | `flash` (fallback `inherit`) |
| Security reviewer | `latveria-review-security` | `pro` |
| UX reviewer | `latveria-review-ux` | `inherit` |
| UI reviewer | `latveria-review-ui` | `flash` |
| Approver | `latveria-approver` | `pro` |

## 4. Model tier vocabulary

Surface-neutral tiers used in all Latveria docs and configs:

- `pro` — strongest model; default for intake, spec, builder, security review, approver.
- `flash` — fast/cheap; first pass for code and UI review.
- `inherit` — use the session's current model (UX review, flexible contexts).
- `flash_lite` — cheapest; trivial checks only.

Concrete model IDs are mapped **per surface adapter** (Antigravity model list;
OpenCode `provider/model`), never hardcoded in agent prompts.

## 5. Vision vocabulary

Metaphor → engineering meaning (vision §4):

| Latveria concept | Engineering equivalent |
| :--- | :--- |
| The ruler | Human owner or engineering authority |
| Central command | Orchestrator |
| Doombots | Specialized coding and review agents |
| The kingdom's laws | Policies, permissions, and constraints |
| Royal archives | Project context, knowledge, and memory |
| Factories | Isolated execution workspaces |
| Inspectors | Code, UX, security, and test reviewers |
| Royal council | Approval and escalation mechanism |
| Completed invention | Verified pull request or delivery artifact |

Guidance: use the metaphor in user-facing docs, dashboard labels and job
narratives; keep **code identifiers plain-engineering** (`reviewers`, `approve`,
`needs-human`) so the metaphor never obscures the mechanics.

## 6. Prohibited legacy terms and whitelist

Prohibited in all shipped files (plugin manifests, skills, agents, rules,
engine, dashboard, README, configs):

`factory` (as product, command, path, label or marker), `Software Factory`,
`ZazenCodes`, `Anthropic`, `Claude` / `Claude Code`, and vendor model names used
as tiers (`Fable`, `Opus`, `Sonnet`, `Haiku`).

Allowed **only** in:

- `plan/**` — historical planning and execution records.
- `TRANSFORMATION_PLAN.md`, `PROJECT_LATVERIA_VISION.md` — governing documents.
- git history (`9ddd723` audit snapshot) — not distributed.

Reason: audit trail and history. They must never appear in the distributed
plugin or its docs.

## 7. Verification sweep

Run from the repo root (PowerShell equivalent of the planned `rg` command):

```powershell
Get-ChildItem -Recurse -File |
  Where-Object { $_.FullName -notmatch '\\plan\\' -and $_.FullName -notmatch '\\.git\\' -and
                 $_.Name -notin @('TRANSFORMATION_PLAN.md','PROJECT_LATVERIA_VISION.md') } |
  Select-String -Pattern 'factory|zazencodes|anthropic|claude|fable|opus|sonnet|haiku' -AllMatches
```

Policy: **zero** hits outside the whitelist above. Re-run before every release
(Phase 10 CI).
