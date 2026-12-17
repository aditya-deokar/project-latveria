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
