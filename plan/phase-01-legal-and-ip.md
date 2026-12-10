# Phase 01 — Legal, Licensing & IP Compliance

**Milestone:** M0 Foundation · **Effort:** M · **Depends on:** nothing · **Serves:** vision §2/§6 (trustworthy foundation), TP Phase 1

**Status:** ✅ Complete (2026-12-10)

---

## Goal

Make the repository legally clean before any code is written or modified:
choose the license path, remove upstream GPL/trademarked material, add the
non-affiliation disclaimer, and record the decision.

## Prerequisites

- Read `LICENSE`, `README.md`, `DESIGN.md`, `INSTALL.md` of the upstream import.
- Confirm no personal/customer data exists in `examples/jobs/` before deleting it.

## Workstreams

### W1 — License path decision (ADR-0001)

- [x] Inventory what is GPLv3: `LICENSE`, `README.md`, `DESIGN.md`, `INSTALL.md`, `factory/bin/{job,gate,route}`, `factory/checks.sh`, `factory/dashboard.html`, `.claude/skills/factory/**`, `.claude/agents/*.md`, `examples/jobs/**`.
- [x] Evaluate both paths from TP §1.1:
  - **Path A (recommended):** clean-room reimplementation → MIT (fallback Apache-2.0).
  - **Path B:** GPLv3 derivative with `NOTICE`, retained headers, published modifications.
- [x] Write `plan/decisions/ADR-0001-license-path.md` with context, options, decision, consequences.
- [x] Record the chosen SPDX identifier for `plugin.json` (`license`) and `LICENSE`.

> Path B is fully legitimate but constrains how Latveria can later be
> distributed (Marketplace terms, commercial use). Path A costs more upfront
> work but matches the vision of an original framework.

### W2 — Safety net before deletion

- [x] `git init -b main` and commit the untouched upstream state (local only, not pushed) so every deletion is reviewable.
- [x] Create `.gitignore` draft (`/latveria/jobs/`, `/.worktrees/`, `__pycache__/`, `*.pyc`, `.venv/`).

### W3 — Clean-room extraction (Path A) or derivative labeling (Path B)

**Path A:**

- [x] Read upstream code only to extract *requirements*: list behaviors (queue scan, job state machine, gate, routing, dashboard fields) in `plan/cleanroom-notes.md` **in your own words**, without copying code.
- [x] Delete upstream files: `LICENSE`, `factory/`, `.claude/`, `docs/`, `examples/`, `INSTALL.md`, `README.md`, `DESIGN.md`.
- [x] Keep `PROJECT_LATVERIA_VISION.md`, `TRANSFORMATION_PLAN.md`, and this `plan/` folder.
- [x] Add a new `LICENSE` (MIT or Apache-2.0) with Project Latveria copyright.

**Path B:** (not taken)

- [ ] Keep GPLv3 `LICENSE`; add `NOTICE` crediting upstream and listing modifications.
- [ ] Retain GPLv3 headers on modified files; publish corresponding source per GPLv3.

### W4 — Trademark & promotional asset scrub

- [x] Delete `docs/assets/zazencodes-banner.png` and `docs/assets/software-factories-guide-promo.png` (before deleting `docs/` entirely).
- [x] Remove `ZazenCodes`, `zazencodes.com`, newsletter/YouTube/course links from `README.md`, `DESIGN.md`, comments.
- [x] Delete `INSTALL.md` (Claude Code specific) and `examples/jobs/`.
- [x] Remove `Anthropic`, `Claude`, `Claude Code`, `Fable`, `Opus`, `Sonnet`, `Haiku` brand/model names from configs, prompts, scripts, HTML.
- [x] Verify with a case-insensitive grep (should return nothing outside this plan folder):

```powershell
rg -i "zazencodes|anthropic|claude|fable|opus|sonnet|haiku" -g "!plan/**" -g "!TRANSFORMATION_PLAN.md" -g "!PROJECT_LATVERIA_VISION.md"
```

### W5 — IP disclaimer & legal hygiene

- [x] Add the non-affiliation notice to `README.md` and a `NOTICE` file: Doctor Doom / Latveria / Doombot references are creative inspiration only, not affiliated with or owned by Marvel.
- [x] Confirm the project does not ship Marvel artwork, logos, or trademarked assets (text references only).
- [x] Schedule counsel review before public release (record in ADR-0001 consequences).

## Deliverables

- `plan/decisions/ADR-0001-license-path.md`
- `plan/cleanroom-notes.md` (Path A) or `NOTICE` + retained headers (Path B)
- New `LICENSE`, `NOTICE`, updated `README.md` disclaimer
- Upstream tree removed

## Exit criteria

- [x] License path recorded in an ADR and reflected in `LICENSE`.
- [x] No upstream GPL files remain (Path A) or GPL obligations are documented (Path B).
- [x] The trademark grep returns zero disallowed hits.
- [x] `README.md` and `NOTICE` contain the non-affiliation disclaimer.
- [x] Initial upstream-state commit exists for audit; deletions are committed separately.

---

## Execution evidence (2026-12-10)

- Safety-net snapshot commit: `9ddd723` — 68 files, untouched upstream state.
- Legal reset commit: `d943829` — 54 files changed, 4,673 deletions; upstream `factory/`, `.claude/`, `docs/`, `examples/`, `LICENSE`, `INSTALL.md`, `README.md`, `DESIGN.md` removed; new `LICENSE` (MIT), `NOTICE` and `README.md` added.
- Plan evidence commit: `6bb10ea` — `ADR-0001` and `cleanroom-notes.md`.
- Trademark sweep: `Select-String` over every remaining file except `plan/`, `TRANSFORMATION_PLAN.md`, `PROJECT_LATVERIA_VISION.md` → `CLEAN: zero disallowed hits`.
- Remaining working tree: `.git/`, `.gitignore`, `LICENSE`, `NOTICE`, `README.md`, `PROJECT_LATVERIA_VISION.md`, `TRANSFORMATION_PLAN.md`, `plan/`.
- SPDX identifier: `MIT`; copyright line: `Copyright (c) 2026 The Project Latveria Authors` (replace with a legal entity before release if desired).
- Counsel review is recorded in ADR-0001 as a prerequisite for public/commercial release (not yet performed).
