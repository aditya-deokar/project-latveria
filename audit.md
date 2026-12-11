# Project Latveria — System Audit

**Date:** 2026-12-11
**Perspective:** AI engineer + QA engineer
**Scope:** the complete repository at `0.1.0` plus the swarm track
(S0–S5): engine (`latveria/bin/`, `latveria/core/`), adapters, surfaces,
tests, config, docs and the new board / variants / forge / campaigns /
sandbox subsystems.
**Method:** line-by-line review of the engine and core, the test suite,
the config, the CI workflow, the OpenCode bridge, and targeted experiments
(106 tests pass, 1 Docker test skipped). Findings are grounded in the code,
not in the docs' claims.

---

## 1. Executive summary

The system is well-architected for its age: one deterministic state machine,
a single writer for job state, protected paths, quoted untrusted text, a
write-ahead event log, cross-platform intent and a real test suite
(106 tests). The core design is sound and the invariants are documented.

What is **not** yet reliable is the perimeter around that core:

1. **Trust is instruction-level, not enforced.** The gate executes branch
   code as the user; agents with shells inherit the user's git/gh credentials.
   S5 gives us an isolation primitive, but it is not on the delivery path and
   was never executed in this environment.
2. **Several advertised safety controls are inert.** `cost_usd` is never
   updated, so campaign budgets, the dashboard cost column and cost metrics
   all read `$0.00`; `retry`, `cost_tracking` and `prices_usd_per_mtok` are
   unused config.
3. **Crash and concurrency windows exist.** The WAL is written after side
   effects, and create/slot allocation is check-then-act.
4. **The GitHub side is untested.** Every engine test is dry-run; the real
   `gh` paths (labels, comments, PRs, merge) have no coverage.
5. **The swarm track is a harness, not yet a validated improvement loop.**
   Its engine pieces are tested; its promised outcomes (noise number,
   variant advantage, forge calibration, a merged campaign improvement)
   all depend on pilot data that does not exist.

**Verdict:** suitable for continued development and structured pilot work;
not yet suitable for unattended production delivery without addressing the
P0 list in §7. The architecture deserves the trust; the current operational
envelope does not yet.

---

## 2. Severity legend

| Severity | Meaning |
| :--- | :--- |
| **High** | Can lose state, leak credentials, bypass a documented safety property, or make a safety control silently ineffective. Fix before real use. |
| **Medium** | Produces wrong evidence or behavior in realistic conditions; degrades reliability or trust. Fix before v1. |
| **Low** | Edge case, polish, documentation or maintainability. |
| **Info** | Observation or deliberate trade-off worth recording. |

---

## 3. Findings

### A. Security and trust boundaries

#### AUD-001 · High · Gate executes branch code with host privileges
`latveria/bin/gate.py` runs the configured checks with `cwd=<worktree>`.
The docstring says it runs "the main checkout's checks", but a relative
script path (`bash latveria/checks.sh`, `python latveria/checks.py`) resolves
inside the job worktree. Protected paths prevent a branch from *keeping* a
weakened check, but the branch's code (including its tests) is executed
first, as the user, with the user's environment. A malicious or
prompt-injected branch can read credentials or make network calls during its
own gate run.
**Recommendation:** resolve the check command from the main checkout
(absolute path or copy), fail fast on protected-path changes *before*
running anything, and run untrusted checks inside the S5 sandbox. Document
the residual exposure until then.

#### AUD-002 · High · Agent push/gh scope is instruction-only
The docs promise agents push only `latveria/<job-id>` and merges happen only
through `job.py merge`. Nothing technical enforces that: a builder with
`run_command` inherits the user's git and gh credentials and can push
elsewhere or call `gh` directly. The OpenCode permission rules and the
Antigravity sandbox policy reduce but do not prove this.
**Recommendation:** enforce scope with per-worktree credentials or a
credential broker, or run agents in the sandbox with no credentials (S5).
Until then, state plainly in `DESIGN.md` that this is a policy, not a
boundary.

