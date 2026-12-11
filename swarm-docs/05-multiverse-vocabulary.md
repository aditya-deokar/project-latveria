# 05 — Multiverse Vocabulary

Story language for the swarm features, mapped to real mechanisms.

**The rule that must not break:** story names are for humans, docs and the
dashboard; code identifiers stay plain-engineering (`variants`, `board`,
`forge`, `prune`, `campaign`). This follows `plan/rebrand-map.md` §5:
*"use the metaphor in user-facing docs, dashboard labels and job narratives;
keep code identifiers plain-engineering so the metaphor never obscures the
mechanics."*

The nine canonical Latveria terms in `PROJECT_LATVERIA_VISION.md` §4 stay as
they are. This document only *extends* them for the swarm features.

---

## 1. Existing vocabulary (unchanged)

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

---

## 2. Extended vocabulary (proposed)

| Story name | Canonical/plain name | Real mechanism in Latveria |
| :--- | :--- | :--- |
| **The Prime Timeline** | `main` branch | The one official history. Only merged PRs enter it. |
| **The Multiverse** | Concurrent jobs | Each job is its own universe: `.worktrees/<job-id>`, branch `latveria/<job-id>`. |
| **Variants** | Builder attempts | One attempt on a mission: a round, or one parallel builder in variant mode. |
| **Variant Doombots** | Parallel diverse builders | Same role, different lane prompt/list/model: `variants[]` in `job.json`. |
| **Incursion** | Collision with main | The sync/merge-conflict moment when a job must rebase on `main` or die. |
| **Pruning** | Reject and delete | Removing a losing variant's worktree and branch; `job.py prune`. |
| **Nexus Event** | `needs-human` escalation | The point where the timeline branches and Central Command cannot decide alone. |
| **Secret Wars** | Swarm campaign | A bounded self-improvement campaign: variants battle through the forge; the strongest enters the Prime Timeline. |
| **The Citadel** | The Command Board | The dashboard where the ruler watches every universe at once (`latveria/dashboard.html`). |
| **The Keepers** | `job.py` | The sole writer of state, guarding the Prime Timeline from agents rewriting history. |
| **The Forge** | Comparative evaluation | Where a candidate is measured against the base: pass rate, tokens, time, size. |
| **The Archives** | The board | The shared memory: written by agents and the engine, read before every attempt. |

---

## 3. The story, as one picture

```text
Multiverse (parallel jobs)
    └─ Variants (builder attempts) fight
        ├─ Incursion (collision with main)
        ├─ Nexus Event (needs the human ruler)
        └─ Winner → enters the Prime Timeline
             Losers → Pruned
```

A new user can follow the engine from the story alone; an engineer still sees
`job.json`, stages and labels unchanged underneath.

---

## 4. Naming cautions

1. **"Sacred Timeline" is an MCU term.** Use **"The Prime Timeline"** as the
   canonical name and keep "Sacred" only as flavor in the vision doc, if at
   all. This keeps the vocabulary ownable and avoids quoting a specific
   franchise phrase.
2. **Inspiration, not affiliation.** The existing non-affiliation notice
   (`NOTICE`) covers Doctor Doom/Latveria/Doombot references. The same rule
   applies to any Multiverse-inspired words: use generic, inspired-by terms
   only. Never use actual character names, logos or artwork in the plugin or
   its marketplace listing.
3. **One concept, one name.** Take names from `plan/rebrand-map.md`; do not
   invent variants. If a new term is needed, add it to the rebrand map first.
4. **Code stays plain.** No `MultiverseManager`, no `NexusEventError` in
   shipped code. Use `campaign`, `variant`, `escalation`, `prune`.
5. **The dashboard may be dramatic; the logs must be boring.** Story labels in
   the UI, exact numbers and SHAs in the artifacts.

---

## 5. Where each term may appear

| Place | Allowed |
| :--- | :--- |
| `README.md`, `DESIGN.md`, vision doc, docs | Story terms with the mapping table |
| Dashboard labels / Command Board | Story terms |
| PR comments and job narratives | Story terms, sparingly |
| Code identifiers, config keys, CLI flags | Plain names only |
| Logs, artifacts, `job.json` fields | Plain names only |

---

## 6. Status of the vocabulary

The terms above are **proposals for the swarm track**, not yet canonical.
Adoption requires:

1. An update to `plan/rebrand-map.md` §5 (the authoritative place) with the
   agreed table.
2. A matching update to the vision §4 table and the README model table.
3. A check that no prohibited legacy term is introduced (rebrand-map §6).
