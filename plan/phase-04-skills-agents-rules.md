# Phase 04 — Skills, Agents & Rules Migration

**Milestone:** M1 Antigravity MVP · **Effort:** L · **Depends on:** 03 · **Serves:** TP Phase 4, vision §3.2/§5.1–5.6/§6 principles 1, 4, 8

**Status:** ◐ Implemented (2026-12-10) — runtime checks blocked (`agy` CLI not installed).

---

## Goal

Port the orchestrator skill and all 8 specialized agents from Claude Code
semantics to Antigravity semantics, and install Latveria's always-on rules.

## Prerequisites

- Phase 03 complete (skeleton validates).
- Antigravity subagent/skill docs reviewed (`/docs/subagents`, `/docs/skills`).

## Workstreams

### W1 — Orchestrator skill (`skills/latveria/SKILL.md`)

- [x] Frontmatter: `name: latveria`, `description` stating what it does and when to trigger (1–1024 chars); triggers `latveria`, `/latveria`, queue/job/board wording.
- [x] Replace Claude Code `Agent tool` (`subagent_type`, `SendMessage`) with `invoke_subagent` / `send_message`.
- [x] Replace `cat` / `head -1` verdict reads with `read_file` (`StartLine: 1, EndLine: 1`).
- [x] Replace `factory/` paths and `factory/*` branches with `latveria/` paths/branches.
- [x] Update pipeline model references to tiers (`pro`, `inherit`, `flash`, `flash_lite`).
- [x] Keep the skill procedural (progressive disclosure): short body, detailed references in `skills/latveria/references/` loaded on demand. *(`pipeline.md` and `conversation.md` created.)*
- [x] Encode the lifecycle contract (vision §5): intake → spec → build → gate → review → approval → deliver, with the exact state transitions and who may advance a job.
- [x] Keep prompt bodies surface-neutral (no Antigravity-only tool names in prose); surface tool bindings live in frontmatter/adapters so Phase 07 can reuse the bodies for OpenCode.

### W2 — Agent roster (`agents/*.md`)

Create each with Antigravity frontmatter (`name`, `description`, `model`,
`mainAgent`, `subagent`, `tools`, `commandExecutionPolicy`, optionally
`skills`, `inheritMcp`, `inheritCustomizations`):

| Agent | Model | Mode | Tool posture |
| :--- | :--- | :--- | :--- |
| `latveria-intake` | `pro` | subagent | read-only + `send_message` |
| `latveria-spec` | `pro` | subagent | read-only + `send_message` |
| `latveria-builder` | `pro` | subagent | read/write/edit/run_command (sandbox) |
| `latveria-review-code` | `flash` (fallback `inherit`) | subagent | read-only reviewer |
| `latveria-review-security` | `pro` | subagent | read-only reviewer |
| `latveria-review-ux` | `inherit` | subagent | read-only + browser delegation |
| `latveria-review-ui` | `flash` | subagent | read-only + browser delegation |
| `latveria-approver` | `pro` | subagent | read-only + `send_message` (never edits code) |

- [x] Remove Claude-only frontmatter keys (`hooks:`, `$CLAUDE_PROJECT_DIR`, any `SubagentStop` wiring).
- [x] Translate `tools:` to Antigravity built-in tool names where useful. The TP says to remove the lists because Antigravity manages access, but the current agent schema supports a `tools` allowlist: keep a minimal allowlist for reviewers (read-only) and omit it for agents that need full access. Record the choice in the phase notes. *(Every agent declares a minimal lowercase snake_case allowlist; reviewers get no edit/shell tools; the builder gets the sandbox policy. **Update 2026-12-11:** agents are dual-mode (`mainAgent: true`, `subagent: true`) so they also appear in `agy agents` and can be driven per-stage in print mode; the orchestrator still spawns them as subagents.)*
- [x] Builder: replace hook-based verification with an explicit instruction to run `gate` before finishing; the orchestrator re-runs `gate` deterministically after return.
- [x] Builder + UI/UX reviewers: replace `agent-browser` CLI with Antigravity `browser` subagent delegation (or Playwright/headless checks when running unattended).
- [x] Replace `AGENTS.md (or CLAUDE.md)` references with `AGENTS.md`.
- [x] `latveria-intake`: rewrite the **Decide** section with Latveria scope/criteria (actionable? valuable? missing info? risk? affected surfaces?) and escalation labels.

