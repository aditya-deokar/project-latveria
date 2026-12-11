# Phase 06 — Verify, Package & Install

**Milestone:** M1 Antigravity MVP · **Effort:** M · **Depends on:** 03–05 · **Serves:** TP Phase 6, vision §5.7 (delivery readiness)

**Status:** ✅ Complete (2026-12-11) — strict validation, workspace + global install, toggle, and a full Antigravity sandbox run to a merged PR all verified.

---

## Goal

Prove the plugin is valid and installable, wire the repository to GitHub,
and run one complete sandboxed job end-to-end. This is the M1 exit gate.

M1 exit is **Antigravity-only**; the OpenCode target is verified in Phase 07
before M2 is declared.

## Prerequisites

- Phases 03–05 complete.
- GitHub CLI authenticated (`gh auth status`), Antigravity installed.
  *(gh is authenticated as `aditya-deokar`; Antigravity/`agy` is not installed here.)*

## Workstreams

### W1 — Repository setup

- [x] Confirm git repo exists (`git init -b main` was done in Phase 01).
- [x] Finalize `.gitignore`:

```gitignore
/latveria/jobs/
/.latveria/
/.worktrees/
__pycache__/
*.pyc
.venv/
```

- [x] Commit in reviewable slices (scaffold, agents, engine, dashboard, plan).
- [x] Add GitHub `origin` remote and push `main`. → `https://github.com/aditya-deokar/project-latveria` (private)
- [x] Create labels: `latveria`, `latveria:needs-info`, `latveria:needs-human`.

### W2 — Static verification

- [x] `plugin.json` and `latveria/config.json` parse as JSON.
- [x] `agy plugin validate --strict .` → zero errors, zero warnings (or documented multi-tool filter). *(2026-12-11 with `agy` 1.5.25 at `~/.gemini/bin/agy.exe`: passed, zero findings; same result on a clean staged copy and on a workspace copy.)*
- [x] `python latveria/bin/job.py queue` exits cleanly (with the real remote, exit 0).
- [x] `bash latveria/checks.sh` (or configured `checks_command`) exits 0 on `main`. *(Via Git Bash: exit 0; `checks.ps1` also exit 0.)*
- [x] `git check-ignore latveria/jobs/x .worktrees/x` ignores runtime state/worktrees while plugin files stay tracked.
- [x] `python latveria/bin/job.py --dry-run start <sample>` completes without touching GitHub.

### W3 — Installation verification

- [x] Workspace install: copy/link the plugin into `.agents/plugins/latveria/` in a test workspace. *(Validated a workspace copy under `%TEMP%\latveria-workspace-test\.agents\plugins\latveria`: strict validation passed.)*
- [x] Global install: `agy plugin install ./` into `~/.gemini/config/plugins/latveria/` (or link for dev). *(Installed from a clean staged copy (tracked files only, no `node_modules`): 1 skill, 8 agents, 1 rule, 1 hook.)*
- [x] `agy plugin list` shows `latveria` enabled; `agy agents` lists the 8 agents; `/latveria` appears. *(`plugin list` shows `latveria (enabled, 0.1.0)`; install output enumerates all 8 agents. `agy agents` prints nothing in a non-TTY shell.)*
- [x] Toggle off/on and confirm components unload/load. *(disable → listed disabled; enable → listed enabled.)*

### W4 — End-to-end smoke test

- [x] Create a throwaway sandbox repo with one small issue. *(Private `latveria-sandbox-smoke`, issue #1 "Add a subtract function"; first run found and fixed a UTF-8 BOM config bug.)*
- [x] Run `/latveria` on it in dry-run mode: intake → spec → build → gate → review → approval draft. *(Driven stage-by-stage with `--agent latveria-*` print calls after the single-session print run ended early with a background subagent; see smoke evidence.)*
- [x] Verify: worktree created, `job.json` transitions logged, gate evidence written, reviewer findings attached, branch `latveria/<job-id>` exists, no state file edited by agents.
- [x] Run once with real (sandbox) GitHub writes to validate the PR draft path. *(Draft PR #6 opened by the builder, merged by the engine after APPROVE.)*
- [x] Record the smoke-test transcript in `plan/evidence/smoke-test.md`.

## Deliverables

- Pushed repository with labels and `.gitignore` ✅
- Validation output, install evidence, smoke-test transcript ⏳ (blocked on Antigravity)

## Exit criteria

- [x] Strict validation passes.
- [x] Plugin installed and visible in both workspace and global modes.
- [x] End-to-end dry-run and one real sandbox PR draft complete. *(PR #6 merged; see `plan/evidence/smoke-test.md`.)*
- [x] `job.json` integrity holds (sole writer = `job.py`).
- [x] Smoke-test evidence recorded; M1 declared complete.

---

## Execution evidence (2026-12-10)

```text
gh auth: aditya-deokar (scopes: gist, read:org, repo, workflow)
repo: https://github.com/aditya-deokar/project-latveria (private)
labels: latveria (#1f6f43), latveria:needs-info (#b58900), latveria:needs-human (#8b0000)
git check-ignore:
  .gitignore:2:/latveria/jobs/   latveria/jobs/x
  .gitignore:4:/.worktrees/      .worktrees/x
  .gitignore:3:/.latveria/       .latveria/jobs/x
job.py --dry-run start 1: 001-dry-run-issue-1 -> intake (exit 0), job.json written
job.py --dry-run queue: exit 0
job.py queue (real remote): exit 0
unittest: 15/15 OK; checks.sh (Git Bash): exit 0; checks.ps1: exit 0
agy: NOT INSTALLED -> W2 validation, W3 installation and W4 smoke test blocked
```

### Handoff (on a machine with Antigravity)

```bash
agy plugin validate --strict ./
agy plugin validate ./
agy plugin install ./
agy plugin list
agy agents
# then run /latveria against a sandbox repo
```

### Note for the future public release

Git history contains the upstream GPLv3 snapshot commit (`9ddd723`) used for
clean-room audit. It is harmless in this private repository; before making the
repository public, consider starting from a fresh history (or counsel-approved
history) to avoid distributing the upstream tree.