#### AUD-003 · Medium · Sandbox env passthrough can carry credentials
`latveria/bin/sandbox.py --env NAME` forwards any named variable, including
`GH_TOKEN` or `AWS_*`. The "no credentials" promise depends on caller
discipline.
**Recommendation:** refuse credential-shaped names by default
(`GH_*`, `GITHUB_*`, `AWS_*`, `AZURE_*`, `SSH_*`, `*TOKEN*`, `*KEY*`,
`*SECRET*`) with an explicit `--allow-secret NAME` override.

#### AUD-004 · Medium · Path traversal through job-id arguments
`job.py resolve/load`, `gate.py resolve_job_id`, `route.py resolve_job_id`,
`sandbox.py _job`, `forge.py _resolve` and `metrics.py _job_dirs` all join a
user-supplied string to the state root (`STATE / arg / "job.json"`).
`job.py board post --job ../../x` will happily inspect a directory outside
the state root. This is not a privilege boundary against the operator, but it
breaks the "state lives under the state root" invariant and lets an agent
probe arbitrary paths.
**Recommendation:** validate ids as a single path component
(`^[0-9]{3}-[a-z0-9-]+$` for jobs, `^c-[0-9]{3}$` for campaigns) and verify
`(STATE / id).resolve().parent == STATE.resolve()`.

#### AUD-005 · Medium · Prompt injection through agent inputs remains
Issue text, board entries, logs and artifacts are quoted as data, and the
board cannot change policy or state. But the consumer is a language model: a
hostile entry can still persuade an agent to run commands. The real
containment is permissions plus isolation plus keeping secrets out of the
agent environment (AUD-001/AUD-002).
**Recommendation:** keep the engine authoritative; add an adversarial
fixture corpus to the prompt tests; never put credentials in an agent's
environment.

#### AUD-006 · Medium · Board scrubbing is best-effort
`latveria/core/board.py::scrub` redacts values of environment variables with
credential-like names and a few token shapes. Secrets pasted from files,
configs or unusual formats survive.
**Recommendation:** document that the board is not a secret store; add a
periodic scan and a policy that secrets never belong in prompts or board
posts.

#### AUD-007 · Low · Hook is fail-open
`latveria/bin/hook.py` intentionally allows on error, and Antigravity ignores
failing hooks. That is documented, but it means a broken hook gives no
protection and no warning.
**Recommendation:** keep as defense-in-depth; consider logging a warning to
stderr when the hook fails open.

#### AUD-008 · Low · Dashboard escaping needs proof
`latveria/dashboard.html` renders with `innerHTML` in several places and has
an `esc()` helper. The board/dashboard will eventually show board and
artifact text written by agents.
**Recommendation:** audit every interpolation, prefer `textContent` where
possible, and add a test with an entry containing `<img onerror=...>`.

---

### B. State machine and recovery

#### AUD-009 · Medium · The write-ahead log is written after side effects
`apply_transition` calls `advance()` (GitHub comments, labels, worktree,
merge), *then* appends the event, *then* saves `job.json`. A crash between a
side effect and the event append leaves no trace, so `job.py recover` cannot
detect or repair it. The WAL protects only the event→save window.
**Recommendation:** append an intent event before side effects, append the
outcome after, and make side effects idempotent/reconcilable.

#### AUD-010 · Medium · The gate has no timeout
`gate.py::run_checks` calls `subprocess.run` without a timeout. A hung check
blocks the job forever and holds the job lock.
**Recommendation:** configurable timeout, process-tree kill, and a clear
`GATE: FAIL (timed out)` artifact.

#### AUD-011 · Medium · The gate checks the dirty worktree before running checks
A check can modify the worktree; the evidence still claims "clean".
**Recommendation:** re-check after the run (or snapshot the tree hash
before/after and fail if it changed).

