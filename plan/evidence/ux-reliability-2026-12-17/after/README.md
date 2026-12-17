# After evidence — Phase 1 (truthful liveness)

Captured after the Phase 1 changes, from the same demo fixture as the
"before" run (`latveria/tests/fixtures/ux_demo.py`), served with
`python -m http.server 8791`. Screenshots are unedited JPEG exports from the
in-app browser.

The demo has `002-editor-focus-safe-panels` (intake, **no agent**) and
`003-live-build` (build, recorded agent `ses_demo003`).

## Index

| Artifact | What it shows | Issue |
| :--- | :--- | :--- |
| `01-board-idle-vs-running.jpeg` | 002 is `waiting for latveria-intake · idle 24m` (amber); 003 is `latveria-builder running · 11m` (green). Footer: `1 running · 1 idle`. | UX-01 |
| `02-board-running.jpeg` | After `agent-start 002 intake ses_demo002`: 002 runs, footer `2 running · 0 idle`. | UX-02 |
| `03-board-idle.jpeg` | After `agent-done 002 intake`: 002 is waiting again, footer `1 running · 1 idle`. | UX-01/02 |
| `04-footer-running.jpeg` | Footer element in the running state. | UX-01 |
| `05-session-chip.jpeg` | 002's card with the recorded `ses_demo002` session chip. | UX-02 |
| `06-footer-idle.jpeg` | Footer element after the agent finished. | UX-01 |
| `07-campaign-backoff.log` | 3 `/swarm/` requests while the board polled 64 times; before the fix it was one every 2 s. | UX-03 |

## Reproduce

```powershell
python latveria/tests/fixtures/ux_demo.py --root "$env:TEMP\opencode\latveria-ux-demo"
python -m http.server 8791 --directory "$env:TEMP\opencode\latveria-ux-demo"
# open http://127.0.0.1:8791/dashboard.html?jobs=/jobs/
$env:LATVERIA_STATE_ROOT = "$env:TEMP\opencode\latveria-ux-demo\jobs"
python latveria/bin/job.py agent-start 002-editor-focus-safe-panels intake ses_demo002
python latveria/bin/job.py agent-done 002-editor-focus-safe-panels intake --session ses_demo002
```

## Phase 2 (init, drift, local jobs, repo identity)

| Artifact | What it shows | Issue |
| :--- | :--- | :--- |
| `08-init.log` | `init` in a fresh repo: 32 runtime files, detected base branch, gitignore excludes, manifest, then all `doctor` checks pass. | UX-04 |
| `09-doctor-drift.log` | After editing a copied file: `doctor` warns (exit 0), `doctor --strict` fails (exit 1), `init --sync` restores from the recorded source, `doctor` is clean again. | UX-04 |
| `10-engine-error.txt` | The bridge error lists both searched paths and the fix (`LATVERIA_ENGINE`, plugin option or `init`). | UX-05 |
| `11-local-job.log` | `create --local` with a failing `gh` shim first on `PATH` (never called), the recorded job fields, and both local-merge tests passing. | UX-06 |
| `12-foreign-repos.jpeg` | The board with jobs from `velora` and `Project Latveria`: repo filter chips and a repo tag per card. | UX-07 |
| `13-foreign-repos-filtered.jpeg` | Clicking the `velora` chip leaves only velora's jobs. | UX-07 |

Notes: the demo's `repo` fields were set for the screenshots (the fixture does
not assign repositories). `09` runs inside a throwaway git repo; the paths in
the log are that repo.

## Phase 3 (next, dashboard, worktree setup, safe dry-run merge)

| Artifact | What it shows | Issue |
| :--- | :--- | :--- |
| `14-next.log` | `next` for an idle job and a live one, `--json`, and `resume` as the alias. | UX-08 |
| `15-dashboard-command.jpeg` | The board served by `job.py dashboard` itself (no `http.server`, no hand-built URL). | UX-09 |
| `16-worktree-setup.log` | The three setup tests: the gate sees a file the setup created, a failure does not block, a timeout kills the process. | UX-10 |
| `17-dry-merge.log` | A dry-run merge keeps the branch and worktree; `--prune` deletes them. | UX-11 |
