# Phase 03 — Antigravity Plugin Scaffold

**Milestone:** M1 Plugin MVP · **Effort:** S–M · **Depends on:** 02 · **Serves:** TP Phase 3, vision §3 (product identity)

---

## Goal

Turn the rebranded repository into a structurally valid Antigravity plugin
that the loader recognizes, with a manifest, logo, rules, and a validated
skeleton before any agent or engine work lands.

## Prerequisites

- Phase 02 complete (no upstream names anywhere).
- Antigravity installed, `agy` CLI available.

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

- [ ] Create every directory. `plan/` stays in the repo but is not a plugin component.

### W2 — `plugin.json` (ADR-free, follow docs)

Use only supported fields from the official schema
(`https://antigravity.google/schemas/v1/plugin.json`). TP §3.1 lists the core
fields; the current schema also supports `$schema`, `skills`, `license`,
`keywords`, and `extensions`:

- [ ] `"$schema": "https://antigravity.google/schemas/v1/plugin.json"` (editor validation).
- [ ] `"name": "latveria"` (lowercase kebab-case, globally unique).
- [ ] `"displayName": "Project Latveria"`.
- [ ] `"description"`: 1–2 sentences, 120–160 chars, no leading "Antigravity/Gemini/Claude/Cursor".
- [ ] `"version": "0.1.0"`.
- [ ] `"logo": "assets/logo.svg"`.
- [ ] `"suggestedPrompts"`: exactly 3 actionable prompts, e.g.
  - "Run the Latveria queue and summarize what each job needs from me."
  - "Take GitHub issue #<n> from intake to a verified pull request."
  - "Show the Command Board status of all active jobs."
- [ ] `"author": { "name": "..." }`, `"homepage"`, `"repository"`, `"license"`, `"keywords"` once URLs exist (placeholders are acceptable locally; required for Marketplace in Phase 10).
- [ ] Do **not** add unsupported top-level keys (silently dropped).

### W3 — `assets/logo.svg`

- [ ] 1:1 square, ≥ 128×128 viewBox, transparent background, ~10% margin.
- [ ] Legible on light and dark themes (test both); Doom/Latveria-inspired but original (mask/crest/green-gold-black palette or equivalent), no Marvel artwork.
- [ ] No text smaller than legible at 32px.

### W4 — Early validation checkpoint (ADR-0003 if needed)

- [ ] Run `agy plugin validate ./` on the skeleton.
- [ ] Confirm the loader accepts the `latveria/` runtime directory. If it emits warnings for non-component files under `--strict`, record ADR-0003 and relocate the runtime to `scripts/latveria/` (a documented component dir that preserves helper scripts).
- [ ] Confirm `skills/latveria/SKILL.md` frontmatter `name` matches its folder (`latveria`).
- [ ] Plan for multi-tool coexistence: from Phase 07 the repo will also contain `.opencode/` and `opencode.jsonc`. Antigravity safely ignores other-tool files but warns on them; record the expected warnings and the filtered CI command now so the `--strict` policy is unambiguous.

### W5 — Documentation skeleton

- [ ] Rewrite `README.md`: what Latveria is, install, quick start, requirements, privacy/security note, non-affiliation notice, links to vision/design.
- [ ] Rewrite `DESIGN.md`: architecture overview pointing at the vision's layers (core, capabilities, adapters) and the current engine.
- [ ] Draft `rules/AGENTS.md` (final content in Phase 04).

## Deliverables

- Valid plugin skeleton with manifest, logo, rules placeholder, README/DESIGN
- `plan/decisions/ADR-0003-runtime-location.md` (if relocation was needed)

## Exit criteria

- [ ] `agy plugin validate ./` exits 0 errors.
- [ ] Manifest is schema-valid and contains no unsupported keys.
- [ ] Logo renders legibly in both themes.
- [ ] Runtime directory location decided and recorded.
- [ ] README/DESIGN describe Project Latveria with zero upstream references.