#### AUD-012 · Medium · A failed post-sync gate leaves the base merge in the worktree
`cmd_merge` merges `origin/<base>` into the job branch, then runs the merge gate.
On gate failure it escalates, but the merge commit (and base changes) remain
un-pushed in the worktree. On resume the branch no longer matches the remote.
**Recommendation:** decide explicitly — reset the merge on gate failure (and
keep the log), or push the synced branch and continue from there. Document it.

#### AUD-013 · Medium · Create and slot allocation are check-then-act
`cmd_create` computes `max(numbers)+1` and `require_slot` counts running jobs
with no global lock. Two concurrent orchestrators can collide on the same job
id or exceed `concurrency`.
**Recommendation:** a repo-level lock around create and slot assignment.

#### AUD-014 · Low · Editing an issue does not resume a needs-info job
`replied_since_question` only looks at new comments from the author/operator.
An author who edits the issue body instead of commenting waits forever.
**Recommendation:** also compare the issue body hash/updated timestamp.

#### AUD-015 · Low · Only trusted commenters' comments enter issue.md
Other users' comments are silently dropped. Usually right (untrusted), but it
can lose legitimate information.
**Recommendation:** document the policy; optionally quote untrusted comments
as clearly untrusted data.

#### AUD-016 · Low · The merge gate summary claims syncing unconditionally
`gate.py` appends "synced with the base before merging" whenever `--merge` is
used, even if the caller did not sync.
**Recommendation:** derive it from evidence (base SHA vs merge-base) or drop it.

#### AUD-017 · Low · Double sync/save after transitions
The `advance` dispatch runs `sync(apply_transition(sync(job), stage))` and then
`saves` again. Redundant, and the second sync can overwrite fields the
transition just set.
**Recommendation:** one sync before, one save inside `apply_transition`.

---

### C. Concurrency and the filesystem

#### AUD-018 · Medium · Windows byte-range locks fail after ~10 s instead of waiting
`job.py::load` and `_lib.JobLock` use `msvcrt.locking(LK_LOCK)`, which retries
for about 10 seconds and then raises. A long merge check holding a job lock
makes other commands fail with `OSError` rather than wait.
**Recommendation:** retry with `LK_NBLCK` + sleep, or a lock timeout with a
clear message.

#### AUD-019 · Medium · `all_jobs()` holds a lock per job for the process lifetime
`load()` keeps the file handle (and lock) in `_locks` until exit. `queue`,
`status` and `summary` lock every job; combined with AUD-018 this is a
timeout-based deadlock risk.
**Recommendation:** release locks after reading for read-only commands, or
use shared/read locks.

#### AUD-020 · Low · `state_root()` writes a probe on every import
Every engine command (and `hook.py` on every tool use) creates the directory
and writes/deletes `.write-probe`. It is a side effect on read-only commands
and repeated I/O on slow filesystems.
**Recommendation:** probe once per process, only when a write is intended, or
cache the result.

#### AUD-021 · Low · No backup, restore or retention for runtime state
Jobs, board and campaign data accumulate under `.latveria/` with no rotation,
archive or documented backup procedure.
**Recommendation:** documented backup/restore, plus retention (see AUD-051).

---

### D. Swarm features (S1–S5)

#### AUD-022 · High · `cost_usd` is never populated
`job["cost_usd"]` is initialized to `0.0` and only ever read. `retry`,
`cost_tracking` and `prices_usd_per_mtok` are unused. Consequences:
`job.py summary`, the dashboard and `metrics.py` always show `$0.00`; campaign
budgets (`swarm.campaign.budget_usd`, `variant_budget_usd`) can never be
exhausted from real spend, so a documented safety limit is inert.
**Recommendation:** capture usage from the surface (tokens per agent turn),
apply the price table, and update `cost_usd` through the engine; or remove the
budget features until it exists.

#### AUD-023 · Medium · `variants start` does not require a clean job worktree
Variants branch from the canonical `HEAD`; uncommitted canonical changes are
silently excluded from every variant.
**Recommendation:** refuse when `git status --porcelain` is non-empty.

