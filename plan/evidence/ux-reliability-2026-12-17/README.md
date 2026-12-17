# Evidence pack — UX / reliability remediation (2026-12-17)

Release `0.4.0`. Everything here is real command output or an unedited browser
capture; there are no mockups.

## Folders

| Folder | What it proves | Index |
| :--- | :--- | :--- |
| `before/` | The 2026-12-17 report reproduced at `0.3.0`: the board lying about "running", `/swarm/` 404 spam, hidden child sessions, the dry-run fixture, `resume` prose, a foreign state root. | [`before/README.md`](before/README.md) |
| `after/` | The fixes: truthful liveness, campaign backoff, `init` + drift, local jobs, repo filter, `next`, the dashboard server, worktree setup, safe dry-run merge. | [`after/README.md`](after/README.md) |
| `opencode/` | The OpenCode surface: loaded plugin and tool registrations, the 8-agent Doombot roster, status output, child-session visibility, and the upstream issue draft. | below |

## OpenCode surface

| Artifact | Shows | Issue |
| :--- | :--- | :--- |
| `opencode/01-tools.txt` | `opencode plugin list` shows Latveria loaded; the four `latveria_*` tools from the plugin source (this build has no tool-listing endpoint). | UX-05 / OC-01 |
| `opencode/02-agents.txt` | `opencode api GET /api/agent`: 8 Latveria subagents among 15. | OC-01 |
| `opencode/03-status.txt` | The engine status output the `latveria_status` tool wraps. | UX-01 |
| `opencode/04-child-sessions.txt` | `opencode session list` hides children (21 listed, 0 with a parent) while the API returns 50 (37 children). | OC-01 |
| `opencode/upstream-issue.md` | Draft upstream report (not filed; the owner decides). | OC-01 |

## Notes

- Screenshots are JPEG exports from the in-app browser. The OpenCode app chrome
  is not exposed as a page in this session, so the OpenCode surface is captured
  as text transcripts instead.
- Logs were captured on Windows inside throwaway temp repositories; the paths in
  them are those temp repos, not this checkout.
- The plan that produced this pack is
  [`plan/phase-11-ux-reliability.md`](../../phase-11-ux-reliability.md).
