# Project Latveria — Complete Transformation & Antigravity Plugin Plan

This document is the step-by-step blueprint to transform the imported `software-factory-claude-code-v2` reference into **Project Latveria**, an original, legally clean **Antigravity Plugin** aligned with [PROJECT_LATVERIA_VISION.md](PROJECT_LATVERIA_VISION.md).

---

## Phase 1: Legal, Licensing & IP Compliance

Before writing or modifying code, resolve every legal and licensing constraint from the upstream repository.

### 1.1 Resolve the GPLv3 Copyleft Constraint
The upstream `LICENSE` and `README.md` are licensed under **GPLv3**.
- **Rule:** If you keep, copy, or modify upstream files (`factory/bin/job`, `factory/bin/gate`, `factory/bin/route`, `factory/dashboard.html`, `.claude/skills/factory/SKILL.md`, `.claude/agents/*.md`), your derivative work **must** remain GPLv3, retain upstream copyright notices, and document changes (GPLv3 §5). You cannot relicense GPLv3 code as MIT, Apache-2.0, or proprietary without a commercial license from ZazenCodes.
- **Choose one path before proceeding:**
  - **Path A — Clean-Room Reimplementation (Recommended for MIT / Apache-2.0 / Proprietary):**
    1. Use the upstream files only to understand high-level requirements.
    2. Write all new scripts, dashboard UI, skill instructions, and agent prompts from scratch in Project Latveria's own structure.
    3. Delete all upstream files (`LICENSE`, `factory/`, `.claude/`, `docs/`, `examples/`, `INSTALL.md`, `README.md`, `DESIGN.md`).
    4. Add your own `LICENSE` (e.g., MIT or Apache-2.0).
  - **Path B — GPLv3 Derivative:**
    1. Keep the GPLv3 `LICENSE` file.
    2. Add a `NOTICE` file crediting the upstream project and listing your modifications.
    3. Retain GPLv3 headers on modified files.

### 1.2 Remove Third-Party Trademarks & Promotional Assets
- [ ] Delete `docs/assets/zazencodes-banner.png` and `docs/assets/software-factories-guide-promo.png`.
- [ ] Remove all references to `ZazenCodes`, `zazencodes.com`, newsletter links, YouTube links, and course links from `README.md`, `DESIGN.md`, and any comments.
- [ ] Delete `INSTALL.md` (written specifically for Claude Code) and `examples/jobs/` (upstream sample run data).
- [ ] Remove all `Anthropic`, `Claude`, `Claude Code`, `Fable`, `Opus`, `Sonnet`, and `Haiku` brand/model names across configs, prompts, scripts, and HTML.

### 1.3 Add Intellectual Property Disclaimer
- [ ] Include the non-affiliation notice from `PROJECT_LATVERIA_VISION.md` in `README.md` and `NOTICE` (stating that Doctor Doom / Latveria / Doombot references are creative inspiration only and not affiliated with or owned by Marvel).

---

## Phase 2: Rebranding & Terminology Mapping

Replace every "Software Factory" / "Claude" identifier with Project Latveria terminology.

| Concept | Upstream Name | Project Latveria Name |
| :--- | :--- | :--- |
| Product / Plugin | Software Factory (`factory`) | **Project Latveria** (`latveria`) |
| Runtime Directory | `factory/` | `latveria/` |
| Slash Command / Skill | `/factory` | `/latveria` |
| GitHub Queue Label | `factory` | `latveria` |
| GitHub Needs-Info Label | `factory:needs-info` | `latveria:needs-info` |
| GitHub Needs-Human Label | `factory:needs-human` | `latveria:needs-human` |
| Job Branch Prefix | `factory/<job-id>` | `latveria/<job-id>` |
| Worktree Directory | `.worktrees/<job-id>` | `.worktrees/<job-id>` |
| Intake Agent | `intake` (`fable`) | `latveria-intake` (`pro`) |
| Spec Agent | `spec-writer` (`opus`) | `latveria-spec` (`pro`) |
| Builder Agent | `builder` (`opus`) | `latveria-builder` (`pro`) |
| Code Reviewer | `reviewer-code` (`haiku`/`sonnet`) | `latveria-review-code` (`flash`/`inherit`) |
| Security Reviewer | `reviewer-security` (`opus`) | `latveria-review-security` (`pro`) |
| UX Reviewer | `reviewer-ux` (`sonnet`) | `latveria-review-ux` (`inherit`) |
| UI Reviewer | `reviewer-ui` (`haiku`) | `latveria-review-ui` (`flash`) |
| Approver Agent | `approver` (`opus`) | `latveria-approver` (`pro`) |
| Dashboard Title | `Software Factory` | `Project Latveria — Command Board` |