#### AUD-024 · Medium · Variant evidence is bound to the current round only
`_variant_dir` uses `job["round"]`. If the round advances, the old
`checks.json` becomes unreachable and `variants promote` refuses; the variant
records stay in `job.json` forever.
**Recommendation:** store `round` in each variant, prune variants on
`next_round`, and let promotion read the recorded round.

#### AUD-025 · Medium · Variant workspace removal swallows failures
`_remove_variant_workspace` uses `check=False` for both worktree removal and
branch deletion. Orphans are only cleaned for terminal jobs.
**Recommendation:** verify removal, report failures, and add a
`variants clean` (or extend `cleanup` to any job with stale variants).

#### AUD-026 · Medium · The forge baseline cache key is too coarse
It is keyed on base SHA + checks argv. A dependency, interpreter or model
change can invalidate it inside the 3-hour freshness window.
**Recommendation:** include an environment fingerprint (Python version,
requirements/lock hash, model id) or shorten the window.

#### AUD-027 · Medium · The forge runs base first, then candidate
Sequential measurement lets server load drift bias the comparison — exactly
the failure the swarm documented. Geomeans help but do not remove the bias.
**Recommendation:** interleave runs (base, candidate, base, …) or randomize
order per run.

#### AUD-028 · Medium · The forge has no overall time budget
`runs × 2 sides × run_timeout_s` can be hours with defaults (3 × 2 × 1800 s).
**Recommendation:** a total deadline plus early stop, and record why it stopped.

#### AUD-029 · Medium · Sandbox defaults to root inside the container
`user` is `null` by default. Cap-drop and no network mitigate, but the plan
explicitly wanted non-root.
**Recommendation:** default to a numeric non-root user on POSIX
(`1000:1000`) and document the Windows volume caveat.

#### AUD-030 · Medium · Campaign spend is recomputed from existing jobs
`_sync_campaign` sums `job.cost_usd` over candidates. A deleted job lowers
`spent_usd`, so the budget can be exceeded; `add` also does not sync first, so
the check uses stale spend.
**Recommendation:** persist per-candidate cost on sync and sum records; sync
before the budget check in `add`.

#### AUD-031 · Medium · No shipped lane prompt text for variant builders
The builder doc explains variant mechanics, but the lane mandates
(`tools`, `context`, `prompt`, `failures`) exist only in `swarm-docs/04`.
The orchestrator improvises the lane prompt, so "different lanes" is not
guaranteed to mean "different ideas".
**Recommendation:** ship a lane reference (`skills/latveria/references/` or a
section in the builder agent doc) with one concrete mandate per lane.

#### AUD-032 · Medium · The OpenCode bridge does not expose the new engine commands
`.opencode/plugins/latveria/index.ts` allows only
`queue, create, start, advance, resume, merge, feedback, reject, sync, summary,
status, recover, cleanup`. `board`, `variants` and `swarm` are refused by the
tool (and `forge.py`/`sandbox.py` are not exposed at all). Antigravity agents
can still use the CLI through `run_command`, so the surfaces now diverge.
**Recommendation:** extend the allowlist and the tool description, or
document that swarm commands are CLI-only.

#### AUD-033 · Low · Campaign `base_sha` is recorded but never used
Either use it (label merges, compare main movement) or drop it.

#### AUD-034 · Low · `swarm status` shows unsaved derived state
It syncs in memory but does not persist. The display can disagree with
`campaign.json` until the next `sync`.
**Recommendation:** document it, or persist on status like `sync` does.

#### AUD-035 · Low · Candidate ids are positional
`cand-{len+1}` can collide if a candidate is ever removed by hand.
**Recommendation:** `max(existing numeric suffix) + 1`.

#### AUD-036 · Low · The board digest can crowd out human feedback in the prompt
`FileContextProvider` appends the digest before `feedback-*.md` and truncates
the whole string at `max_chars`; a long digest can cut the most urgent human
input.
**Recommendation:** order feedback before the digest, or give each section a
budget.

