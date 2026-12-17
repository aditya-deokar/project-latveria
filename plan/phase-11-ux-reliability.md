# Phase 11 — UX & Reliability Remediation

**Milestone:** post-0.3.0 hardening · **Effort:** L · **Depends on:** PR #4 (`0.3.0`) merged · **Serves:** the 2026-12-17 real-job report from `broll-maker/velora` (14 items)

**Status:** ✅ Phases 0–6 complete (2026-12-17) — PR [#5](https://github.com/aditya-deokar/project-latveria/pull/5) open, stacked on #4; npm publish and tag after merge

**Branch:** `ux-reliability-2026-12-17` · **Release:** `0.4.0`

---

## Goal

Make the Command Board tell the truth, make a Latveria engine installable into
a project without hand-editing, make local (no-GitHub) jobs usable, and remove
the orchestration paper cuts found while running jobs 001 and 002 in a real
downstream repository.

The source report is reproduced in the appendix. Every item keeps its number
so the implementation, tests, evidence and PR can be traced back to it.

## Non-negotiable rules for this phase

1. **Real testing, not mocks.** Engine tests run the real scripts against
   throwaway git repositories (`LATVERIA_REPO`). The dashboard is tested from
   the real `dashboard.html` script text and, for screenshots, in a real
   browser against a real HTTP server. A fake `gh` is allowed only at the
   GitHub boundary, and local jobs must prove they never cross it.
2. **Evidence per checkbox.** A workstream item is done only when its command
   output, log or screenshot is stored under
   `plan/evidence/ux-reliability-2026-12-17/`. Prose claims are not evidence.
3. **Screenshots are deliverables.** Every UI change gets a before/after
   screenshot of the dashboard, and the OpenCode surface is captured too (see
   §Phase 5). No mockups, no hand-drawn images.
4. **`job.py` stays the only writer of `job.json`.** Liveness is recorded by the
   engine, never by the dashboard or an agent editing state by hand.
5. **Backwards compatible.** New `job.json` fields are optional with safe
   defaults; `schema` stays `1` (no migration). Old jobs load unchanged.
6. **No new runtime dependencies.** Python stdlib only; the TypeScript plugin
   uses what is already pinned.

---

## Traceability

| # | ID | Phase | One-line claim from the report |
| :-: | :--- | :--- | :--- |
| 1 | UX-01 | 1 (P0) | "Running" is derived from stage, not a live agent. |
| 2 | UX-02 | 1 (P0) | `job.json` has no link from a stage to its agent session. |
| 3 | UX-03 | 1 (P0) | The dashboard polls a missing `swarm/` path and spams 404s. |
| 4 | UX-04 | 2 (P1) | No install path into a project; the hand copy drifted silently. |
| 5 | UX-05 | 2 (P1) | Engine-not-found is a dead end. |
| 6 | UX-06 | 2 (P1) | Dry-run needs a hand-written fake GitHub issue fixture. |
| 7 | UX-07 | 2 (P1) | One state root can mix jobs from different projects. |
| 8 | UX-08 | 3 (P1) | `resume` prints prose, not a copy-paste action. |
| 9 | UX-09 | 3 (P1) | The board must be served by hand with the right URL. |
| 10 | UX-10 | 3 (P1) | Fresh worktrees cannot run checks (no `node_modules`). |
| 11 | UX-11 | 3 (P1) | Dry-run merge deletes the approved branch/worktree. |
| 12 | UX-12 | 4 (P2) | README lacks the init → local job → board quickstart. |
| 13 | UX-13 | 4 (P2) | Elapsed time implies activity when no agent is working. |
| 14 | OC-01 | 5 (note) | `opencode session list` hides child sessions (OpenCode, not Latveria). |

---

## Phase 0 — Reproduce the report and freeze the "before" evidence

**Goal:** every claim gets a reproducible scene and a "before" screenshot or log
before any fix lands, so the final PR can show the difference.

### Workstreams

- [x] **W1 — Demo state generator.** Add `latveria/tests/fixtures/ux_demo.py`:
  writes a throwaway state root with three jobs and matching events:
  - `001-merged` — `merged`, ended, worktree gone;
  - `002-idle-intake` — `intake`, `stage_since` 24 minutes ago, no agent;
  - `003-live-build` — `build`, current agent session `ses_demo003`.
  It prints the state root; it never calls GitHub. Guarded by
  `latveria/tests/test_ux_demo.py`.
- [x] **W2 — Serve and capture the before state.**
  `python -m http.server 8791` from the demo root, open
  `http://127.0.0.1:8791/dashboard.html?jobs=/jobs/` in the in-app browser,
  click each card open, and screenshot:
  - `before/01-board-lies-running.jpeg` (green intake card, footer "2 running");
  - `before/02-footer-count.jpeg`;
  - `before/03-drawer.jpeg`.
- [x] **W3 — Capture the non-visual claims.** In the same run record:
  - the server log showing `GET /swarm/ 404` repeating every 2 s
    (`before/04-404-spam.log`);
  - `opencode session list` versus `opencode api GET /api/session`, showing
    child sessions are hidden from the CLI (`before/05-session-list.txt`,
    `before/05-child-sessions.json`);
  - `job.py create` in dry-run without a fixture (a generic invented issue) and
    with the hand-written `LATVERIA_DRY_ISSUE_FILE` JSON
    (`before/06-dry-run-fixture.log`);
  - `job.py resume` prose output (`before/07-resume-prose.log`);
  - `job.py doctor` from a foreign repo showing the inherited state root
    (`before/08-foreign-state-root.log`).

### Exit criteria

- [x] Every item in the traceability table has a before artifact or an explicit
  note that it is a code-only claim.
- [x] `before/README.md` indexes the artifacts with one line each.

### Execution evidence (2026-12-17)

- Generator run: `python latveria/tests/fixtures/ux_demo.py --root "$env:TEMP\opencode\latveria-ux-demo"`;
  `job.py status` and `job.py summary` load all three jobs at 0.3.0.
- `python -m unittest latveria.tests.test_ux_demo`: Ran 1 test, OK.
- Screenshots are JPEG exports from the in-app browser (the external browse
  relay was `paired-offline`); port 8765 was occupied, so the board was served
  on 8791. No mockups.
- `04-404-spam.log`: six `GET /swarm/ 404` lines from 12:26:03 to 12:26:13.
- `05-child-sessions.json`: API 50 sessions / 37 children; CLI 21 sessions /
  0 children. The historical "job 002 had no session" fact cannot be replayed.
- `08-foreign-state-root.log`: `doctor` reports
  `ok state root: …\repo-a\.latveria\jobs` while run inside `repo-b`, and every
  other check passes.
- Index: `plan/evidence/ux-reliability-2026-12-17/before/README.md`.

---

## Phase 1 (P0) — Truthful liveness on the board

**Issues:** UX-01, UX-02, UX-03 (`#1`, `#2`, `#3`)

### Workstreams

- [x] **W1 — Liveness in job state (`latveria/core/state.py`, `latveria/bin/job.py`).**
  - Add optional `stage_since` (ISO timestamp) to `job.json`; set it at create
    and in `apply_transition` whenever the stage changes. Old jobs default to
    `started` on load.
  - Extend `agents` (already a dict) with:
    ```json
    "current": {"stage": "intake", "name": "latveria-intake",
                "session": "ses_abc", "url": null,
                "started": "2026-12-17T10:00:00Z"},
    "last":    {"stage": "intake", "session": "ses_abc",
                "started": "...", "ended": "...", "reason": "done"}
    ```
  - New commands:
    - `job.py agent-start <job> <stage> <session-id> [--name <agent>] [--url <url>]`
      refuses unless `<stage>` is the job's current stage; replaces (and ends)
      any previous current agent; appends an `agent` event.
    - `job.py agent-done <job> <stage> [--session <id>]`
      refuses if the current agent is for another stage or session; moves it to
      `last`; appends an `agent` event.
  - `apply_transition` ends the current agent (`reason: "stage changed"`) before
    changing stage, so a ghost agent can never survive a transition.
  - `status --json` already exposes `agents`; add a readable `agent` line to the
    text output and include `stage_since`/`repo` (repo lands in Phase 2).
  - Validate optional fields in `validate_job`: `stage_since` timestamp,
    `agents.current` shape (`stage`, `session` strings; optional `name`, `url`,
    `started`). Reject a malformed current agent with a clear message.
- [x] **W2 — Board liveness (`latveria/dashboard.html`).**
  - Replace "live = stage in LIVE" with an explicit state per card:
    `running` (a current agent for this stage), `idle` (agent-driven stage with
    no current agent), `script` (gate/merging), `waiting` (needs-info/human),
    `done` (terminal).
  - Card copy: `intake running · 2m · ses_abc` vs
    `waiting for intake agent · idle 24m`. Green dot only for `running`;
    amber for `idle`; stale styling after `stale` minutes (query parameter,
    default 10) with a title pointing at `job.py next <id>`.
  - Footer counts only live agents: `1 running · 2 idle · $x.xx`.
  - Session chip: link when `agents.current.url` is http(s); otherwise a
    copyable `ses_…` chip (escaped, tested). Never render the raw session as HTML.
  - Elapsed helper gains an injectable `now` for tests; `active` time comes from
    `current.started`, `idle` time from `stage_since`, terminal time from `ended`.
- [x] **W3 — Quiet campaign polling (UX-03).**
  - `loadCampaigns` backs off after a missing listing: first miss logs nothing
    and retries after 30 polls (~60 s), not every 2 s. A successful listing
    restores every-poll. `?swarm=0|1` overrides (0 = never poll, 1 = always).
  - Accept `?data=<root>` so a custom server can serve shared data separately.
  - When the board is served by `job.py dashboard` (Phase 3), `/data/swarm/`
  returns an empty listing (200) instead of 404, eliminating the noise entirely.
- [x] **W4 — Tests and evidence.**
  - Python: `test_engine.py` for agent-start/done happy paths, wrong stage,
    wrong session, replacement, transition clearing, `status --json`, schema
    rejection; `test_core.py` for validation.
  - Dashboard: node tests for running/idle/stale rendering, footer count,
    session-chip escaping, elapsed active/idle with a fixed clock, campaign
    backoff (counting fetch calls over 61 polls).
  - Real scene: run the Phase 0 demo generator, `agent-start` job 002, capture
    `after/01-board-running.png`, `agent-done`, capture
    `after/02-board-idle.png`, advance the stage and prove the agent cleared.

### Exit criteria

- [x] An `intake` job with no agent shows idle/amber and is not counted by the footer; the live job is.
- [x] `agent-start` flips it to running/green with the session shown; `agent-done`
  flips it back; a transition clears it.
- [x] 60 dashboard polls with no `swarm/` directory produce at most 3 requests.
- [x] `status --json` contains `agents.current` and `stage_since`.
- [x] `after/01`–`07` artifacts exist and match the copy above.

### Execution evidence (2026-12-17)

- Full suite: `python -m unittest discover -s latveria/tests -p "test_*.py"` →
  **Ran 175 tests, OK (skipped=1)** (the Docker sandbox test).
- Focused: `python -m unittest latveria.tests.test_liveness latveria.tests.test_core`
  → Ran 29 tests, OK.
- Dashboard: `node --test latveria/tests/dashboard.test.mjs` → 16 pass.
- Plugin: `node --test plugin.test.ts` pass, `npx tsc --noEmit` clean,
  `npm run check-pack` → `package ok: 46 files`.
- `python -m ruff check latveria` clean; `python -m mypy --no-incremental`
  clean (43 files).
- Live capture: 64 `/jobs/` polls versus 3 `/swarm/` requests over ~2 minutes
  (before: one `/swarm/` request every 2 s).
- Index: `plan/evidence/ux-reliability-2026-12-17/after/README.md`.

---

## Phase 2 (P1) — Setup into a project and local mode

**Issues:** UX-04, UX-05, UX-06, UX-07 (`#4`, `#5`, `#6`, `#7`)

### Workstreams

- [x] **W1 — `job.py init` (`latveria/bin/job.py`).**
  - `job.py init [--source DIR] [--base BRANCH] [--force] [--sync] [--no-doctor]`
    (the global `--dry-run` previews it). Implemented as written, with the
    runtime corrected to `bin/`, `core/`, `adapters/`, `__init__.py`, config,
    checks, dashboard and README (the first attempt omitted `adapters/` and
    failed to import).
  - Requires a git work tree. Copies only the runtime engine into
    `<repo>/latveria/`; skips the copy when the source is the destination.
  - Detects `base_branch`: `git symbolic-ref --short refs/remotes/origin/HEAD`
    (strip `origin/`), else `main`, else `master`, else the current branch.
  - Writes `.latveria/` and `.worktrees/` into `.gitignore` once (no duplicates).
  - Writes `<data root>/engine.json`: `{source, version, files: {rel: sha256}}`.
  - Creates `.latveria/jobs/`, writes a config only when missing (merge missing
    keys otherwise; `--force` overwrites), sets `checks_argv` on Windows when
    `checks.ps1` is present.
  - Runs `doctor` at the end unless `--no-doctor`; `init` is idempotent and says
    what it did.
- [x] **W2 — Drift detection in `doctor` (UX-04).**
  - Compare the copied engine with `engine.json`; report
    `warn engine: N file(s) differ from <source> (run job.py init --sync)` with
    the first five names. `doctor --strict` promotes the warning to a failure.
  - `init --sync` re-copies runtime files from the recorded source (never an
    existing `config.json`) and refreshes the manifest; a plain `init` never
    re-baselines drift.
  - Test: init a temp repo, edit one copied file, assert `doctor` warns and
    `--strict` fails; `init --sync` restores and the next doctor is clean.
- [x] **W3 — Actionable engine-not-found (`bridge.ts`, `plugin.test.ts`).**
  - Keep every searched path, add the fix:
    ```text
    Latveria engine not found. Looked in:
      - <candidate 1>
      - <candidate 2>
    Fix: set LATVERIA_ENGINE (or the plugin "engine" option) to a folder that
    contains job.py, or run "python latveria/bin/job.py init" in the project.
    ```
  - Test asserts every candidate appears, plus `Fix:`, `LATVERIA_ENGINE` and
    `init`.
- [x] **W4 — Local jobs (`create --local`, UX-06).**
  - `job.py create --local <brief.md>` and
    `job.py create --local --title "<t>" --body "<b>"` (or `--body-file`).
  - Brief format: the first `# ` heading is the title, the rest is the body;
    no heading → first non-empty line is the title. Relative paths resolve
    against the repo. Documented in the README.
  - Build the issue-shaped record in memory (no `gh`), mark
    `"local": true`, `"issue": 0`, `repo`, and write `issue.md`,
    `local-issue.json` + `job.json`. The duplicate-issue check is skipped for
    local jobs; the job id is the identity.
  - GitHub side effects in `advance` (`comment`, `label`, `notify_needs_human`,
    `pr_state`) are skipped for local jobs. `operator()` falls back to the git
    user. A fake `gh` via `LATVERIA_GH` logs calls; the test asserts zero.
  - Local completion: at `approve`, `job.py merge <id>` merges the branch into
    the base branch in the main checkout (requires a clean tracked tree), then
    marks the job merged. The branch/worktree are kept unless `--prune`.
    `LATVERIA_DRY_ISSUE_FILE` remains supported; the README points at local
    jobs instead.
- [x] **W5 — Repo identity in state (UX-07).**
  - Record `"repo": str(REPO)` in every new job at create (and local jobs).
  - `summary`: group by repo with a heading when more than one known repo is
    present (the current repo first). `status`: text appends `[<repo name>]`
    for foreign jobs; `--json` includes `repo`.
  - `queue`: one stderr warning when foreign jobs are present.
  - `doctor`: reports the state root, whether it is an env override, and the
    job/repo counts.
  - Dashboard: repo filter chips when more than one repo is present; each card
    carries a repo tag; unknown (`repo` missing) stays unrecorded, not foreign.
  - Test with two fake repos sharing one `LATVERIA_STATE_ROOT`.

### Exit criteria

- [x] A fresh git repo goes from no Latveria to `doctor` OK with one `init`.
- [x] Editing a copied engine file makes `doctor` warn; `init --sync` fixes it.
- [x] The plugin error names every searched path and a fix command.
- [x] A local brief creates a job with no `gh` call and completes locally
  through merge (default keeps the branch; `--prune` removes it).
- [x] `summary`, `status` and the board show two repos sharing a state root
  without mixing them up.
- [x] Screenshots/logs: `after/08-init.log`, `after/09-doctor-drift.log`,
  `after/10-engine-error.txt`, `after/11-local-job.log`,
  `after/12-foreign-repos.jpeg`, `after/13-foreign-repos-filtered.jpeg`.

### Execution evidence (2026-12-17)

- Full suite: `python -m unittest discover -s latveria/tests -p "test_*.py"` →
  **Ran 185 tests, OK (skipped=1)** (the Docker sandbox test).
- `python -m unittest latveria.tests.test_init` → 7 tests OK.
- `python -m unittest latveria.tests.test_engine.EngineTestCase.test_local_job_runs_and_merges_without_github ...test_local_merge_prune_removes_the_branch`
  → 2 tests OK; the fake `gh` log is never written.
- `python -m unittest latveria.tests.test_liveness` → 9 tests OK (including
  the two-repo summary/status case).
- Dashboard: 19 node tests pass; plugin: 6 tests pass; `tsc` clean.
- `init` on a fresh repo copies 32 runtime files, detects `master`/`main`,
  writes the excludes and manifest, and `doctor` passes. Drift: warn (exit 0)
  → strict FAIL (exit 1) → `init --sync` → clean.
- `python -m ruff check latveria` clean; `python -m mypy --no-incremental`
  clean.
- Index: `plan/evidence/ux-reliability-2026-12-17/after/README.md`.

---

## Phase 3 (P1) — Orchestration ergonomics

**Issues:** UX-08, UX-09, UX-10, UX-11 (`#8`, `#9`, `#10`, `#11`)

### Workstreams

- [x] **W1 — `job.py next` (UX-08).**
  - `job.py next <job> [--json]`, with `resume` kept as an alias (same output).
  - Prints a copy-paste block:
    ```text
    job:     002-editor-focus-safe-panels
    stage:   intake (round 0)
    agent:   latveria-intake
    session: none (idle 24m)
    header:  Job: 002-.... Job folder: .... Main checkout: .... Worktree: ....
             Branch: .... Base: origin/master. Issue: #12.
    action:  spawn latveria-intake with the header below; then advance ...
    command: python latveria/bin/job.py advance 002-editor-focus-safe-panels spec
    ```
  - The header is built from `job.json` by one `job_header(job)` function, using
    the same text as `skills/latveria/SKILL.md`; `Base:` is `origin/<base>` when
    a remote exists, else `<base>`; local jobs say `Issue: local brief`.
  - Per-stage table `NEXT_STEPS` gives the agent, the action and the engine
    command. `--json` emits the same fields for the plugin.
- [x] **W2 — `job.py dashboard` (UX-09).**
  - `job.py dashboard [--host 127.0.0.1] [--port 0] [--no-open]`.
  - Serves, with a small stdlib `ThreadingHTTPServer` handler:
    `/` and `/dashboard.html` → the dashboard; `/jobs/*` → the state root;
    `/data/*` → the data root (missing directories are an empty 200 listing).
    Directory listings are generated, GET/HEAD only, request logging off, and
    every resolved path must stay under its root (traversal → 404).
  - Prints `http://127.0.0.1:<port>/dashboard.html?jobs=/jobs/&data=/data/` and
    opens it with `webbrowser.open` unless `--no-open`.
  - Integration test: spawn the command with `--port 0 --no-open`, parse the
    URL, GET `/`, `/jobs/`, `/jobs/<id>/job.json`, `/data/swarm/` (200),
    `/data/nope/` (empty 200) and `/jobs/%2e%2e/%2e%2e/secret` (404), then
    terminate.
- [x] **W3 — Worktree setup hook (UX-10).**
  - Config: `"worktree_setup_argv": []`, `"worktree_setup_timeout_s": 600`.
  - Runs immediately after the worktree exists (for the main job: right after the
    intake → spec transition, deliberately outside the engine lock so a long
    install cannot block other jobs), cwd = worktree, capture into
    `<job>/worktree-setup.log` via the process-tree timeout helper, append an
    event, and record `worktree_setup: {code, log, timed_out, seconds}` in
    `job.json`. Variant worktrees get the same hook with a per-variant log.
  - Non-blocking: a failure prints a warning and the job continues; the gate
    will fail for the real reason. Timeout kills the process tree.
  - Test: a setup argv that writes a dependency → the gate sees it and passes;
    a failing argv → advance still succeeds with the warning; a hanging argv →
    killed at the timeout.
- [x] **W4 — Safe dry-run merge (UX-11).**
  - `merge <job> [--prune]` under `LATVERIA_DRY_RUN=1`:
    - default: simulate the merge, print
      `would merge PR #N`, `would remove worktree <path>`,
      `would delete branch <branch>`, `keeping both; pass --prune to delete`,
      and **do not** transition to `merged` (the job stays `merging`);
    - `--prune`: the previous behaviour (transition + prune).
  - Real merges are unchanged. Test: dry merge keeps the branch and worktree;
  `--prune` removes them; a real merge still prunes.

### Exit criteria

- [x] `next` for every stage contains the agent, the header and a command.
- [x] `dashboard` serves the board and state on a free port with no manual URL.
- [x] A worktree with a setup hook can run the gate; a failed hook does not
  block the job.
- [x] A dry-run merge never deletes approved work without `--prune`.
- [x] Evidence: `after/14-next.log`, `after/15-dashboard-command.jpeg`,
  `after/16-worktree-setup.log`, `after/17-dry-merge.log`.

### Execution evidence (2026-12-17)

- `python -m unittest latveria.tests.test_liveness` → 14 tests OK (5 new
  `next` tests, including all stages, the `--json` fields and the `resume` alias).
- `python -m unittest latveria.tests.test_dashboard_server` → 1 test OK (real
  HTTP server: board, state, file, empty missing dir, traversal refused).
- Worktree setup: 3 tests OK (marker seen by the gate, failure non-blocking,
  timeout → code 124).
- Dry-run merge: the updated pipeline test keeps the branch/worktree, then
  `--prune` removes them.
- `python -m ruff check latveria` clean; `python -m mypy --no-incremental`
  clean.
- Full suite: `python -m unittest discover -s latveria/tests -p "test_*.py"` →
  **Ran 194 tests, OK (skipped=1)** (the Docker sandbox test).

---

## Phase 4 (P2) — Documentation and board polish

**Issues:** UX-12, UX-13 (`#12`, `#13`)

### Workstreams

- [x] **W1 — README quickstart (`latveria/README.md` and the root README).**
  - Quickstart: `init` → `create --local brief.md` → `next` → `dashboard`.
  - "Common confusions": state root and `LATVERIA_STATE_ROOT`; the legacy
    dry-run fixture versus local jobs; worktree dependencies and
    `worktree_setup_argv`; the dashboard URL and query parameters; child
    sessions (OC-01); local versus dry-run versus real GitHub jobs; foreign jobs
    in a shared state root.
- [x] **W2 — Reference and changelog.**
  - `docs/REFERENCE.md`: new commands (`init`, `next`, `dashboard`,
    `agent-start`, `agent-done`, `create --local`, `merge --prune`) and config
    keys (`worktree_setup_argv`, `worktree_setup_timeout_s`).
  - `CHANGELOG.md`: one `0.4.0` entry per phase; no version bump until the
    final PR (Phase 6).
- [x] **W3 — Idle versus active time (UX-13).**
  - The elapsed presentation from Phase 1: `active 12m` while an agent is live,
    `idle 24m` otherwise, `done 3h05m` for terminal jobs; the time label's title
    carries the absolute timestamp it counts from.
  - Dashboard tests for the three cases with a fixed clock, plus the title.

### Exit criteria

- [x] A new user can go from clone to a rendered board using only the README.
- [x] Every new command and key is in `REFERENCE.md`.
- [x] The board never says "24m" without saying whether it was active or idle.
- [x] Evidence: the README/CHANGELOG/REFERENCE changes, `after/01` and
  `after/03` (idle vs active on the board), and the 20 dashboard tests
  (including the absolute-timestamp title).

### Execution evidence (2026-12-17)

- `node --test latveria/tests/dashboard.test.mjs` → 20 pass.
- Full suite: `python -m unittest discover -s latveria/tests -p "test_*.py"` →
  **Ran 194 tests, OK (skipped=1)** (the Docker sandbox test).
- No Markdown renderer is installed here, so the README evidence is the file
  itself; every command it documents is proven by an earlier capture
  (`08-init.log`, `11-local-job.log`, `14-next.log`, `15-dashboard-command`).

---

## Phase 5 (note) — OpenCode child-session visibility (OC-01)

**Not Latveria code.** This is an OpenCode limitation; the plan only records it
and verifies the workaround.

### Workstreams

- [x] **W1 — Document the workaround** in "Common confusions": child sessions
  (subagents) are hidden from `opencode session list`; use
  `opencode api GET /api/session` and filter by `parentID`, or the desktop UI.
- [x] **W2 — Capture the OpenCode surface evidence** (real session, no mockup):
  - `opencode/01-tools.txt` — the loaded plugin and the registered Latveria
    tools (`latveria_job`, `latveria_gate`, `latveria_route`,
    `latveria_status`). This OpenCode build has no tool-listing endpoint
    (`/api/tool`, `/api/tools`, `/api/session/<id>/tools` → 404), so the names
    come from the plugin source while the plugin list is runtime output.
  - `opencode/02-agents.txt` — the Doombot roster from the running server
    (`opencode api GET /api/agent`, filtered: 8 of 15 agents);
  - `opencode/03-status.txt` — the engine status output `latveria_status`
    wraps, on the demo state;
  - `opencode/04-child-sessions.txt` — `opencode session list` versus
    `opencode api GET /api/session`, proving the workaround.
  No screenshot of the OpenCode chrome is possible from this session (it
  exposes no web/desktop view), so these are the raw transcripts the plan
  allows.
- [x] **W3 — Upstream issue draft** at
  `plan/evidence/ux-reliability-2026-12-17/opencode/upstream-issue.md`
  (title, reproduction, expected `--children`/parent filter). Filing it is the
  owner's call; it is not filed.

### Exit criteria

- [x] The limitation and the workaround are documented in the README.
- [x] The OpenCode evidence exists (text captures, explained above).

### Execution evidence (2026-12-17)

- `opencode plugin list` → the Latveria plugin is loaded from this repo.
- `opencode api GET /api/agent` → 8 Latveria subagents among 15 agents.
- `opencode session list` → 21 sessions, none with a parent;
  `opencode api GET /api/session` → 50 sessions, 37 with `parentID`.
- No screenshots: the OpenCode surface has no page this session can capture.

---

## Phase 6 — Final PR and evidence pack

### Branch and commits

- Branch `ux-reliability-2026-12-17` from the current `audit-2026-12-17` head
  (PR #4 is still open; the new PR is stacked on it and says so).
- One commit per phase (`fix(state): ...`, `feat(init): ...`, ...), each
  green before the next; the plan checkboxes are updated in the same commit.
- Version `0.4.0` in `plugin.json`, the OpenCode `package.json`/lockfile,
  README badge and CHANGELOG in the release commit.

### Test matrix (all must run on Windows and in CI)

| Layer | Command | What it proves |
| :--- | :--- | :--- |
| Engine unit | `python -m unittest latveria.tests.test_core latveria.tests.test_robustness` | validation and malformed input |
| Engine integration | `python -m unittest latveria.tests.test_engine` | real git repos, full pipeline, locks, worktrees |
| Forge | `python -m unittest latveria.tests.test_forge` | forge rounds against fake `gh` |
| Dashboard | `node --test latveria/tests/dashboard.test.mjs` | real script text in vm |
| Plugin | `node --test plugin.test.ts` (in `.opencode/plugins/latveria`) | bridge/paths/agents |
| Types | `npx tsc --noEmit` | TS surface |
| Lint | `python -m ruff check latveria` | style |
| Types (Py) | `python -m mypy --no-incremental` | static types |
| Packaging | `npm run check-pack` | published contents |
| HTTP | `job.py dashboard` integration test | server, traversal, empty swarm |
| Manual | browser click-through + OpenCode session | screenshots and the real UX |

Full suite before the PR:
`python -m unittest discover -s latveria/tests -p "test_*.py"`.

Results (2026-12-17, `0.4.0`): **194 Python tests OK** (1 Docker test skipped),
20 dashboard tests, 6 plugin tests, `tsc` clean, `check-pack` 46 files, ruff
and mypy clean.

### Screenshot click-through (exact script for the final capture)

The final pack reuses the captures from Phases 1–3 (indexed in
`plan/evidence/ux-reliability-2026-12-17/`): no board UI changed after them
except the time-label `title`, which a still cannot show. The OpenCode chrome is
not capturable in this session, so its surface is the Phase 5 text captures. The
script below is the recipe when a fresh capture is wanted:

1. `python latveria/tests/fixtures/ux_demo.py` → state root with jobs 001–003.
2. `python latveria/bin/job.py dashboard --no-open --port 0` → open the URL.
3. Screenshot the board → `01-board-overview.png`.
4. Click job 003 (live) → drawer → `02-drawer-live-agent.png`.
5. `agent-done 003 build`; wait one poll; screenshot job 002 and 003 →
   `03-idle-vs-running.png`; footer shows the live count.
6. `agent-start 002 intake ses_demo002`; screenshot →
   `04-run-agent-started.png`.
7. Advance 002 out of intake; screenshot → `05-agent-cleared.png`.
8. Click a campaign card if one exists; otherwise capture the network log with
   ≤3 `swarm/` requests in 60 polls → `06-campaign-backoff.png`.
9. `job.py next 002-...` in the terminal → `07-next-command.png`.
10. Create a second repo sharing the state root → `08-repo-filter.png`.
11. Open the OpenCode surface → the four Phase 5 captures.

### PR body template

```text
## What
- P0: truthful liveness (agent sessions in job.json, board running/idle/stale,
  quiet campaign polling).
- P1: job.py init + doctor drift, actionable engine error, local jobs,
  repo-aware state, job.py next, job.py dashboard, worktree setup hook,
  safe dry-run merge.
- P2: README quickstart and common confusions, idle/active elapsed.
- Note: OpenCode child-session visibility documented and reported upstream.

## Evidence
- Tests: <count> Python tests OK, node dashboard/plugin tests, ruff, mypy, tsc,
  check-pack.
- Screenshots: plan/evidence/ux-reliability-2026-12-17/ (dashboard + OpenCode).
- Per issue: see the traceability table in plan/phase-11-ux-reliability.md.

## Release
- 0.4.0; npm publish and Marketplace submission after merge (owner).
```

### Definition of Done

- [x] All 14 items are fixed, documented or explicitly declared out of scope
  with a reason (OC-01 is documented).
- [x] Full suite green; ruff, mypy, tsc, node tests and check-pack green.
- [x] The evidence index `plan/evidence/ux-reliability-2026-12-17/README.md`
  links every screenshot and log to the issue it proves.
- [x] Before/after screenshots exist for every dashboard change; the OpenCode
  surface is captured or explained.
- [x] `0.4.0` is aligned across manifests, README and CHANGELOG.
- [x] PR opened: [#5](https://github.com/aditya-deokar/project-latveria/pull/5)
  (stacked on #4) with the template above and the plan checkboxes updated.

---

## Risks and mitigations

| Risk | Mitigation |
| :--- | :--- |
| Liveness becomes a second source of truth that drifts from the agent. | `job.py` is the only writer; transitions clear the current agent; stale is visible, never silently "running". |
| `init` overwrites a project's customized engine/config. | Never overwrite `config.json`; `--force`/`--sync` are explicit; drift is warned first. |
| Local jobs accidentally call GitHub. | A failing `gh` shim in every local-job test. |
| Screenshots go stale as the UI changes. | Capture at the end of each phase from the real board; the final click-through regenerates them. |
| The dashboard server becomes an open file server. | Bind 127.0.0.1, GET/HEAD only, resolved-path containment, traversal test. |
| Dry-run semantics diverge from real merges. | One shared merge path; only the prune decision is gated by `--prune`. |

---

## Appendix — Source report (verbatim)

The report below came from running jobs 001 (merged) and 002 (parked) with the
engine deployed in `C:\Users\adity\Documents\broll-maker\velora`. It is kept
verbatim so nothing is lost in the mapping above.

> ## Latveria UX / reliability issues found while running a real job (2026-12-17)
>
> Repo context: Latveria engine deployed into `C:\Users\adity\Documents\broll-maker\velora`
> (engine copy at `latveria/`, jobs at `.latveria/jobs/`). Two jobs ran: 001 (merged) and 002 (parked).
>
> ### P0 - The board lies about status
>
> 1. **"Running" is derived from stage, not from a live agent.**
>    Evidence: job 002-editor-focus-safe-panels sat in stage `intake` for 24+ minutes with NO agent
>    session in existence (verified via `opencode api GET /api/session`; no intake.md written).
>    The board showed a green dot and the footer said "1 running". `job.py resume` said
>    "intake -> respawn latveria-intake".
>    Expected: the card shows "waiting for intake agent" (idle) vs "intake running" (live), driven by
>    a recorded agent session state, not by the stage name. Footer counts only live agents.
>
> 2. **No agent session tracking in job state.**
>    Evidence: job.json has no field linking a stage to the OpenCode subagent session that runs it;
>    the only way to find sessions was `opencode api GET /api/session` (child sessions are hidden
>    from `opencode session list`).
>    Expected: `job.py agent-start <id> <stage> <session-id>` / `agent-done <id> <stage>` recorded in
>    job.json + events.jsonl; `status --json` exposes agents.current; the board can link to the
>    session and detect staleness (e.g. stage unchanged for N minutes with no live agent).
>
> 3. **Dashboard polls a missing path and spams 404s.**
>    Evidence: browser/server log repeats every 2s:
>    `GET /.latveria/swarm/ HTTP/1.1" 404 -` when no swarm campaign exists.
>    Expected: treat a missing swarm dir as "no campaign" (single quiet 404 or an existence check),
>    and only poll it when swarm is enabled.
>
> ### P1 - Setup and local mode
>
> 4. **No install path into a project.**
>    Evidence: engine had to be copied by hand, config.json edited by hand (base_branch main->master,
>    checks command), and gitignore entries appended by hand. The copy then drifted (~170 lines in
>    job.py) and nothing warned.
>    Expected: `job.py init` scaffolds engine + config + excludes, detects base_branch, runs doctor.
>    `job.py doctor` reports engine drift against a configured source.
>
> 5. **Native tools fail with a dead end.**
>    Evidence: `tools.latveria.status()` -> "Latveria engine not found (looked in:
>    ...\latveria\bin). Set LATVERIA_ENGINE or the plugin 'engine' option".
>    Expected: the error names the searched paths AND the fix command; `init` wires the engine.
>
> 6. **Dry-run needs a hand-written fake GitHub issue.**
>    Evidence: `job.py create` in LATVERIA_DRY_RUN=1 reads LATVERIA_DRY_ISSUE_FILE, an undocumented
>    JSON mimicking `gh issue view --json number,title,body,author,labels,state,url,comments`.
>    Expected: `job.py create --local <brief.md>` (or --title/--body) builds issue.md + job.json with
>    no gh call and no fixture, documented in the README.
>
> 7. **State root can mix jobs from different projects.**
>    Evidence: running doctor in velora reported the state root under
>    "C:\Users\adity\Documents\Project Latveria\.latveria\jobs" because of an inherited env override.
>    Expected: job.json records its repo; summary/board group by repo or warn on foreign jobs.
>
> ### P1 - Orchestration ergonomics
>
> 8. **`resume` prints prose, not an action.**
>    Evidence: "002-...: intake -> respawn latveria-intake".
>    Expected: `job.py next <id>` prints the exact agent name + header + engine command to copy-paste.
>
> 9. **The board must be served by hand.**
>    Evidence: needed `python -m http.server 8765` plus the URL
>    `http://127.0.0.1:8765/latveria/dashboard.html?jobs=/.latveria/jobs/`.
>    Expected: `job.py dashboard` starts the server on a free port and prints/opens the correct URL.
>
> 10. **Fresh worktrees cannot run checks.**
>     Evidence: a new git worktree has no node_modules, so the gate would fail until a junction was
>     created by hand.
>     Expected: config `worktree_setup_argv` run right after worktree creation (link deps / install),
>     reported but non-blocking on failure.
>
> 11. **Dry-run merge destroys approved work.**
>     Evidence: `job.py merge` under LATVERIA_DRY_RUN=1 advances to `merged`, which deletes the
>     worktree and `latveria/<job-id>` branch - the approved commits vanish unless merged out first.
>     Expected: dry-run merge keeps the branch/worktree by default and prints what it would delete;
>     `--prune` opts in.
>
> ### P2 - Polish
>
> 12. README quickstart around init -> local job -> board, plus a "Common confusions" section
>     (state root, dry-run fixture, worktree dependencies, dashboard URL).
> 13. Elapsed time on the board keeps counting for a job no agent is working on ("24m"), implying
>     activity. Show "idle 24m" vs "active 24m" once liveness exists.
>
> ### Not Latveria (note for OpenCode)
> 14. `opencode session list` hides child sessions; only `opencode api GET /api/session` shows them
>     with parentID. A `--children` / parent filter in the CLI would make subagents inspectable.
