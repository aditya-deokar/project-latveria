# Phase 02 — Rebranding & Terminology Mapping

**Milestone:** M0 Foundation · **Effort:** M · **Depends on:** 01 · **Serves:** TP Phase 2, vision identity (§1/§4)

---

## Goal

Replace every upstream identifier with Project Latveria terminology so no
phase after this one has to reason about two names for the same concept.

## Prerequisites

- Phase 01 complete (upstream files removed or relicensed, license chosen).

## Workstreams

### W1 — Canonical terminology map

Adopt the mapping (from TP §2) as the single source of truth:

| Concept | Upstream | Latveria |
| :--- | :--- | :--- |
| Product / plugin | Software Factory (`factory`) | **Project Latveria** (`latveria`) |
| Runtime directory | `factory/` | `latveria/` |
| Slash command / skill | `/factory` | `/latveria` |
| GitHub queue label | `factory` | `latveria` |
| Needs-info label | `factory:needs-info` | `latveria:needs-info` |
| Needs-human label | `factory:needs-human` | `latveria:needs-human` |
| Job branch prefix | `factory/<job-id>` | `latveria/<job-id>` |
| Worktree dir | `.worktrees/<job-id>` | `.worktrees/<job-id>` (unchanged) |
| Intake agent | `intake` (`fable`) | `latveria-intake` (`pro`) |
| Spec agent | `spec-writer` (`opus`) | `latveria-spec` (`pro`) |
| Builder | `builder` (`opus`) | `latveria-builder` (`pro`) |
| Code reviewer | `reviewer-code` (`haiku`/`sonnet`) | `latveria-review-code` (`flash` / `inherit`) |
| Security reviewer | `reviewer-security` (`opus`) | `latveria-review-security` (`pro`) |
| UX reviewer | `reviewer-ux` (`sonnet`) | `latveria-review-ux` (`inherit`) |
| UI reviewer | `reviewer-ui` (`haiku`) | `latveria-review-ui` (`flash`) |
| Approver | `approver` (`opus`) | `latveria-approver` (`pro`) |
| Dashboard title | `Software Factory` | `Project Latveria — Command Board` |

- [ ] Store the table in `plan/rebrand-map.md` (copy of this table) and reference it from every later phase.

### W2 — Structural renames

- [ ] `factory/` → `latveria/` (engine, config, checks, dashboard).
- [ ] `.claude/skills/factory/` → `skills/latveria/` (Phase 03 target).
- [ ] `.claude/agents/*.md` → `agents/latveria-*.md` (Phase 03/04 target).
- [ ] `factory/bin/{job,gate,route}` → `latveria/bin/{job.py,gate.py,route.py}`.
- [ ] Branch prefix, labels, and job IDs in configs/scripts.

### W3 — Content sweep

- [ ] Rewrite prose in README/DESIGN to describe Latveria, not the upstream product.
- [ ] Replace model names with Antigravity tiers (`pro`, `flash`, `flash_lite`, `inherit`) everywhere.
- [ ] Sweep agent prompts, skill text, dashboard strings, comments, and sample data.
- [ ] Introduce the vision vocabulary where natural: Central Command (orchestrator), Doombots (agents), Royal Council (approval), Factories (workspaces), Inspectors (reviewers), Royal Archives (context/memory).

### W4 — Verification

- [ ] Run the global sweep:

```powershell
rg -i "factory|zazencodes|anthropic|claude|fable|opus|sonnet|haiku" -g "!plan/**" -g "!PROJECT_LATVERIA_VISION.md" -g "!TRANSFORMATION_PLAN.md"
```

- [ ] Every remaining hit is either (a) inside this plan folder / governing docs, or (b) explicitly whitelisted in `plan/rebrand-map.md` with a reason.
- [ ] Commit the rename as one reviewable change (`git mv` where possible to preserve history).

## Deliverables

- `plan/rebrand-map.md`
- Renamed directory tree and all rebranded content
- Sweep evidence (grep output) appended below

## Exit criteria

- [ ] Grep sweep returns zero non-whitelisted hits.
- [ ] All 8 agents and the orchestrator skill have Latveria names.
- [ ] Labels/branch prefixes/paths renamed consistently in config, scripts, and docs.
- [ ] Rebrand commit merged; repo builds no reference to the upstream product.