---

## Phase 3: Target Antigravity Plugin Structure

Restructure the repository from `.claude/` + `factory/` into a valid Antigravity plugin bundle.

```text
project-latveria/
├── plugin.json                      # Required Antigravity plugin manifest
├── README.md                        # User-facing documentation
├── DESIGN.md                        # Project Latveria architecture doc
├── LICENSE                          # Chosen license (MIT/Apache-2.0 for clean-room, or GPLv3)
├── PROJECT_LATVERIA_VISION.md       # Vision & philosophy document
├── assets/
│   └── logo.svg                     # Square >=128x128 transparent-bg plugin icon (~10% margin)
├── rules/
│   └── AGENTS.md                    # Always-on rules while plugin is enabled (no frontmatter)
├── skills/
│   └── latveria/
│       └── SKILL.md                 # Main orchestrator skill (/latveria)
├── agents/
│   ├── latveria-intake.md
│   ├── latveria-spec.md
│   ├── latveria-builder.md
│   ├── latveria-review-code.md
│   ├── latveria-review-security.md
│   ├── latveria-review-ux.md
│   ├── latveria-review-ui.md
│   └── latveria-approver.md
└── latveria/                        # Runtime engine & dashboard
    ├── config.json
    ├── checks.sh                    # (or cross-platform checks runner)
    ├── dashboard.html
    └── bin/
        ├── job.py                   # State machine & GitHub/git orchestrator
        ├── gate.py                  # Deterministic quality gate
        └── route.py                 # Risk & surface router
```

### 3.1 Create `plugin.json`
- [ ] Create `plugin.json` at the plugin root using **only** the supported top-level fields (`name`, `displayName`, `description`, `version`, `author`, `homepage`, `repository`, `logo`, `suggestedPrompts`, `disabled`).
- [ ] Set `"name": "latveria"` (lowercase kebab-case, globally unique).
- [ ] Set `"displayName": "Project Latveria"`.
- [ ] Set `"logo": "assets/logo.svg"`.
- [ ] Add 3 concise `"suggestedPrompts"` (e.g., running the queue, running a single issue, checking board status).
- [ ] **Do not** add unsupported top-level keys (they are silently dropped by the Antigravity loader).

### 3.2 Create `assets/logo.svg`
- [ ] Design or generate a square (`>= 128x128`) SVG icon with a transparent background, high contrast on both light and dark themes, and ~10% outer margin.

---

## Phase 4: Migrate Skills, Agents & Rules to Antigravity

### 4.1 Orchestrator Skill (`skills/latveria/SKILL.md`)
- [ ] Replace `name: factory` and `/factory` triggers with `name: latveria` and `/latveria`.
- [ ] Replace Claude Code's `Agent tool` (`subagent_type`, `SendMessage`) instructions with Antigravity's `invoke_subagent` and `send_message` tools.
- [ ] Replace `cat` / `head -1` shell read instructions with Antigravity's `read_file` tool (reading `StartLine: 1, EndLine: 1` for verdicts).
- [ ] Replace `factory/` paths and `factory/*` branches with `latveria/` paths and `latveria/*` branches.
- [ ] Update model references in pipeline docs (`fable`, `opus`, `sonnet`, `haiku` → `pro`, `inherit`, `flash`).

### 4.2 Agent Definitions (`agents/*.md`)
- [ ] Remove Claude-specific frontmatter keys:
  - Remove `tools:` lists (Antigravity manages subagent tool access via `define_subagent` / `invoke_subagent` permissions).
  - Remove `hooks:` (`SubagentStop` / `$CLAUDE_PROJECT_DIR`) from `latveria-builder.md`; instead, require the builder to run `gate` explicitly before finishing, and have the orchestrator run `gate` as the deterministic step after the builder returns.
- [ ] Update `model:` in frontmatter to Antigravity model tiers (`pro`, `inherit`, `flash`, `flash_lite`).
- [ ] In `latveria-builder.md` and `latveria-review-ui.md` / `latveria-review-ux.md`:
  - Replace `agent-browser` CLI instructions with Antigravity's `browser` subagent delegation (or Playwright/headless checks if running headless).
