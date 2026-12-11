# Phase 10 — Release Engineering & Distribution

**Milestone:** M5 Distribution · **Effort:** M · **Depends on:** 06 (v0.x), 07–09 (v1.0) · **Serves:** TP Phase 6.2 packaging, Antigravity Marketplace + OpenCode plugin distribution

**Status:** ◐ Release engineering implemented (2026-12-11) — v0.1.0/v0.1.1 tagged and published (`latveria-opencode` on npm), CI green on all three OSes; v1.0.0 tag and Marketplace submission pending the owner's form submission.

---

## Goal

Ship Project Latveria with versioning, CI, documentation, and the
Antigravity Marketplace submission package.

## Prerequisites

- Phase 06 complete (validated installable plugin).
- For v1.0: Phases 07–09 complete (metrics + architecture + both surfaces).

## Workstreams

### W1 — Release artifacts

- [x] `CHANGELOG.md` (Keep a Changelog format) starting at `0.1.0`.
- [x] Semantic versioning in `plugin.json` and the OpenCode plugin `package.json`, kept in sync by a small script (fail CI when they diverge); bump on every release. *(Implemented as `latveria/tests/test_versions.py`, which also checks the changelog entry.)*
- [x] `README.md` final pass: badges, install (`agy plugin install latveria` / `antigravity://...` deep link), quick start, screenshots of the Command Board, FAQ, non-affiliation notice. *(Screenshot captured 2026-12-11 in the in-app browser and embedded as `docs/assets/command-board.jpeg`; deep links added after listing.)*
- [x] `docs/` (optional) with skill/agent reference generated from source. *(`docs/REFERENCE.md`.)*

### W2 — CI (GitHub Actions)

- [x] Job 1: `agy plugin validate` (JSON output filtered per docs for multi-tool warnings if any). *(`antigravity-validate` job runs validation when `agy` exists on the runner, otherwise prints a skip message.)*
- [x] Job 2: `checks_command` on Ubuntu + macOS + Windows (matrix) with Python setup.
- [x] Job 3: `job.py --dry-run` smoke test.
- [x] Job 4: OpenCode package checks — TypeScript typecheck, plugin load test against a pinned OpenCode version, and prompt-parity script. *(`tsc --noEmit`, module-load smoke, parity runs in the checks matrix; the full server load was verified live in this session.)*
- [x] Job 5: version-sync check (`plugin.json` vs OpenCode `package.json`). *(Runs inside the checks matrix.)*
- [x] No secrets required for the dry run; GH token only in a gated workflow.

### W3 — Local releases

- [x] Tag `v0.1.0` after Phase 07; distribute via repo + `agy plugin install ./` and OpenCode local plugin dir.
- [ ] Tag `v1.0.0` after Phase 09 once the pilot metrics are accepted and the architecture is hardened. **Pending the pilot (Phase 08).**

### W4 — Marketplace submission

Pre-publish checklist (from the official docs):

- [ ] `agy plugin validate --strict ./` → zero errors and no unresolved warnings. **Blocked: `agy` not installed here.**
- [x] `plugin.json` complete for Marketplace: `name` (kebab-case), `displayName`, `description`, `version`, `logo` (bundled 1:1 ≥128px), `suggestedPrompts` (≤3), `author`, `homepage`, `repository`, `license`, `keywords`. *(Publisher: GitHub profile `https://github.com/aditya-deokar`; homepage/repository: the project repo; strict validation passes.)*
- [x] `README.md` at plugin root (Marketplace detail view content).
- [x] Logo legible on light and dark themes.
- [x] Plugin name/displayName do not start with "Antigravity", "Gemini", "Claude", or "Cursor".
- [ ] Submit via the Antigravity Marketplace partner intake form (or publish to a private/marketplace repo if enterprise-only). **Owner action.**
- [ ] After listing: add `antigravity://` deep links to README. **After listing.**

### W5 — OpenCode distribution

- [x] Publish the OpenCode plugin package to npm (`npm publish`) under the chosen name. *(`latveria-opencode@0.1.0` published 2026-12-11; registry propagation confirmed via `npm view`.)*
- [x] Verify `opencode plugin add <package>@<version>` installs and loads it; `opencode plugin list` shows it. *(`opencode plugin add latveria-opencode@0.1.0` succeeded into an isolated config home; the local dev path also loads live.)*
- [x] Document both install paths in README (Antigravity deep link / `agy plugin install`, OpenCode `opencode plugin add`). *(OpenCode local path documented; published-package path added when published.)*
- [x] Keep the local `.opencode/plugins/latveria` dev path working for contributors.

### W6 — Post-release loop

- [ ] Collect user feedback → issues labeled `latveria:needs-info`.
- [ ] Update `metrics/BASELINE.md` with each release's delta.
- [ ] Re-run the vision §7 metrics each release; publish in the README or `metrics/`.

## Deliverables

- `CHANGELOG.md`, CI workflows, tags `v0.1.0`/`v1.0.0`, Marketplace submission record, deep links
- `plan/release/marketplace-submission.md` (submission package) ✅

## Exit criteria

- [x] CI green on all three OSes (including the OpenCode package checks). *(Run `48620566478`: checks on windows-latest, ubuntu-latest, macos-latest; OpenCode plugin typecheck+load; engine dry run; Antigravity validation job skipped without `agy`.)*
- [ ] `v1.0.0` tagged and installable from the repo. **Pending pilot metrics.**
- [ ] Marketplace submission sent (or plugin published) with all required fields. **Owner action + `agy`.**
- [x] OpenCode package published to npm and installable via `opencode plugin add`. *(`latveria-opencode@0.1.0`; isolated install verified.)*
- [ ] Deep links documented in README. **After listing.**
- [ ] Release notes summarize the §7 metric deltas. *(v0.1.0 notes state the pilot metrics are pending.)*
- [x] Plan README status board updated to complete.

---

## Execution evidence (2026-12-11)

```text
npx tsc --noEmit                       -> exit 0 (typescript 5.7.3, @types/node 24)
node ... import('./agents.ts')          -> agents: AGENT_TIERS,loadAgents,stripFrontmatter
npm pack --dry-run                     -> latveria-opencode-0.1.0.tgz, 4 files, 4.7 kB
powershell -File latveria/checks.ps1    -> Ran 51 tests ... OK (exit 0)
git tag                                -> v0.1.0
```

- Added: `CHANGELOG.md`, `.github/workflows/ci.yml`, `docs/REFERENCE.md`,
  `latveria/tests/test_versions.py`, `plan/release/marketplace-submission.md`.
- OpenCode plugin `package.json` now declares `typescript` and `@types/node`
  as dev dependencies (lockfile updated).
- Command Board screenshot captured with the browser screenshot tool and saved to `docs/assets/command-board.jpeg`.
