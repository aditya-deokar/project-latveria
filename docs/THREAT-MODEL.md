# Project Latveria — Threat Model

**Status:** living document · **Date:** 2026-12-17 · **Applies to:** 0.2.x
**Companions:** `DESIGN.md` §7 (trust boundaries), `swarm-docs/06-safety-and-guardrails.md`,
`docs/REFERENCE.md`.

This model covers the Latveria engine, the two surfaces (Antigravity, OpenCode),
the agents it orchestrates, the state and data roots, the gate and forge, and
the board. It does not cover the host operating system or the model provider
(see §8).

---

## 1. System and data flow

```text
 GitHub issue ──quoted──▶ issue.md ──▶ intake ─▶ route ─▶ spec ─▶ builder (worktree)
                                                                     │
 GitHub PR ◀──── gh ──── job.py (sole writer of job.json) ◀── advance ─┘
                            │  ▲
              gate.py ──────┘  │  forge.py (comparative evidence)
              (checks run in the job worktree, as the user)
                            │
                     state root (.latveria/jobs) ── board, campaigns (.latveria/)
                            │
                     surfaces: Antigravity hook · OpenCode permissions · dashboard
```

Trust boundaries, outermost first:

| # | Boundary | What crosses it |
| :--- | :--- | :--- |
| B1 | GitHub → Latveria | Issue text, comments, PR state (untrusted input, quoted as data) |
| B2 | Human → Latveria | Labels, feedback, rejection reasons, merges (trusted authority) |
| B3 | Agent → engine | Artifact markdown, build commits, variant branches (semi-trusted; validated) |
| B4 | Job branch → gate | Arbitrary code that the checks execute (untrusted by design) |
| B5 | Engine → host | git/gh commands, worktrees, Docker (the user's credentials) |
| B6 | Board/state → agents | Shared memory and job facts (data, never policy) |
| B7 | Package registry → install | npm and pip packages (supply chain) |

---

## 2. Assets

| Asset | Why it matters | Owner |
| :--- | :--- | :--- |
| Merge authority over `main` | The final decision; agents must never hold it | `job.py merge` under human policy |
| Job state and event log | The record that makes recovery and evidence possible | `job.py` |
| Human attention | The product's scarce resource | The operator |
| Credentials (git/gh tokens, SSH keys, cloud keys) | Compromise is lateral movement | The host |
| The evaluator (checks, config, core, forge thresholds, hidden tests) | Whoever edits it decides what "good" means | The main checkout |
| Board and campaign state | Shared memory and bounded search records | The engine |
| Source code and worktrees | The work product | The repository |
| Distribution packages | Run on every user's machine | The publisher |

---

## 3. Actors and their capabilities

| Actor | Can | Cannot (or is not trusted to not) |
| :--- | :--- | :--- |
| Human operator | Everything on the host; merges; edits policy | — (the authority) |
| Host surface (Antigravity/OpenCode) | Enforce tool permissions; run the plugin | Not assumed correct: hooks fail open |
| Agent (Doombot, model-driven) | Read context; write designated artifacts; run tools its surface allows | Must not merge, mark ready, edit job state or push outside its branch |
| Builder on a job branch | Run arbitrary code in its worktree; commit; push its branch | Should not read credentials or touch the main checkout |
| Issue author / commenter | Supply text that becomes `issue.md` | Cannot change policy or state directly |
| Board poster | Append scrubbed, rate-limited text | Cannot forge `kind: engine` through the CLI |
| Malicious branch / PR | Ship code the gate will execute | Cannot keep a weakened check (protected paths) |
| Package publisher / registry | Supply plugin and engine code | Pinned by lockfile and review |

Agents are **not trusted**: they are capable of anything their tools allow,
and a prompt injection can persuade them. The engine, not the agent, is the
authority.

---

## 4. Threat catalog

| ID | Threat | Impact | Mitigation today | Residual risk |
| :--- | :--- | :--- | :--- | :--- |
| T1 | Prompt injection through issue text, board entries, logs, mission files | An agent takes an unwanted action | Text is quoted as data; engine validates every transition; board cannot change policy; permissions limit tools | A model can still be persuaded within its permissions. Keep credentials out of its environment |
| T2 | Malicious branch code executed by the gate | Credential theft, host compromise | Protected-path changes refuse the verdict **before** checks run; credential-shaped env vars are withheld (`checks_env_allow` overrides); optional container sandbox | Branch code still runs as the user with filesystem access. Use L2 sandbox for untrusted repos |
| T3 | Agent pushes elsewhere or merges | Wrong code on `main` | Merges only through `job.py merge`; prompts say never; PR ready/merge only there | Agents inherit git/gh credentials. Scope them or run sandboxed |
| T4 | Agent edits job state or the event log | Forged evidence, lost recovery | `job.py` is the sole writer; Antigravity hook denies `job.json`/`events.jsonl`; OpenCode deny rules | Shell tools bypass the hook (defense-in-depth only) |
| T5 | Evaluator tampering: weaken the checks, forge thresholds, core, benchmark | False PASS / false MERGE | `protected_paths` covers checks, config, bin, core, adapters, hooks and bench tasks; gate runs the main checkout's script; hook denies writes | Hidden tests are still readable from the main checkout |
| T6 | Board poisoning or secret leakage | Bad advice; leaked token | Quoted digest; best-effort scrubbing; length/rate limits; `kind: engine` reserved | Unusual secret formats survive; a model may follow hostile text (T1) |
| T7 | A wrong change is merged | Quality or safety regression | Deterministic gate; independent reviews; approver; forge comparison in swarm mode; human merge default | The approver is an agent; a human-set policy decides |
| T8 | Interrupted transition loses state or gets stuck | Orphaned side effects; manual repair | Intent → outcome event log; atomic job writes; forced escalation in recovery | Crash points are not exhaustively tested |
| T9 | Concurrent commands race on slots or ids | Over-admission, duplicate ids | Repo-level engine lock around create/resume/feedback/recover; per-job locks | External processes that edit files by hand |
| T10 | Dashboard script injection | Script runs in the operator's browser | Fields are escaped; local static origin; `jobs` parameter is escaped | A hostile `job.json` field could still reach an unescaped sink if a future edit regresses |
| T11 | Supply-chain compromise | Arbitrary code on every install | npm dependency pinned (`^2.5.1`, lockfile); no Python third-party deps; CI permissions are read-only | No registry audit; the OpenCode host itself is trusted |
| T12 | Runaway cost or time | Budget burn, stuck jobs | Checks timeout with tree kill; forge deadline; campaign budget/round/candidate/wall-clock caps; concurrency limit | Cost capture from surfaces is manual, so the dollar budget needs `cost_tracking` |
| T13 | Secrets in logs or artifacts | Credential exposure | Checks log stays in the job folder; board scrubs; env scrubbing for checks | Job artifacts are plain files under the state root |
| T14 | Hidden-test leakage | The benchmark is gamed | `bench.py prepare` never copies hidden tests; tasks are protected paths | Agents in the main checkout can read them; true isolation is an open ADR |
| T15 | Read-only plugin install breaks state writes | Lost work | ADR-0002: repo `.latveria/jobs`, `PLUGIN_DATA/jobs` fallback | The hook cannot always see the fallback root (it guards both when `PLUGIN_DATA` is set) |
| T16 | Agent floods the board | Noise, stalled loops | Rate limit, max length, single line, compaction | The author field is caller-supplied, so limits are advisory against a determined caller |

---

## 5. Isolation ladder

Use the weakest isolation that is sufficient; escalate with need.

| Level | Where code runs | Credentials | Use |
| :--- | :--- | :--- | :--- |
| **L0** | Job worktree on the host (default) | The user's | Trusted repositories, delivery |
| **L1** | Variant side worktrees on the host | The user's | Opt-in variant builders |
| **L2** | Container on the host: read-only worktree, scratch workspace, no network by default, dropped capabilities | None in the container; the host engine does git/PR | Hardened local mode (`sandbox.py`) |
| **L3** | Container on a separate machine, egress limited to the model endpoint | None on the machine | Open-ended self-improvement (not built) |

The gate and forge stay on the host and remain the only judges and writers.

---

## 6. Testable invariants

| Invariant | Enforced by | Test |
| :--- | :--- | :--- |
| Only `job.py` writes `job.json` | Sole-writer design; hook; permission rules | `test_hook`, `test_engine` |
| A branch cannot keep a weakened judge | `protected_paths`, checked before checks | `test_gate_fails_on_protected_path`, `test_gate_does_not_run_checks_on_protected_changes` |
| Merging goes through the engine | `job.py merge`; no agent merge tool | Pipeline prompts; no code path from agents |
| Checks never see credential env vars by default | `scrubbed_env` in `gate.py` | `test_gate_withholds_credential_environment` |
| Recovery can always park a stuck job | Forced journaled escalation | `test_recovery_escalates_dangling_intent_from_every_stage` |
| The sandbox has no host network or credentials by default | `core/sandbox.py`, `sandbox.py` | `test_sandbox` |
| Campaign limits bind | `job.py swarm` caps | `test_swarm_candidate_and_wall_clock_limits` |

---

## 7. Accepted risks

These are known, documented and accepted for L0 delivery; each has a path out.

1. **Branch code runs on the host during the gate.** Protected paths stop a branch from weakening its judges, and credentials are scrubbed from the checks environment, but the code still runs with the user's filesystem access. Path out: L2 sandbox for the gate.
2. **Agents inherit host credentials.** The engine enforces the merge path, but an agent with a shell can call `git`/`gh` directly. Path out: scoped credentials or credential-free sandboxes.
3. **Prompt injection is contained, not eliminated.** The engine validates every transition, but a model can act within its tools. Path out: least privilege plus isolation.
4. **Hidden benchmark tests are readable from the main checkout.** They are protected from modification; secrecy needs a separate hidden root (ADR-0011).
5. **Dollar budgets need cost data.** With `cost_tracking` off, the campaign's candidate, round and wall-clock caps are the effective limits.

---

## 8. Out of scope

- OS compromise, kernel exploits, or another local user on the machine.
- The model provider or the host surface's own vulnerabilities.
- Physical access and social engineering of the operator.
- Marketplace account compromise.
- Denial of service by deleting the state root (that is data loss, mitigated by backups, not prevented).

---

## 9. Review triggers

Update this model when: a new engine command or surface tool can write outside its job; protected paths change; the sandbox reaches the delivery path; credentials move; the board or benchmark becomes part of a merge decision; or a security incident occurs.