#### AUD-037 · Low · Board rate limiting is per caller-supplied author
The caller controls `--author`, so the limit is advisory. That is fine as an
anti-spam guard, but it is not a security control.

---

### E. Metrics and measurement

#### AUD-038 · Medium · "First-pass gate" is not necessarily round 1
`metrics.py` takes the first round directory that has a `checks.md`. If round
1 lacks one and round 2 has it, a round-2 verdict is reported as first-pass.
**Recommendation:** specifically read `round-1/checks.md`.

#### AUD-039 · Medium · Noise calibration by issue number cannot work in one state root
`job.py create` refuses a second job for the same issue, so `metrics.py
--noise` will never see repeated runs of one issue within a repo. S0's core
calibration workflow is therefore impractical as designed.
**Recommendation:** group by title or a `--group-by` key, or document that
noise runs need separate state roots / sandbox repos.

#### AUD-040 · Low · The metrics report is written non-atomically
`path.write_text` can leave a partial report on a crash.
**Recommendation:** use `_lib.atomic_write`.

#### AUD-041 · Low · Skipped jobs are not summarized
Unreadable `job.json` files are skipped with a stderr line but do not appear in
the summary. Add a skipped count.

---

### F. Cross-platform behavior

#### AUD-042 · Medium · Windows argument splitting keeps quotes
`checks_argv(config, posix=(os.name != "nt"))` uses `shlex.split(posix=False)`
on Windows, which preserves quotes inside arguments. A quoted checks command
can break.
**Recommendation:** recommend `checks_argv` on Windows, and add a test with a
quoted argument.

#### AUD-043 · Low · Path edge cases are untested
Spaces, long paths, non-ASCII, and drive-letter Docker mounts have no
coverage. The tests use short temp paths.

---

### G. Testing and QA

#### AUD-044 · High · No real GitHub integration tests
All engine tests run with `LATVERIA_DRY_RUN=1`. PR creation, label changes,
comments, `gh pr merge`, rate limits and auth failures are untested. This is
the largest functional risk for delivery.
**Recommendation:** add a `gh` fake (recorded argv/responses) for unit tests,
and an opt-in integration test against a throwaway repository.

#### AUD-045 · Medium · No concurrency tests
Nothing exercises two engine processes at once: locking, slot races, id races
(AUD-013, AUD-018, AUD-019).

#### AUD-046 · Medium · No adversarial or fuzz corpus for untrusted inputs
Parsers of `intake.md`, `checks.md`, review verdicts, board lines, campaign
JSON and issue text should be fuzzed with malformed and hostile input.

#### AUD-047 · Medium · CI lacks lint, type checking and coverage
`.github/workflows/ci.yml` runs checks on three OSes, the TS typecheck and a
dry-run smoke. There is no linter, type checker (mypy/pyright), coverage gate
or dependency audit.

#### AUD-048 · Medium · No crash-recovery matrix
There is one recovery test. Crash points (after side effect, before event,
after event, before save, mid-worktree) are not systematically tested.

#### AUD-049 · Low · The S5 container test is unverified here
It correctly skips without a Docker daemon, but that leaves the isolation
claims untested in this environment.

#### AUD-050 · Low · The suite is slow on Windows
~3 minutes at 106 tests, growing with each swarm feature. No `slow` markers.

---

### H. Operations and observability

#### AUD-051 · Medium · The board grows without bound and is O(n) per operation
Every post scans all entries (max id, rate limit); every digest scans all
entries. Long-lived repos will slow agent turns.
**Recommendation:** retention/archive, a counter file for ids, and an index
if it grows.

#### AUD-052 · Low · `doctor` does not check the new subsystems
It checks python, git, gh, config, state root and checks. Add data-root
writability, board readability, swarm config validity, and Docker when the
sandbox is enabled.

#### AUD-053 · Low · No schema versioning or migration
`job.json`, `campaign.json` and board entries have no `schema` field. Optional
fields keep accumulating (variants, winner).