- [ ] Replace `AGENTS.md (or CLAUDE.md)` references with `AGENTS.md`.
- [ ] Update `latveria-intake.md` **Decide** section with Project Latveria's scope and criteria.

### 4.3 Plugin Rules (`rules/AGENTS.md`)
- [ ] Create `rules/AGENTS.md` (plain markdown, **no YAML frontmatter**) containing:
  - How Project Latveria jobs, worktrees (`.worktrees/<job-id>`), and state (`latveria/jobs/`) work.
  - Guardrail that `latveria/bin/job.py` is the sole writer of `job.json`.
  - Instructions to exclude `.worktrees/` from repo-wide linters/scanners.

---

## Phase 5: Migrate Runtime Scripts, Config & Dashboard

### 5.1 Update `latveria/config.json`
- [ ] Update `labels`:
  ```json
  "labels": {
    "queue": "latveria",
    "needs_info": "latveria:needs-info",
    "needs_human": "latveria:needs-human"
  }
  ```
- [ ] Update `routing` and `surface_reviewers` to use Antigravity model tiers (`flash`, `inherit`, `pro`) instead of `haiku`, `sonnet`, `opus`.
- [ ] Update `protected_paths` to `["latveria/checks.sh", "latveria/config.json"]`.
- [ ] Replace `prices_usd_per_mtok` keys (`claude-fable-5-1`, `claude-opus-5-5`, etc.) with Antigravity/Gemini model IDs and rates (or make cost tracking optional).

### 5.2 Refactor `latveria/bin/` Scripts (`job.py`, `gate.py`, `route.py`)
- [ ] **Remove Claude Code transcript coupling:**
  - In `job.py`, remove `CLAUDE_CONFIG_DIR` / `~/.claude/projects/.../subagents/agent-*.jsonl` transcript scanning.
  - Replace with either an explicit `usage` / `cost` log written by the orchestrator, or Antigravity transcript/session usage tracking if needed.
- [ ] **Remove Claude Stop-hook coupling:**
  - In `gate.py`, remove `hook()` (`agent_transcript_path` parsing) or replace it with a clean CLI flag.
- [ ] **Make scripts cross-platform (Windows + macOS + Linux):**
  - Invoke child Python scripts using `sys.executable` instead of relying on POSIX shebangs (`#!/usr/bin/env python3`), which fail on Windows when `python3` is unmapped.
  - Support running `checks.sh` via Git Bash / `bash` on Windows, or allow a `checks.ps1` / configurable check command in `config.json`.
- [ ] Update all `factory/` path strings and `factory/` branch prefixes to `latveria/`.

### 5.3 Rebrand `latveria/dashboard.html`
- [ ] Update `<title>` and `<h1>` from `Software Factory` to `Project Latveria`.
- [ ] Replace hardcoded Claude model labels (`intake · fable`, `spec-writer · opus`, etc.) in the pipeline stage map with the new Project Latveria agent names and model tiers.
- [ ] Apply Project Latveria's visual identity (colors, typography, subtle status badges) without any upstream branding.

---

## Phase 6: Repository Setup, Verification & Packaging

### 6.1 Git & GitHub Setup
- [ ] Initialize git in `c:\Users\adity\Documents\Project Latveria` (`git init -b main`).
- [ ] Add `.gitignore` with:
  ```gitignore
  /latveria/jobs/
  /.worktrees/
  ```
- [ ] Connect GitHub `origin` remote and push `main`.
- [ ] Create GitHub labels:
  - `latveria`
  - `latveria:needs-info`
  - `latveria:needs-human`

### 6.2 Verification
- [ ] Validate `plugin.json` and `latveria/config.json` as valid JSON.
- [ ] Run `python latveria/bin/job.py queue` and verify clean execution.
- [ ] Run `latveria/checks.sh` (or configured check command) on `main` and verify exit code `0`.
- [ ] Verify `git check-ignore latveria/jobs/x .worktrees/x` ignores runtime state and worktrees while tracking plugin files.
- [ ] Install/link the plugin into `~/.gemini/config/plugins/latveria/` (or workspace plugin discovery) and verify it appears in Antigravity's `GetAllPlugins` inventory with all skills, agents, and rules loaded.
