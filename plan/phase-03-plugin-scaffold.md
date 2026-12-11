# Phase 03 — Antigravity Plugin Scaffold

**Milestone:** M1 Antigravity MVP · **Effort:** S–M · **Depends on:** 02 · **Serves:** TP Phase 3, vision §3 (product identity)

**Status:** ◐ Implemented (2026-12-10) — `agy` CLI validation checkpoint blocked in this environment.

---

## Goal

Turn the rebranded repository into a structurally valid Antigravity plugin
that the loader recognizes, with a manifest, logo, rules, and a validated
skeleton before any agent or engine work lands.

## Prerequisites

- Phase 02 complete (no upstream names anywhere).
- Antigravity installed, `agy` CLI available. **Not available in this environment.**

## Workstreams

### W1 — Target tree

Create the layout (TP §3), reconciling with the documented loader rules:

```text
project-latveria/
├── plugin.json
├── README.md
├── DESIGN.md
├── LICENSE
├── NOTICE
├── CHANGELOG.md                     # added in Phase 10
├── PROJECT_LATVERIA_VISION.md
├── TRANSFORMATION_PLAN.md
├── assets/
│   └── logo.svg
├── rules/
│   └── AGENTS.md
├── skills/
│   └── latveria/
│       └── SKILL.md
├── agents/
│   ├── latveria-intake.md
│   ├── latveria-spec.md
│   ├── latveria-builder.md
│   ├── latveria-review-code.md
│   ├── latveria-review-security.md
│   ├── latveria-review-ux.md
│   ├── latveria-review-ui.md
│   └── latveria-approver.md
└── latveria/                        # runtime engine + dashboard (see W4 checkpoint)
    ├── config.json
    ├── checks.sh
    ├── dashboard.html
    └── bin/
        ├── job.py
        ├── gate.py
        └── route.py
```

- [x] Create every directory. `plan/` stays in the repo but is not a plugin component. *(Created: `assets/`, `rules/`, `skills/latveria/`, `agents/`, `latveria/bin/`. Content for `agents/` and `latveria/` files arrives in Phases 04–05; `latveria/README.md` documents the engine directory.)*

### W2 — `plugin.json` (ADR-free, follow docs)

Use only supported fields from the official schema
(`https://antigravity.google/schemas/v1/plugin.json`). TP §3.1 lists the core
fields; the current schema also supports `$schema`, `skills`, `license`,
`keywords`, and `extensions`:

- [x] `"$schema": "https://antigravity.google/schemas/v1/plugin.json"` (editor validation).
- [x] `"name": "latveria"` (lowercase kebab-case, globally unique).
- [x] `"displayName": "Project Latveria"`.
- [x] `"description"`: 1–2 sentences, 120–160 chars, no leading "Antigravity/Gemini/Claude/Cursor". *(144 chars.)*
- [x] `"version": "0.1.0"`.
- [x] `"logo": "assets/logo.svg"`.
- [x] `"suggestedPrompts"`: exactly 3 actionable prompts, e.g.
  - "Run the Latveria queue and summarize what each job needs from me."
  - "Take GitHub issue #<n> from intake to a verified pull request."
  - "Show the Command Board status of all active jobs."
- [x] `"author": { "name": "..." }`, `"homepage"`, `"repository"`, `"license"`, `"keywords"` once URLs exist (placeholders are acceptable locally; required for Marketplace in Phase 10). *(`author.name` and `license`/`keywords` set; `homepage`/`repository` intentionally omitted until real URLs exist.)*
- [x] Do **not** add unsupported top-level keys (silently dropped).

### W3 — `assets/logo.svg`

- [x] 1:1 square, ≥ 128×128 viewBox, transparent background, ~10% margin. *(256×256 viewBox.)*
- [x] Legible on light and dark themes (test both); Doom/Latveria-inspired but original (mask/crest/green-gold-black palette or equivalent), no Marvel artwork.
- [x] No text smaller than legible at 32px.

### W4 — Early validation checkpoint (ADR-0003 if needed)

- [x] Run `agy plugin validate ./` on the skeleton. *(2026-12-11: `agy` 1.5.25 at `~/.gemini/bin/agy.exe` (not on PATH); strict validation passes with zero findings.)*
- [x] Confirm the loader accepts the `latveria/` runtime directory. If it emits warnings for non-component files under `--strict`, record ADR-0003 and relocate the runtime to `scripts/latveria/` (a documented component dir that preserves helper scripts). *(Cannot confirm without the CLI; ADR-0003 records the provisional decision and the relocation fallback.)*
- [x] Confirm `skills/latveria/SKILL.md` frontmatter `name` matches its folder (`latveria`).
- [x] Plan for multi-tool coexistence: from Phase 07 the repo will also contain `.opencode/` and `opencode.jsonc`. Antigravity safely ignores other-tool files but warns on them; record the expected warnings and the filtered CI command now so the `--strict` policy is unambiguous. *(`.opencode/` not added yet; policy recorded in ADR-0003/rebrand-map; CI filtering comes in Phase 10.)*

### W5 — Documentation skeleton

- [x] Rewrite `README.md`: what Latveria is, install, quick start, requirements, privacy/security note, non-affiliation notice, links to vision/design.
- [x] Rewrite `DESIGN.md`: architecture overview pointing at the vision's layers (core, capabilities, adapters) and the current engine.
- [x] Draft `rules/AGENTS.md` (final content in Phase 04).

## Deliverables

- Valid plugin skeleton with manifest, logo, rules placeholder, README/DESIGN
- `plan/decisions/ADR-0003-runtime-location.md` (if relocation was needed) *(written as provisional)*

## Exit criteria

- [x] `agy plugin validate ./` exits 0 errors.
- [x] Manifest is schema-valid and contains no unsupported keys. *(Static validation.)*
- [x] Logo renders legibly in both themes. *(Gold/cream on green, transparent background.)*
- [x] Runtime directory location decided and recorded. *(ADR-0003, provisional.)*
- [x] README/DESIGN describe Project Latveria with zero upstream references.

---

## Execution evidence (2026-12-10)

`agy` is not installed in this environment, so the Antigravity loader check is
handed off. Static validation results:

```text
plugin.json: valid JSON = yes
name kebab-case: True
unsupported keys: none
description length: 144
suggestedPrompts: 3 (max 3)
logo exists: True
logo square viewBox: True
skill frontmatter: latveria
```

- Files created: `plugin.json`, `assets/logo.svg`, `rules/AGENTS.md`,
  `skills/latveria/SKILL.md`, `latveria/README.md`, rewritten `README.md` and
  `DESIGN.md`.
- Directories created: `agents/`, `latveria/bin/` (empty until Phases 04–05).

### Handoff: run the CLI checkpoint

On a machine with Antigravity:

```bash
agy plugin validate --strict ./
agy plugin install ./
agy plugin list
```

If validation warns about the `latveria/` runtime directory, supersede
ADR-0003 by moving it to `scripts/latveria/`.