#### AUD-054 · Low · No campaign/board visibility in the dashboard
The Command Board still reads jobs only.

---

### I. Distribution and documentation

#### AUD-055 · Medium · The cloned reference project sits inside the plugin root
`build-your-first-agent-swarm/` (with its own `.git`) and `swarm-docs/` live at
the distribution root. `NOTICE` says no third-party code is included; the
clone is third-party MIT code. Marketplace strict validation may also warn
about non-component directories.
**Recommendation:** exclude both from any package bundle (or move the clone
outside the plugin), keep the MIT attribution if any code is ever reused, and
run `agy plugin validate --strict` with them present.

#### AUD-056 · Low · `docs/REFERENCE.md` says `protected_jobs`
The config key is `protected_paths`.

#### AUD-057 · Low · README and vision do not mention the swarm track
The board, variants, forge, campaigns and sandbox are only described in
`swarm-docs/` and `docs/REFERENCE.md`.

#### AUD-058 · Low · `metrics/BASELINE.md` references ADR-0008, which does not exist
Either write ADR-0008 (shared data location) or reword the decision as
provisional.

---

## 4. Edge-case catalog

| # | Scenario | Expected | Current state |
| :--- | :--- | :--- | :--- |
| 1 | Empty state root | Clean "no jobs", exit 0 | Works (`metrics`, `status`); `state_root` creates the dir |
| 2 | Corrupt `job.json` | Clear refusal, no traceback | Works (`load` raises Refused; metrics skips) |
| 3 | Partial last line in `board.jsonl` | Ignored | Works (`_read_channel` skips bad lines) |
| 4 | Two `job.py create` at once | One job, one refusal | **Race** (AUD-013) |
| 5 | Long merge check + another command | Waits for the lock | **Windows fails after ~10 s** (AUD-018) |
| 6 | Crash after GitHub comment, before WAL | Recoverable | **Invisible to recovery** (AUD-009) |
| 7 | PR merged by hand while a job runs | Job becomes `merged` on next queue | Works (`cmd_queue`) |
| 8 | Issue edited instead of commented | Needs-info resumes | **Waits forever** (AUD-014) |
| 9 | Issue closed while a job runs | Job stops or escalates | Job keeps running; queue only marks it "skip" |
| 10 | Base branch force-pushed | Job re-syncs or escalates | Merge may fail → escalate; not tested |
| 11 | Checks hang | Timeout and FAIL | **Hangs forever** (AUD-010) |
| 12 | Checks modify the worktree | Evidence says dirty | **Not re-checked** (AUD-011) |
| 13 | Model/surface unavailable | Retry then escalate | No retry in `_lib.run`; `retry` config unused |
| 14 | Non-ASCII / spaces in paths | Works | Untested on Windows (AUD-043) |
| 15 | `LATVERIA_STATE_ROOT` read-only | Clear fallback/error | Falls back to `PLUGIN_DATA` or raises (documented) |
| 16 | Two repos with the same job id | Independent state | Works (per-repo state root) |
| 17 | Board entry with newlines / fake ids | One quoted line | Works (`one_line` + quoted digest) |
| 18 | Hostile board entry | Cannot change policy | Quoted; model-level risk remains (AUD-005) |
| 19 | Variant worktree left by a crash | Recreated or cleaned | Recreated by `-B`-style cleanup in `start`; orphans persist elsewhere (AUD-025) |
| 20 | Round advances with open variants | Pruned or still promotable | **Evidence lost** (AUD-024) |
| 21 | Cherry-pick conflict on promotion | Abort, branch unchanged | Works (`--abort` + refusal) |
| 22 | Forge baseline stale / env changed | Re-measure | Only SHA+argv checked (AUD-026) |
| 23 | All forge runs invalid | No false merge | Works (`RETRY`, not cached) |
| 24 | Docker missing / image missing | Clear message or skip | CLI dies clearly; the test skips |
| 25 | Campaign budget reached mid-round | No new candidates | Enforced on `add`, but from stale spend (AUD-030) |
| 26 | Candidate job deleted | Cost preserved | **Cost disappears** (AUD-030) |
| 27 | Disk full during atomic write | Old state intact | `atomic_write` writes tmp then replace; failure raises and leaves the tmp file |
| 28 | Agent killed mid-turn | Job resumes | `recover` handles stage/file cases; crash matrix missing (AUD-048) |

