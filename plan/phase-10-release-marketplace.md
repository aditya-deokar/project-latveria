# Phase 10 — Release Engineering & Distribution

**Milestone:** M5 Distribution · **Effort:** M · **Depends on:** 06 (v0.x), 07–09 (v1.0) · **Serves:** TP Phase 6.2 packaging, Antigravity Marketplace + OpenCode plugin distribution

---

## Goal

Ship Project Latveria with versioning, CI, documentation, and the
Antigravity Marketplace submission package.

## Prerequisites

- Phase 06 complete (validated installable plugin).
- For v1.0: Phases 07–09 complete (metrics + architecture + both surfaces).

## Workstreams

### W1 — Release artifacts

- [ ] `CHANGELOG.md` (Keep a Changelog format) starting at `0.1.0`.
- [ ] Semantic versioning in `plugin.json` and the OpenCode plugin `package.json`, kept in sync by a small script (fail CI when they diverge); bump on every release.
- [ ] `README.md` final pass: badges, install (`agy plugin install latveria` / `antigravity://...` deep link), quick start, screenshots of the Command Board, FAQ, non-affiliation notice.
- [ ] `docs/` (optional) with skill/agent reference generated from source.

### W2 — CI (GitHub Actions)

- [ ] Job 1: `agy plugin validate` (JSON output filtered per docs for multi-tool warnings if any).
- [ ] Job 2: `checks_command` on Ubuntu + macOS + Windows (matrix) with Python setup.
- [ ] Job 3: `job.py --dry-run` smoke test.
- [ ] Job 4: OpenCode package checks — TypeScript typecheck, plugin load test against a pinned OpenCode version, and prompt-parity script.
- [ ] Job 5: version-sync check (`plugin.json` vs OpenCode `package.json`).
- [ ] No secrets required for the dry run; GH token only in a gated workflow.

### W3 — Local releases

- [ ] Tag `v0.1.0` after Phase 07; distribute via repo + `agy plugin install ./` and OpenCode local plugin dir.
- [ ] Tag `v1.0.0` after Phase 09 once the pilot metrics are accepted and the architecture is hardened.

### W4 — Marketplace submission

Pre-publish checklist (from the official docs):

- [ ] `agy plugin validate --strict ./` → zero errors and no unresolved warnings.
- [ ] `plugin.json` complete for Marketplace: `name` (kebab-case), `displayName`, `description`, `version`, `logo` (bundled 1:1 ≥128px), `suggestedPrompts` (≤3), `author`, `homepage`, `repository`, `license`, `keywords`.
- [ ] `README.md` at plugin root (Marketplace detail view content).
- [ ] Logo legible on light and dark themes.
- [ ] Plugin name/displayName do not start with "Antigravity", "Gemini", "Claude", or "Cursor".
- [ ] Submit via the Antigravity Marketplace partner intake form (or publish to a private/marketplace repo if enterprise-only).
- [ ] After listing: add `antigravity://` deep links to README:
  - `antigravity://customizations/marketplaces/antigravity-plugins-partners/plugins/latveria` (partner) or the official form if applicable.
  - Short link: `antigravity://plugin/latveria?marketplace=antigravity-plugins-partners`.

### W5 — OpenCode distribution

- [ ] Publish the OpenCode plugin package to npm (`npm publish`) under the chosen name.
- [ ] Verify `opencode plugin add <package>@<version>` installs and loads it; `opencode plugin list` shows it.
- [ ] Document both install paths in README (Antigravity deep link / `agy plugin install`, OpenCode `opencode plugin add`).
- [ ] Keep the local `.opencode/plugins/latveria` dev path working for contributors.

### W6 — Post-release loop

- [ ] Collect user feedback → issues labeled `latveria:needs-info`.
- [ ] Update `metrics/BASELINE.md` with each release's delta.
- [ ] Re-run the vision §7 metrics each release; publish in the README or `metrics/`.

## Deliverables

- `CHANGELOG.md`, CI workflows, tags `v0.1.0`/`v1.0.0`, Marketplace submission record, deep links

## Exit criteria

- [ ] CI green on all three OSes (including the OpenCode package checks).
- [ ] `v1.0.0` tagged and installable from the repo.
- [ ] Marketplace submission sent (or plugin published) with all required fields.
- [ ] OpenCode package published to npm and installable via `opencode plugin add`.
- [ ] Deep links documented in README.
- [ ] Release notes summarize the §7 metric deltas.
- [ ] Plan README status board updated to complete.
