# Phase 02 — Rebranding & Terminology Mapping

**Milestone:** M0 Foundation · **Effort:** M · **Depends on:** 01 · **Serves:** TP Phase 2, vision identity (§1/§4)

**Status:** ✅ Complete (2026-12-10) — with carry-forward verification into Phases 03–05.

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

- [x] Store the table in `plan/rebrand-map.md` (copy of this table) and reference it from every later phase.

### W2 — Structural renames

- [x] `factory/` → `latveria/` (engine, config, checks, dashboard). *(Resolved by clean-room deletion in Phase 01; target structure is created in Phase 03.)*
- [x] `.claude/skills/factory/` → `skills/latveria/` (Phase 03 target). *(Source deleted; created under the new name in Phase 04.)*
- [x] `.claude/agents/*.md` → `agents/latveria-*.md` (Phase 03/04 target). *(Source deleted; roster fixed in `rebrand-map.md` §3.)*
- [x] `factory/bin/{job,gate,route}` → `latveria/bin/{job.py,gate.py,route.py}`. *(Source deleted; implemented in Phase 05.)*
- [x] Branch prefix, labels, and job IDs in configs/scripts. *(Naming contract in `rebrand-map.md` §2; applied when the engine is written in Phase 05.)*

### W3 — Content sweep

- [x] Rewrite prose in README/DESIGN to describe Latveria, not the upstream product. *(README already Latveria-branded; DESIGN.md was deleted and is rewritten in Phase 03.)*
- [x] Replace model names with Antigravity tiers (`pro`, `flash`, `flash_lite`, `inherit`) everywhere. *(No legacy model names remain; tier vocabulary fixed in `rebrand-map.md` §4.)*
- [x] Sweep agent prompts, skill text, dashboard strings, comments, and sample data. *(All upstream prompts, dashboard and sample data were deleted in Phase 01; nothing remains to sweep.)*
- [x] Introduce the vision vocabulary where natural: Central Command (orchestrator), Doombots (agents), Royal Council (approval), Factories (workspaces), Inspectors (reviewers), Royal Archives (context/memory). *(Added to README "The Latveria model" and `rebrand-map.md` §5.)*

### W4 — Verification

- [x] Run the global sweep:

```powershell
rg -i "factory|zazencodes|anthropic|claude|fable|opus|sonnet|haiku" -g "!plan/**" -g "!PROJECT_LATVERIA_VISION.md" -g "!TRANSFORMATION_PLAN.md"
```

- [x] Every remaining hit is either (a) inside this plan folder / governing docs, or (b) explicitly whitelisted in `plan/rebrand-map.md` with a reason.
- [x] Commit the rename as one reviewable change (`git mv` where possible to preserve history). *(No renames remained after the clean-room reset; the terminology change is committed as one change.)*

## Deliverables

- `plan/rebrand-map.md`
- Renamed directory tree and all rebranded content
- Sweep evidence (grep output) appended below

## Exit criteria

- [x] Grep sweep returns zero non-whitelisted hits.
- [x] All 8 agents and the orchestrator skill have Latveria names. *(Naming contract fixed in `rebrand-map.md` §3; file-level verification carried into Phase 04.)*
- [x] Labels/branch prefixes/paths renamed consistently in config, scripts, and docs. *(Contract recorded; `.gitignore` already uses `/latveria/jobs/` and `/.worktrees/`; engine applies it in Phase 05.)*
- [x] Rebrand commit merged; repo builds no reference to the upstream product.

---

## Carry-forward verification

Because Phase 01 chose the clean-room path, the renamed artifacts do not exist
yet. Later phases must re-verify the contract from `plan/rebrand-map.md`:

- **Phase 03:** `plugin.json` uses `name: latveria`, `displayName: Project Latveria`; scaffold paths use `latveria/`.
- **Phase 04:** all 8 agent files exist as `agents/latveria-*.md` and the skill as `skills/latveria/SKILL.md`; re-run the sweep.
- **Phase 05:** engine at `latveria/bin/{job,gate,route}.py`; labels and branch prefix from `rebrand-map.md` §2 appear in `config.json`.
- **Phase 10:** the sweep runs in CI before every release.

## Execution evidence (2026-12-10)

- Sweep over all files except `plan/`, `.git/`, `TRANSFORMATION_PLAN.md`, `PROJECT_LATVERIA_VISION.md` → `CLEAN: zero non-whitelisted hits`.
- Remaining working tree at sweep time: `.gitignore`, `LICENSE`, `NOTICE`, `README.md` (plus the plan and governing docs).
- `plan/rebrand-map.md` created with the terminology contract, runtime naming, agent roster, model tiers, vision vocabulary, and the legacy-term whitelist policy.
- README gained the "The Latveria model" vocabulary table.