---

## 5. Missing capabilities for a reliable v1

**Correctness and safety**

- [ ] A global engine lock (create, slots, id allocation) (AUD-013).
- [ ] Timeouts and process-tree kills on every subprocess: gate, forge, sandbox (AUD-010, AUD-028).
- [ ] Intent → outcome WAL, plus a crash-recovery matrix (AUD-009, AUD-048).
- [ ] Cost/usage capture from the surface, or remove the budget features (AUD-022).
- [ ] Path-id validation in every CLI (AUD-004).
- [ ] Credential denylist in the sandbox (AUD-003).
- [ ] Non-root sandbox default (AUD-029).

**Trust and enforcement**

- [ ] A real scope boundary for agent credentials (AUD-001, AUD-002).
- [ ] Sandboxed gate for untrusted branches.
- [ ] A written threat model for agent prompt injection and secrets.

**Testing**

- [ ] A `gh` fake + an opt-in real-GitHub integration test (AUD-044).
- [ ] Concurrency tests (AUD-045).
- [ ] Fuzz/adversarial corpus for all parsers (AUD-046).
- [ ] Lint, typecheck and coverage in CI (AUD-047).
- [ ] Docker-executed S5 test on a machine with a daemon (AUD-049).

**Operations**

- [ ] Board/job retention and an id counter (AUD-051).
- [ ] `doctor` coverage of data root, board, swarm config, Docker.
- [ ] Schema versions and migrations (AUD-053).
- [ ] Backup/restore runbook.

**Product surface**

- [ ] OpenCode bridge updated for board/variants/swarm/forge/sandbox (AUD-032).
- [ ] Shipped lane prompts for variant builders (AUD-031).
- [ ] Board and campaign visibility in the dashboard.
- [ ] A mission-file template and a `/latveria swarm` conversation reference.

**Distribution**

- [ ] Exclude the cloned swarm repo and `swarm-docs/` from release bundles (AUD-055).
- [ ] Re-run the rebrand verification sweep (new docs use "swarm" terms, no prohibited legacy terms).

---

## 6. What is solid

Worth protecting during the fixes:

- **The single-writer invariant.** `job.py` is the only writer of `job.json`,
  with atomic replace and a validated state machine. The swarm features kept
  it (`campaign.json` and the board follow the same pattern).
- **Protected paths.** The gate refuses branches that weaken their own checks.
- **Quoting untrusted text.** Issue bodies and board entries are quoted as
  data, never pasted as instructions.
- **The write-ahead event log and recovery**, even with the ordering gap: the
  design is right.
- **Dry-run mode.** It makes the whole pipeline testable without GitHub.
- **Adapter contracts.** Core is environment-agnostic; surfaces are thin.
- **Cross-platform intent.** CI runs Ubuntu, macOS and Windows; the code uses
  `sys.executable`, list-form subprocesses and a cross-platform lock.
- **Test breadth.** 106 tests across engine, core, adapters, hooks, parity,
  metrics, board, forge, sandbox and versions.
- **The swarm features are disciplined.** Variants and campaigns never bypass
  the pipeline; the forge refuses protected-path candidates; campaigns end in
  the human-owned merge gate.

---

## 7. Prioritized remediation roadmap

### P0 — before the next real issue is processed

1. **AUD-001 / AUD-002 / AUD-005** — write the threat model; run the gate and
   untrusted agents with least privilege (sandbox or scoped credentials); fail
   fast on protected paths before executing checks.
