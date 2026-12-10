# Phase 06 — Verify, Package & Install

**Milestone:** M1 Plugin MVP · **Effort:** M · **Depends on:** 03–05 · **Serves:** TP Phase 6, vision §5.7 (delivery readiness)

---

## Goal

Prove the plugin is valid and installable, wire the repository to GitHub,
and run one complete sandboxed job end-to-end. This is the M1 exit gate.

M1 exit is **Antigravity-only**; the OpenCode target is verified in Phase 07
before M2 is declared.

## Prerequisites

- Phases 03–05 complete.
- GitHub CLI authenticated (`gh auth status`), Antigravity installed.

## Workstreams

### W1 — Repository setup

- [ ] Confirm git repo exists (`git init -b main` was done in Phase 01).
- [ ] Finalize `.gitignore`:

```gitignore
/latveria/jobs/
/.latveria/
/.worktrees/
__pycache__/
*.pyc
.venv/
```

- [ ] Commit in reviewable slices (scaffold, agents, engine, dashboard, plan).
- [ ] Add GitHub `origin` remote and push `main`.
- [ ] Create labels: `latveria`, `latveria:needs-info`, `latveria:needs-human`:

```powershell
gh label create latveria --color 1f6f43 --description "Eligible for Latveria autonomous processing"
gh label create latveria:needs-info --color b58900 --description "Latveria needs more information"
gh label create latveria:needs-human --color 8b0000 --description "Latveria needs a human decision"
```

### W2 — Static verification

- [ ] `plugin.json` and `latveria/config.json` parse as JSON (PowerShell `Get-Content ... | ConvertFrom-Json` or `python -m json.tool`).
- [ ] `agy plugin validate --strict .` → zero errors, zero warnings (or documented multi-tool filter with justification).
- [ ] `python latveria/bin/job.py queue` exits cleanly.
- [ ] `bash latveria/checks.sh` (or configured `checks_command`) exits 0 on `main`.
- [ ] `git check-ignore latveria/jobs/x .worktrees/x` ignores runtime state/worktrees while plugin files stay tracked.
- [ ] `python latveria/bin/job.py --dry-run start <sample>` completes without touching GitHub.

### W3 — Installation verification

- [ ] Workspace install: copy/link the plugin into `.agents/plugins/latveria/` in a test workspace.
- [ ] Global install: `agy plugin install ./` into `~/.gemini/config/plugins/latveria/` (or link for dev).
- [ ] `agy plugin list` shows `latveria` enabled; `agy agents` lists the 8 agents; `/latveria` appears.
- [ ] Toggle off/on and confirm components unload/load.

### W4 — End-to-end smoke test

- [ ] Create a throwaway sandbox repo with one small issue (e.g., "add a subtract function").
- [ ] Run `/latveria` on it in dry-run mode: intake → spec → build → gate → review → approval draft.
- [ ] Verify: worktree created, `job.json` transitions logged, gate evidence written, reviewer findings attached, branch `latveria/<job-id>` exists, no state file edited by agents.
- [ ] Run once with real (sandbox) GitHub writes to validate the PR draft path.
- [ ] Record the smoke-test transcript in `plan/evidence/smoke-test.md`.

## Deliverables

- Pushed repository with labels and `.gitignore`
- Validation output, install evidence, smoke-test transcript

## Exit criteria

- [ ] Strict validation passes.
- [ ] Plugin installed and visible in both workspace and global modes.
- [ ] End-to-end dry-run and one real sandbox PR draft complete.
- [ ] `job.json` integrity holds (sole writer = `job.py`).
- [ ] Smoke-test evidence recorded; M1 declared complete.
