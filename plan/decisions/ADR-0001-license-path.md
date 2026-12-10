# ADR-0001 — License Path: Clean-Room Reimplementation (MIT)

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 01 (Legal, Licensing & IP Compliance)
- **Deciders:** Project owner

## Context

The imported upstream reference (`software-factory-claude-code-v2`) is licensed
under GPLv3 (`LICENSE`, `README.md`, engine scripts, skill, agents, dashboard,
sample jobs). Project Latveria must become an original Antigravity plugin
(and, per the updated plan, an OpenCode plugin) that can be distributed through
marketplaces and potentially used commercially.

Two legal paths exist:

- **Path A** — clean-room reimplementation: study upstream only for
  requirements, delete all upstream files, write everything anew, choose our
  own license.
- **Path B** — GPLv3 derivative: keep the GPLv3 license, retain headers,
  publish modifications and corresponding source.

## Options considered

| Option | Pros | Cons |
| :--- | :--- | :--- |
| **A. Clean-room → MIT** | Fully original; simple permissive licensing; Marketplace-friendly; aligns with the vision of an independent framework | More implementation work; requires discipline to avoid copying expression |
| A′. Clean-room → Apache-2.0 | Same as A plus an explicit patent grant; enterprise-friendly | Slightly more ceremony (NOTICE handling) |
| B. GPLv3 derivative | Fastest reuse of existing code | Copyleft spreads to the whole Latveria plugin; harder to publish in marketplaces or use commercially without legal review |

## Decision

**Path A, targeting MIT.** (`Apache-2.0` remains the fallback if a patent grant
is required later.) Upstream files are deleted from the working tree after
behavioral requirements are captured in `plan/cleanroom-notes.md`; all
subsequent Latveria code is written anew. SPDX identifier: `MIT` for `LICENSE`
and the plugin manifests.

## Consequences

- No upstream code, comments, prompts, or HTML may be copied into Latveria;
  later phases must implement from `plan/cleanroom-notes.md` and the vision.
- The upstream snapshot remains available in git history (commit `9ddd723`)
  for audit only; it is not part of the distributed plugin.
- `NOTICE` records the original-work status and the Marvel non-affiliation
  disclaimer.
- Counsel should review the clean-room process and final license before any
  public or commercial release.
- Trademark scrub (ZazenCodes/Anthropic/Claude/model names) is mandatory before
  the repository is made public.