2. **AUD-009 / AUD-048** — fix WAL ordering and add the crash matrix.
3. **AUD-010 / AUD-011 / AUD-028** — timeouts and re-checked evidence everywhere.
4. **AUD-013 / AUD-018 / AUD-019** — one global engine lock, Windows lock retry.
5. **AUD-022** — implement cost capture or remove the budget claims.
6. **AUD-044** — a `gh` fake and an integration harness.
7. **AUD-004** — job-id validation.

### P1 — before v1

8. **AUD-023–025** variant round binding, clean check, verified cleanup.
9. **AUD-026–027** forge fingerprint and interleaved runs.
10. **AUD-029 / AUD-003** sandbox user and credential denylist.
11. **AUD-030** campaign spend persistence.
12. **AUD-031 / AUD-032** lane prompts and OpenCode bridge parity.
13. **AUD-038 / AUD-039** metrics correctness and a usable noise workflow.
14. **AUD-042** Windows quoting.
15. **AUD-046 / AUD-045 / AUD-047** fuzz, concurrency and CI quality gates.
16. **AUD-051 / AUD-052 / AUD-053** retention, doctor, schema versions.

### P2 — polish

17. Dashboard escaping (AUD-008), distribution hygiene (AUD-055), docs
    (AUD-056–058), campaign/dashboard visibility, backup runbook.

---

## 8. Closing assessment

Latveria's architecture is the strong part: a small deterministic core with
explicit invariants, wrapped by agents instead of ruled by them. The swarm
track extends that discipline rather than breaking it.

The weak part is the gap between what the system *promises* and what it
*enforces*: credentials, retries, costs, timeouts and crash recovery are
documented more strongly than they are implemented. Closing that gap is
mostly ordinary engineering (locks, timeouts, validation, fakes, retention),
not redesign. Do the P0 list, then the pilot data can be trusted.

---

## 9. Remediation status

Implemented on 2026-12-11 in two batches: batch 1 = the P0 items, batch 2 =
the P1/P2 items. The full suite after batch 2: **136 tests, OK** (1 Docker
container test skipped because no daemon was available).

| Status | Findings |
| :--- | :--- |
| **Fixed** | AUD-003, 004, 009, 010, 011, 012 (documented), 013, 014, 016, 017, 018, 020, 023, 024, 025, 026, 027, 028, 029, 030, 031, 032, 033, 035, 036, 038, 039, 040, 041, 046, 051, 052, 055, 056, 057, 058 |
| **Verified, no code change** | AUD-008 (the dashboard escapes before formatting; no JS test harness exists to automate it) |
| **Partially addressed** | AUD-001 (protected-path fail-fast added; full isolation remains opt-in S5), AUD-002 (documented as policy, not enforced), AUD-005/006 (residual risk documented), AUD-019 (locks now wait properly; still held per process), AUD-021 (backup note only), AUD-022 (a `cost` command exists; nothing calls it automatically), AUD-042 (doctor warning; `shlex` behavior unchanged), AUD-043 (id validation and note; path edge cases still untested), AUD-044 (a fake `gh` now covers create/comment/label/queue; no real remote test), AUD-045 (create race and recovery covered; more combinations possible), AUD-047 (ruff in CI; no type checker or coverage gate), AUD-048 (intent/abort and corrupt-log cases covered; the full matrix is not), AUD-053 (schema fields added; no migration path) |
| **Environment-gated** | AUD-049 (the Docker container test skips without a daemon) |
| **Deferred** | AUD-050 (test-suite markers), AUD-054 (campaign view in the dashboard) |

Two mechanisms worth noting from the remediation:

- The WAL now records `transition_intent` before side effects and
  `transition`/`transition_aborted` after, and `recover` escalates a dangling
  intent instead of ignoring it.
- The new ruff step in CI immediately caught a Python 3.10 incompatibility
  (a multi-line f-string expression) that the local 3.14 interpreter accepted.
  That is exactly the class of bug the lint gate exists for.