### W3 — Plugin rules (`rules/AGENTS.md`)

Always-on rule (no frontmatter) describing:

- [x] Job model: jobs live in `latveria/jobs/<job-id>/` (or the ADR-0002 location), isolated worktrees at `.worktrees/<job-id>`, branches `latveria/<job-id>`.
- [x] Guardrail: `latveria/bin/job.py` is the **sole writer** of `job.json`; agents must never edit state files.
- [x] Exclude `.worktrees/` from repo-wide linters/scanners.
- [x] Protected paths (`latveria/checks.sh`, `latveria/config.json`) require human approval to change.
- [x] Evidence rule: never claim completion without fresh gate/review output.
- [x] Escalation rule: stop and label `latveria:needs-human` on ambiguity, risk, or missing permission.

### W4 — Hooks decision

- [x] Record ADR-0004: hooks are **deferred to Phase 09** (defense-in-depth `Stop` hook running `gate`). Rationale: Antigravity hooks fail open on non-zero exit, so the deterministic orchestrator gate stays authoritative; no hook is required for MVP.

### W5 — Verification

- [ ] `agy plugin validate --strict .` passes (with documented multi-tool filters if applicable). **Blocked: CLI unavailable.**
- [ ] `agy agents` lists all 8 Latveria agents. **Blocked.**
- [ ] `/latveria` is invocable and the skill loads on demand. **Blocked.**
- [ ] A dry invocation of the orchestrator reaches the intake step without tool-name errors (no Claude-only tool names remain). **Blocked at runtime; static equivalent passed (see evidence).**

## Deliverables

- `skills/latveria/SKILL.md` (+ references) — done
- 8 agent definitions — done
- `rules/AGENTS.md` — done
- `plan/decisions/ADR-0004-hooks-deferred.md` — done

## Exit criteria

- [ ] All agents discoverable via `agy agents`; skill invocable as `/latveria`. **Blocked (runtime).**
- [x] Grep for `invoke_subagent|send_message|read_file` shows the ported calls; grep for Claude-only tool names returns nothing.
- [x] No agent frontmatter contains Claude-specific keys.
- [x] `rules/AGENTS.md` loads always-on and contains the state-writer guardrail. *(Content verified; loading is part of the blocked runtime check.)*
- [ ] Orchestrator dry run reaches intake without errors. **Blocked (runtime).**

---

## Execution evidence (2026-12-10)

```text
latveria-approver.md:        name=latveria-approver        match=True model=pro     hooksKey=0 claudeTools=0
latveria-builder.md:         name=latveria-builder         match=True model=pro     hooksKey=0 claudeTools=0
latveria-intake.md:          name=latveria-intake          match=True model=pro     hooksKey=0 claudeTools=0
latveria-review-code.md:     name=latveria-review-code     match=True model=flash   hooksKey=0 claudeTools=0
latveria-review-security.md: name=latveria-review-security match=True model=pro     hooksKey=0 claudeTools=0
latveria-review-ui.md:       name=latveria-review-ui       match=True model=flash   hooksKey=0 claudeTools=0
latveria-review-ux.md:       name=latveria-review-ux       match=True model=inherit hooksKey=0 claudeTools=0
latveria-spec.md:            name=latveria-spec            match=True model=pro     hooksKey=0 claudeTools=0
skill frontmatter: name: latveria
forbidden-string sweep (factory|claude|model names|subagent_type|SendMessage|Agent tool|head -1): CLEAN
```

- Created `skills/latveria/references/pipeline.md` and `references/conversation.md`.
- `DESIGN.md` and `plugin.json` were touched up during the sweep (removed a legacy keyword and an ambiguous phrase).
- Runtime verification handoff (needs Antigravity): `agy plugin validate --strict ./`, `agy agents`, then invoke `/latveria`.
