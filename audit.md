# Project Latveria — Full System Audit (v0.2.0)

**Date:** 2026-12-17
**Perspective:** AI engineer + QA engineer
**Scope:** the complete repository at `0.2.0` (144 tracked files): the engine
(`latveria/bin/`, `latveria/core/`), adapters, tests, OpenCode TypeScript
plugin, dashboard, agent/skill prompts, config, manifests, CI and the
documentation set (delivery plan, swarm track, pilot metrics, decisions).
**Method:** every shipped Python module, every test module, the TypeScript
plugin, the dashboard, the prompts and the current-state docs were read line
by line; the historical phase docs and decisions were read or sampled for
status claims. Then the suite was run, lint was run, and three suspected
defects were reproduced by hand (below). Findings are grounded in the code and
in those runs, not in the docs' claims.

> This document supersedes the 2026-12-11 audit. The earlier text is preserved
> in git history; its remediation claims are reconciled in §11.
>
> The `open-code-review-delegate` workflow reviews a diff range. This request
> is a whole-tree audit with no PR range, so the repository itself was
> reviewed in the same delegation style and the findings are formatted for a
> human reader instead of posted as PR comments.

---

## 1. Executive summary

The core of Latveria is in good shape. One deterministic state machine owns
job state, the gate is a real judge with a timeout and process-tree kill,
protected paths fail before branch code runs, evidence is written as files,
and the suite has grown to **140 tests** covering engine, core, adapters,
hooks, forge, sandbox, metrics, bench, prompt parity and versions. Lint is
clean under the configured policy.

The gaps are in the perimeter and in the honesty of the measurement:

1. **Recovery has a confirmed stuck-state path.** `recover --apply` cannot
   escalate a dangling transition intent from `build`, `gate` or `review`
   when the normal transition preconditions are unmet, and in the
   missing-worktree case the refusal is not even caught (reproduced: the
   command exits 1).
2. **Several swarm safety limits are inert.** `cost_usd` is only filled by a
   manual command that is off by default, so variant and campaign budgets can
   never bind; `variant_budget_usd` is never read; the documented open-PR and
   wall-clock campaign limits do not exist; `max_variants` defaults to 1
   while `variants start` requires at least 2.
3. **The measurement loop is not yet calibrated.** The noise number is still
   unmeasured, the forge margin therefore sits at the 6% default, the forge
   baseline fingerprint ignores the dependency environment, and the pilot's
   human metrics come from a second collector that crashes on corrupt state
   and counts a resumed job as escalated forever.
4. **Distribution has holes.** The published OpenCode package contains no
   Python engine and no `references/` files, so a fresh target repo cannot run
   what the package registers; a workspace `agents/` folder without Latveria
   files silently disables the bundled Doombots.
5. **The judge is still the branch's code.** The gate executes the branch's
   checks as the user, and agent credential scope remains instruction-only.
   Both are documented; neither is enforced.
6. **Antigravity remains unvalidated in this environment** (`agy` is absent),
   and the real GitHub paths (`pr merge`, `pr ready`, auth and rate-limit
   failures) still have no integration test.

**Verdict:** suitable for continued development and human-supervised delivery
on one repository. Not yet suitable for unattended delivery or open-ended
swarm campaigns until the High items in §9 are closed.

---

## 2. Coverage

| Area | Files | Reviewed |
| :--- | :--- | :--- |
| Engine CLI (`latveria/bin/`) | 9 modules: `job`, `gate`, `route`, `hook`, `_lib`, `metrics`, `forge`, `bench`, `sandbox` | all, line by line |
| Core (`latveria/core/`) | 12 modules: `state`, `policy`, `artifacts`, `context`, `engine`, `recovery`, `board`, `campaign`, `sandbox`, `contracts`, `errors`, `__init__` | all, line by line |
| Adapters | 5 modules + package registry | all |
| Tests | 12 modules, 140 tests | all |
| OpenCode surface | `index.ts`, `agents.ts`, `bridge.ts`, `tsconfig.json`, `package.json` | all |
| Dashboard | `latveria/dashboard.html` (721 lines) | all |
| Prompts | 8 agent prompts, `SKILL.md`, 2 skill references, 8 bundled copies | all |
| Config & manifests | `config.json`, `plugin.json`, `hooks.json`, `pyproject.toml`, CI workflow, `.gitignore`, `.gitattributes` | all |
| Current docs | README, DESIGN, REFERENCE, VISION, TRANSFORMATION_PLAN, CHANGELOG, plan README/roadmap, ADR-0001..0008, pilot protocol/log, metrics docs, bench README, swarm-docs 01–07 | all |
| Historical docs | `plan/phase-*.md`, rebrand map, cleanroom notes, marketplace submission | sampled for status claims |
| Bench corpus | 3 tasks (task, seed, visible and hidden tests, meta) | all |

Approximate size of the first-party code: ~4,000 lines of shipped Python,
~2,100 lines of Python tests, 401 lines of TypeScript, 721 lines of dashboard.

---

## 3. Verified baseline

| Check | Command | Result |
| :--- | :--- | :--- |
| Test suite | `python -m unittest discover -s latveria/tests -p "test_*.py"` | **140 tests, OK, 1 skipped** (Docker-gated), 210.4 s on Windows |
| Lint | `python -m ruff check latveria` | **All checks passed** (selection is deliberately narrow: `E9,F63,F7,F82`) |
| Recovery experiment | job in `build`, `build.md: STATUS: READY`, dangling `transition_intent` | `job: build.md starts with 'STATUS: READY', not STATUS: BLOCKED` — recover could not escalate, then exited 1 on the uncaught second attempt |
| Timestamp experiment | `job.py summary` with `started: "yesterday"` | `ValueError: Invalid isoformat string: 'yesterday'` traceback at `job.py:873` |
| State-root probe | `LATVERIA_STATE_ROOT=<temp> job.py --help` | the temp state root **is created** before argument parsing |

The two experiments and the probe are the evidence for LAT-001, LAT-002 and
LAT-058.

---

## 4. Severity legend

| Severity | Meaning |
| :--- | :--- |
| **High** | Can lose state, leave recovery unable to do its job, bypass a documented safety property, or make a safety control silently ineffective. Fix before real use. |
| **Medium** | Produces wrong evidence or behavior in realistic conditions; degrades reliability, trust or measurement. Fix before v1. |
| **Low** | Edge case, polish, documentation or maintainability. |
| **Info** | Observation or deliberate trade-off worth recording. |

---

## 5. Findings

### A. Correctness and recovery

#### LAT-001 · High · Recovery cannot escalate some dangling intents, and can crash
`cmd_recover` plans an escalation for a dangling `transition_intent`, then
performs it through `apply_transition`, which runs the normal `advance`
preconditions. For a job in `build` whose `build.md` says `STATUS: READY`,
`advance` refuses (`needs-human` from `build` requires `STATUS: BLOCKED`);
from `gate` it additionally requires a FAIL verdict in the last round; from
`review` it requires finished reviews, a CHANGES verdict and the last round.
The worktree-missing escalation is also outside the `try/except Refused`
block, so its refusal reaches `main` and exits 1 with no recovery notes
(reproduced). The intent stays dangling and every later `recover` repeats the
same failure.
**Recommendation:** give recovery a dedicated forced-escalation path that
writes `decision.md`, the state change and the event without re-running the
normal transition's evidence checks (or make `advance(..., "needs-human")`
unconditional from running stages). Wrap both escalation paths in the same
error handling. Add tests for build, gate and review intents, existing and
missing worktrees.

#### LAT-002 · Medium · Malformed optional fields crash read-only commands
`validate_job` checks only eight required fields and their broad types.
`started` only has to be a string, so `elapsed()` raises `ValueError` on a
bad timestamp (reproduced); a non-numeric `cost_usd` crashes the `:.2f`
format; `agents` without `reviewers` crashes `sync` at the review stage;
`ended`/`pr` types are unchecked. A hand-edited or truncated `job.json` is
exactly the situation recovery exists for.
**Recommendation:** validate optional fields when present (ISO timestamp,
number, `None|int`, `agents` shape), and make `elapsed`/`summary` degrade to
`-` like `metrics.py::_ts` does.

#### LAT-003 · Medium · CLI edges only catch `Refused`, so other errors traceback
`job.py main` catches `Refused` only. Missing `gh` (`FileNotFoundError`),
invalid JSON from `gh`, and corrupt `job.json` in `gate.py`, `route.py`,
`forge.py` or `sandbox.py` (they `json.loads` without validation) all print a
Python traceback. `metrics.py` is the counter-example: it skips unreadable
jobs cleanly.
**Recommendation:** validate on load in every CLI (reuse `state.validate_job`)
and catch `(Refused, OSError, ValueError)` at the entry point with a one-line
message. `doctor` already reports a missing `gh`; the commands should too.

#### LAT-004 · Low · A merge can leave the job in `merging`
After `gh pr merge`, `cmd_merge` immediately requires `pr_state == "MERGED"`.
GitHub can be briefly eventual, so the transition is refused and the job stays
in `merging` with an aborted intent until `queue`/`recover` observes the merged
PR. Recoverable, but confusing in the moment.
**Recommendation:** poll the PR state for a short bounded period, or treat a
successful `gh pr merge` as sufficient evidence for the transition and
reconcile later.

#### LAT-005 · Low · Retry policy only covers JSON parsing
`retry` is applied in `gh_json` around `json.loads`, not around the `gh`/`git`
process itself, so a transient network failure or rate limit is not retried.
**Recommendation:** wrap the command execution (and keep the parse retry).

#### LAT-006 · Low · Post-sync gate failure leaves the base merge in the worktree
When the merge gate fails after `git merge origin/<base>`, the message says the
merge is in the worktree and not pushed, but nothing reconciles it: on resume
the branch no longer matches the remote. Documented, not repaired.
**Recommendation:** decide explicitly: reset the merge (keep the log) or push
the synced branch and continue. Record the choice in the job folder.

### B. Concurrency and state integrity

#### LAT-007 · Medium · The concurrency limit is bypassed by feedback and recovery
`require_slot` runs on create and on `needs-info → intake`, but
`needs-human → build` (via `job.py feedback`) never checks it, and `recover
--apply` can advance jobs into running stages without it. `create` is now
locked, but the slot check in `advance`/`recover` is still check-then-act.
**Recommendation:** enforce slots inside the same global lock for every
transition into a running stage (create, feedback, needs-info resume,
recover).

#### LAT-008 · Medium · Shipped `max_variants: 1` makes `variants start` impossible
`variants start` requires at least two lanes *and* at most
`swarm.max_variants`; the shipped config sets `max_variants: 1`, so with the
defaults the command can never succeed even after enabling swarm. The plan
claims `max_variants: 1` behaves exactly like today (parity), but there is no
parity test and the behavior is a refusal.
**Recommendation:** default `max_variants` to 2–3 when swarm is enabled, or
treat 1 as "variant mode off" with a clear message; add the parity test the
plan promises.

#### LAT-009 · Low · Variants survive a round advance
`next_round` clears the gate and reviews but keeps `variants` and
`variant_winner`. Variant evidence is now read from the recorded round
(fixed), but `variants start` refuses while old variants exist, so after a
round advance a job cannot start new variants until `variants clean`.
**Recommendation:** prune settled variants on `next_round` (or let `start`
ignore variants from earlier rounds).

#### LAT-010 · Low · `variants start` has no rollback
Worktrees and branches are created in a loop and `job.json` is saved after
the loop. A failure on the k-th lane leaves the earlier worktrees/branches
untracked and unreachable through the job record.
**Recommendation:** save after each variant, or clean up on failure.

#### LAT-011 · Low · Forge scratch worktrees leak on crash
`_forge-wt-<tag>-<uuid>` lives under the state root and is removed in
`finally`; a hard crash leaves it behind, and `job.py cleanup` only prunes git
metadata, not these directories.
**Recommendation:** have cleanup remove `_forge-wt-*` directories.

#### LAT-012 · Low · Campaign id allocation is check-then-act
`_next_campaign_id` scans the swarm directory and `swarm start` writes without
a lock, unlike `job.py create`. Two concurrent starts can pick the same id.
**Recommendation:** reuse the create-lock pattern.

#### LAT-013 · Low · Gate/forge artifacts are written without the job lock
Two concurrent gate runs (or a gate and a forge) on one job can interleave
`checks.md`/`checks.json`/`checks.log` (last writer wins; evidence may not
match its log). The job lock protects `job.json` only.
**Recommendation:** take the job lock for artifact writes, or write a single
atomic evidence file.

#### LAT-014 · Low · Lock handling still has sharp edges
`_locks` keeps every job lock open for the process lifetime, so read-only
commands (`queue`, `status`, `summary`) can make another process wait up to
`LATVERIA_LOCK_TIMEOUT` (300 s). A failed `JobLock.__enter__` leaks the open
handle. Lock ordering between `create` (holds the create lock, then locks all
jobs in order) and a command that already holds one job lock and then calls
`all_jobs()` can deadlock until the timeout.
**Recommendation:** release read locks after reading, close on acquisition
failure, and take the create lock *after* per-job locks or not at all.

### C. Security and trust boundaries

#### LAT-015 · High · The gate executes branch code with host privileges
`gate.py` runs the configured checks with `cwd=<job worktree>`. Protected-path
changes are now refused *before* the checks run, which closes the most direct
bypass, but any other branch code the checks import or execute still runs as
the user with the user's environment and network. A prompt-injected branch can
read credentials during its own gate run.
**Recommendation:** run the gate for untrusted branches inside the S5
sandbox, or with a scrubbed environment and no credentials. Document the
residual exposure until then. (Documented in `DESIGN.md` §7; still unenforced.)

#### LAT-016 · High · Agent push/`gh` scope is instruction-only
"Push only your branch", "never merge", "never mark ready" are prompt rules.
A builder with `run_command` inherits the user's git/gh credentials and can do
all three. OpenCode permission rules and the Antigravity hook reduce the
editable surface but do not scope credentials.
**Recommendation:** per-worktree credentials or a credential broker, or run
agents with no credentials in the sandbox. Until then, `DESIGN.md` §7 is
right to call it policy, not a boundary. (Documented; still unenforced.)

#### LAT-017 · Medium · `protected_paths` has gaps, and the hook disagrees with the gate
The gate protects `latveria/checks.sh`, `latveria/config.json` and
`latveria/bin/*.py`. It does **not** protect `latveria/checks.ps1` (a real
checks entry point for Windows), `latveria/core/*` (the state machine, policy,
board), `latveria/adapters/*`, `bench/tasks/*` (hidden tests) or
`hooks.json`. The Antigravity hook, by contrast, guards `core/`, `adapters/`,
`bin/`, `checks.sh` and `checks.ps1`. Two components disagree about what is
judge-critical.
**Recommendation:** extend `protected_paths` to every judge and evaluator
(the checks, config, core, adapters, hooks, benchmark tasks, forge thresholds)
or derive the hook and the gate from one list.

#### LAT-018 · Medium · Hidden benchmark tests are readable by agents in the main repo
`bench/tasks/*/hidden/test_hidden.py` is tracked in the same repository the
agents run in. `bench.py prepare` does not copy it into the sandbox, which is
good, but a self-improvement campaign on Latveria itself has read access to
the exam it is measured against. `swarm-docs/07` says benchmark tasks are
protected paths and never visible to agents; neither holds.
**Recommendation:** move hidden tests outside the agent-readable tree (or into
a protected, sandbox-only location), and make the gate scan for task names as
the swarm did.

#### LAT-019 · Medium · Dashboard DOM XSS through the `jobs` query parameter
`JOBS` is taken from `location.search` and interpolated unescaped into
`status.innerHTML` every poll (`dashboard.html:470`), so
`dashboard.html?jobs=<img src=x onerror=...>/` executes script in the
dashboard origin. Separately, `job.stage` is interpolated into a class
attribute and `job.pr`/`job.issue` into link text without escaping
(`card()`/`link()`), trusting `job.json` fields that `validate_job` does not
fully constrain.
**Recommendation:** escape `JOBS`, `job.stage`, `job.pr` and every other
non-computed field; prefer `textContent` for the status line; add a fixture
with hostile field values. (Static analysis; no browser harness exists.)

#### LAT-020 · Medium · Prompt injection is contained, not eliminated
Issue text, board entries, logs and mission files are quoted as data, and the
engine is authoritative, but the consumer is a language model with shell
access on some agents. A hostile entry can still persuade a builder.
**Recommendation:** keep the engine authoritative, keep credentials out of
agent environments, and grow the adversarial corpus (currently one fixed-seed
smoke test). (Documented.)

#### LAT-021 · Medium · OpenCode permission rules are narrower than the invariant
The `/latveria` command sets deny rules for the state root and engine files.
Two gaps are visible in the code: (a) the data root (board, `campaign.json`)
is not denied, so agents can edit shared memory and campaign state directly;
(b) `stateRoot()` ignores `config.json` `state_root` and the `PLUGIN_DATA`
fallback, so the deny can point at the wrong directory. Whether the session
permissions propagate to subagent sessions is not verifiable from this repo;
if they do not, the Doombots are not covered.
**Recommendation:** resolve the state root exactly as `_lib.py` does
(shared helper), deny the data root too, and verify permission inheritance for
subagents on a live OpenCode.

#### LAT-022 · Low · Hook path resolution has gaps
`hook.py` uses `state_root(create=False)`, which never probes, so it cannot
see the `PLUGIN_DATA` fallback the engine may actually use; path comparison is
string equality (case-sensitive on Windows); `~` is not expanded. A write to
the real state directory could pass the guard.
**Recommendation:** share one resolution function that mirrors the engine,
normalize case on Windows, expand `~`.

#### LAT-023 · Low · The hook only guards edit/write tools
`hooks.json` matches `edit_file|write_file`. Shell tools bypass it. This is
documented defense-in-depth, with the engine as the real authority.
**Recommendation:** keep as is; add PostToolUse detection or engine-side
re-validation if the threat model changes.

#### LAT-024 · Low · Board scrubbing is best-effort
`scrub` redacts known credential-shaped token formats and values of
credential-named environment variables. Secrets pasted from files, configs or
unusual formats survive.
**Recommendation:** keep documenting that the board is not a secret store;
add a periodic scan of board files.

#### LAT-025 · Low · Sandbox execution has no timeout and allows open network
`docker run` has no timeout, so a hung container blocks the caller.
`--network bridge` is a supported flag that gives the container full egress,
beyond the "network egress denied except the model endpoint" goal.
**Recommendation:** add a timeout and process-tree kill; if network is needed,
prefer an allowlisted proxy over plain bridge.

#### LAT-026 · Low · Benchmark scoring executes candidate code on the host
`bench.py score` copies the candidate into a temp dir and runs the hidden tests there, importing the candidate's modules as the user. That is inherent to scoring code, but there is no sandbox option and hidden tests can import anything the candidate shipped.
**Recommendation:** offer `--sandbox` using `sandbox.py`, and keep hidden tests out of the candidate copy (already true).

#### LAT-027 · Low · Benchmark HTML report does not escape every field
`_html` escapes task/label/failure but interpolates `tests`, `seconds` and cost from the results JSONL directly. A tampered results file can inject markup.
**Recommendation:** escape or numeric-cast every field.

### D. Measurement and metrics

#### LAT-028 · Medium · The noise number is still unmeasured
`metrics/BASELINE.md` says the repeat-run calibration is awaiting data even
though the pilot is marked complete. The forge therefore uses the 6% default
margin (`forge.noise_pass_rate: null`), which the swarm's own experience says
can be both too small and too large. This is the single biggest scientific gap:
every "variant/forge is better" claim rests on it.
**Recommendation:** run one representative issue at least three times (separate state roots or `--group-by title`), record the gate-rate and cost spread, and set `noise_pass_rate` from it.

#### LAT-029 · Medium · Cost capture is manual and off by default
`cost_usd` is only updated by `job.py cost`, which requires
`cost_tracking: true` and a price table; both are off/empty in the shipped
config, and nothing calls it from a surface. Consequences: `summary`, the
dashboard, `metrics.py` and campaign spend all read `$0.00`; campaign and
variant budgets cannot bind. `variant_budget_usd` is never read at all.
**Recommendation:** capture usage from the surface automatically (the event
log already has a `usage` event shape), or remove the budget features until it exists.

#### LAT-030 · Medium · Forge baseline fingerprint is shallow
The cache key is base SHA + `{python version, platform, checks argv}`. A
dependency, lockfile, model or environment change inside the 3-hour freshness
window reuses a stale baseline, which can flip a verdict.
**Recommendation:** add a repository environment fingerprint (requirements/lock hash, model id, relevant env vars) or shorten the window.

#### LAT-031 · Medium · Forge timeout does not kill the process tree
`_run_checks` uses `subprocess.run(timeout=...)`, which kills only the direct
child. Grandchildren that inherit the pipes can keep `communicate` waiting
after the timeout, so a hung check can hang the forge despite the timeout.
`gate.py` already solves this with a process group and a tree kill.
**Recommendation:** reuse the gate's implementation.

#### LAT-032 · Medium · `plan/pilot/collect.py` has several correctness bugs
- `load_jobs` does an unguarded `json.loads`: one corrupt `job.json` crashes the whole collector (unlike `metrics.py`).
- `escalated` is `decision.md` first line `ESCALATE`, and `decision.md` is never removed after feedback: a job that escalated and later merged still counts as escalated forever.
- Round directories are sorted lexicographically, so `round-10` precedes `round-2`; the "first" gate is wrong past nine rounds.
- It ignores `LATVERIA_STATE_ROOT`/config (defaults to `<repo>/.latveria/jobs`).
- Titles are unescaped in the Markdown table.
**Recommendation:** reuse `metrics.py`'s tolerant readers, derive escalation from transition events, sort rounds numerically, and resolve the state root through `_lib`.

#### LAT-033 · Low · `metrics.py` has small evidence gaps
`tokens` reads a job field nothing writes (always `None`). The escalation
fallback (`1` when stage is `needs-human`) only applies when the event log is
empty; with any events but no escalation transition the count is `0`.
`mean_rounds` includes never-started jobs (`round: 0`).
**Recommendation:** drop `tokens` or write it, count the current stage when it
is `needs-human`, and compute mean rounds over started jobs.

#### LAT-034 · Low · Two overlapping metric collectors
`latveria/bin/metrics.py` (machine metrics) and `plan/pilot/collect.py`
(human log) overlap, and `metrics/BASELINE.md` attributes the pilot report to
`metrics.py` although `metrics/REPORT.md` is `collect.py`'s output and
`metrics.py` never reads the human log.
**Recommendation:** one collector with an optional human-log input, or clearly separate "engine metrics" and "pilot metrics" in the docs.

#### LAT-035 · Low · The forge doesn't implement several documented guards
`swarm-docs/07` promises a cap on discarded runs (e.g., >25% invalid ⇒ broken),
overload detection, and refusal of identical resubmissions. The forge counts
invalid runs but applies no cap beyond the half-requested retry, has no
overload rule, and no identical-tree refusal.
**Recommendation:** implement the cap and the refused-tree record, or mark the doc as future work.

#### LAT-036 · Low · Benchmark result records lose information
When discovery errors instead of running tests, `tests` is recorded as `0`
and `failure` as `None`. There is no model field (only a free-form label), and
`--cost` accepts `NaN`/negative values, which produce invalid JSON and `$nan`.
**Recommendation:** record the exit/output classification, add a model field,
validate cost.

### E. Packaging and platform

#### LAT-037 · Medium · The OpenCode package cannot run standalone
`package.json` `files` ships `index.ts`, `agents.ts`, `bridge.ts` and
`prompts`. It ships no Python engine, and `prompts/` has no `references/`
directory although `SKILL.md` tells the orchestrator to load
`references/pipeline.md` and `references/conversation.md` on demand.
`bridge.ts` defaults to `<workspace>/latveria/bin`, which a fresh target repo
does not have. The package registers tools that cannot execute and a procedure
whose references are missing.
**Recommendation:** bundle the engine (or declare it as a required workspace dependency and document the copy step), and add the references to `prompts/`.

#### LAT-038 · Medium · A workspace `agents/` folder can shadow the bundled Doombots
`loadAgents` picks the first candidate directory that exists. A target repo
with its own `agents/` folder (no `latveria-*.md` files) gets zero Doombots
even though the package bundles all eight.
**Recommendation:** pick the first directory that actually contains
`latveria-*.md`, or merge workspace and bundled sets.

#### LAT-039 · Medium · OpenCode state-root resolution diverges from the engine
`stateRoot()` in `index.ts` only honors `LATVERIA_STATE_ROOT`, not
`config.json` `state_root` or the `PLUGIN_DATA` fallback. The permission deny
list can therefore protect a directory the engine does not use.
**Recommendation:** resolve through a shared helper (or pass the engine's answer in from a `job.py` call).

#### LAT-040 · Medium · Floating `@opencode/plugin: latest`
`package.json` depends on `latest`; `package-lock.json` pins CI, but a fresh
`npm install` or a publish resolves whatever is current. ADR-0006 says the
version is "pinned by the lockfile and checked in CI" - only half true, and a
plugin API drift would appear only at install time.
**Recommendation:** pin a version range in `package.json`.

#### LAT-041 · Low · Python 3.10 is claimed but only 3.12 is tested
README says Python 3.10+, ruff targets 3.10, CI runs 3.12 only. Runtime
differences (stdlib APIs, f-string parsing, `datetime` behavior) would not be
caught.
**Recommendation:** add a 3.10 leg to the matrix or raise the minimum.

#### LAT-042 · Low · Antigravity validation is a no-op in CI
The `antigravity-validate` job only runs `agy plugin validate` when `agy`
exists; on ubuntu-latest it never does. No `agy` is available in this audit
environment either, so the Antigravity surface is unvalidated right now.
**Recommendation:** run validation on a runner or machine with the CLI, or
publish the validation evidence with each release.

#### LAT-043 · Low · The OpenCode entrypoint is never loaded in CI
The module-load smoke imports `agents.ts` only. `index.ts` (the actual plugin
entrypoint) is typechecked but never evaluated, so a top-level import error
would pass CI.
**Recommendation:** load `index.ts` in the smoke (with a stub context if needed).

#### LAT-044 · Low · Manifest fields beyond the documented Antigravity set
`plugin.json` includes `keywords` and `license`. The project's own transformation plan lists the supported top-level fields and warns that others are dropped. Strict validation could not be re-run here.
**Recommendation:** re-run `agy plugin validate --strict` at 0.2.0 and drop anything it warns about.

### F. Documentation drift and unimplemented promises

#### LAT-045 · Medium · The swarm docs promise controls that do not exist
`swarm-docs/04` and `06` promise: variant spend cap ($5) enforced by the
engine and cost tracking, open-PR cap per agent, 8-hour campaign wall clock,
identical-resubmission refusal, a cap on discarded runs, benchmark tasks and
board code under protected paths, and "append + fsync" for the board. In the
code: `variant_budget_usd` is never read, no PR or wall-clock limits exist,
no refused-tree record exists, the run cap is absent, protected paths omit
`bench/tasks` and `latveria/core/board.py`, and the board does not fsync.
A reader of the docs would overestimate the system's guarantees.
**Recommendation:** implement or explicitly mark each as future work; add a
"shipped vs planned" status block to `swarm-docs/README.md`.

#### LAT-046 · Low · Engine README and DESIGN file trees are stale
`latveria/README.md` still shows only `job.py`, `gate.py`, `route.py` and one
test file; `DESIGN.md` §3–§4 likewise lists a subset (no `metrics.py`,
`forge.py`, `bench.py`, `sandbox.py`, `board.py`, `campaign.py`, `sandbox.py`,
`cost`, `board`, `variants`, `swarm` commands).
**Recommendation:** regenerate the trees from `git ls-files`.

#### LAT-047 · Low · Plan status documents are stale
`plan/README.md` still says the working directory is "not yet a git repo" and
that release is at v0.1.1; `plan/release/marketplace-submission.md` is written
for 0.1.0; `plan/pilot/PROTOCOL.md` says the pilot has not run while
`metrics/BASELINE.md` says it is complete.
**Recommendation:** update the status lines (or date-stamp them as historical).

#### LAT-048 · Low · Swarm docs status lines are stale
`swarm-docs/README.md` says "planning only"; `03-integration-plan.md` says the
board evidence and benchmark comparison are "pending the pilot" after 0.2.0
shipped them. The S2 parity claim (`max_variants: 1` behaves like today) is
not true (LAT-008).
**Recommendation:** refresh the status blocks at each release.

#### LAT-049 · Low · Reference documentation omits shipped commands
`docs/REFERENCE.md` misses `job.py cost`, `board compact`, `variants clean`,
`sandbox.py --allow-secret`, and `job.py start/agents/context` details are
partial. `latveria/README.md` misses even more.
**Recommendation:** generate the command list from `job.py --help`.

#### LAT-050 · Low · The swarm design's ADRs were never written
`swarm-docs/03` §13 asks for ADR-0009 (variant naming/promotion), ADR-0010
(comparative rule), ADR-0011 (benchmark corpus), ADR-0012 (campaign state)
and ADR-0013 (sandbox profile). Only ADR-0008 exists. `swarm-docs/05`'s
vocabulary extension was never recorded in `plan/rebrand-map.md` either.
**Recommendation:** write the missing ADRs (they are the decision record for shipped behavior) or explicitly cancel them.

### G. Testing and QA

#### LAT-051 · Medium · The real GitHub paths still have no integration test
The fake `gh` covers issue view, user, comment and label edits. PR creation,
`pr ready`, `gh pr merge`, branch deletion, auth failures and rate limits are
untested; every engine test is dry-run for those paths.
**Recommendation:** extend the fake to record and assert the PR lifecycle
argv, and add an opt-in integration test against a throwaway repository.

#### LAT-052 · Medium · Concurrency and crash coverage is thin
Only two concurrent creates are tested. There is one recovery test per intent
case (approve, aborted), and LAT-001 shows the build/gate/review cases are
broken. Slot races, concurrent advance/merge, and crash points (after side
effect, before event, after event, before save) are untested.
**Recommendation:** add a crash-point matrix and at least one multi-process test per mutating command.

#### LAT-053 · Low · No type checker or coverage gate; lint is narrow
CI runs ruff with `E9,F63,F7,F82` only (unused imports, undefined attrs in
`if TYPE_CHECKING`, etc. pass). No mypy/pyright, no coverage threshold, no
dependency audit.
**Recommendation:** widen ruff rule families one at a time (as the config
comment says), add a coverage gate on `latveria/core` and `latveria/bin`.

#### LAT-054 · Low · No dashboard or TypeScript behavior tests
The dashboard has no JS test harness (LAT-019 would have been caught by one),
and the OpenCode plugin has typecheck only.
**Recommendation:** add a small DOM test for the dashboard renderer and unit tests for `agents.ts`/`bridge.ts` helpers.

#### LAT-055 · Low · The suite is slow on Windows
140 tests took 210 s; each engine test builds a git repo and many spawn
processes. No `slow` markers.
**Recommendation:** mark the integration tests and allow a fast subset.

#### LAT-056 · Low · The Docker sandbox test is skipped here
`test_sandbox.py` correctly skips without a daemon, but the container isolation claims remain unexecuted in this environment.
**Recommendation:** run it on a machine with Docker and record the evidence.

#### LAT-057 · Info · The "fuzz" is a fixed-seed smoke test
`test_robustness.py` feeds random garbage to the board readers and validators. It does not cover every parser (intake headers, checks headers, review verdicts, campaign JSON, issue text, gate JSON) and is not a corpus.
**Recommendation:** grow it into a corpus of malformed and hostile fixtures per parser.

### H. Operations and maintainability

#### LAT-058 · Low · `state_root()` still probes on every import
Every `job.py`, `gate.py`, `route.py` and `sandbox.py` invocation creates the state directory and writes/deletes `.write-probe` before parsing arguments
(reproduced with `--help`). Read-only commands (`metrics`, `hook`) are the exception. This contradicts the 2026-12-11 audit's claim that it was fixed.
**Recommendation:** probe once per process only when a write is intended, or cache the resolved root.

#### LAT-059 · Low · Schema fields are written but never checked
`job.json` and `campaign.json` now carry `schema: 1`, but nothing validates
it and there is no migration path when fields change.
**Recommendation:** validate `schema` on load and document a migration policy.

#### LAT-060 · Low · No retention or backup automation
Jobs, board archives and campaigns accumulate under `.latveria/` forever. The
README says to back it up; there is no script, rotation or restore procedure.
**Recommendation:** add a backup/restore runbook and retention for terminal jobs.

#### LAT-061 · Low · `doctor` doesn't check everything it could
It checks python, git, gh presence, config, state/data/board writability,
swarm config, Docker (when enabled) and the checks command. Missing: `gh auth
status`, campaign data readability, dashboard reachability, and the
`checks.ps1` path on Windows.
**Recommendation:** add those checks.

#### LAT-062 · Low · The dashboard shows jobs only
There is no campaign or board view, which the swarm plan wanted "later".
**Recommendation:** schedule it or drop the promise.

#### LAT-063 · Info · Observability is files-only
`events.jsonl`, round artifacts and the board are the entire record. There is
no structured log aggregation or telemetry, which is appropriate for a local
plugin but limits post-mortems.

---

## 6. Missing factors

Capabilities that do not exist at all (as opposed to being buggy):

- A real GitHub staging/integration loop (PR create/ready/merge, labels, auth,
  rate limits).
- A measured noise number for gate pass rate and cost.
- Automatic token/cost capture from either surface; variant and campaign
  budgets that can actually bind.
- Scoped credentials or a credential broker for agents.
- The sandbox on the delivery path (the gate still runs branch code on the
  host).
- Benchmark integration into campaigns: hidden exam wired to the forge, a
  practice/hidden split with a versioned hash, and task-name scanning.
- A variant-vs-single-builder benchmark comparison (S2 acceptance criterion
  #4) and a merged campaign improvement (S4 #1).
- A `steward` agent (the campaign lane name exists; no agent definition does).
- Token measurement in the forge (`token_cut` is dead code because checks
  report no tokens).
- Open-PR caps, campaign wall-clock limits, and identical-resubmission refusal.
- Schema migrations.
- A type checker, coverage gate, and a Python 3.10 CI leg.
- Dashboard tests, TypeScript behavior tests, and a browser-level XSS test.
- A campaign/board view in the dashboard.
- Automated job retention and backup/restore.
- Marketplace submission and current `agy` validation.
- ADR-0009 through ADR-0013.
- Automated Antigravity end-to-end runs (print mode still ends before
  background subagents finish; the smoke test drove stages manually).
- Cross-surface behavioral parity tests (only prompt parity exists).
- Per-lane prompt files (the lane mandate is a table inside the builder prompt).

---

## 7. Edge-case catalog

| # | Scenario | Expected | Current state |
| :--- | :--- | :--- | :--- |
| 1 | Corrupt `job.json` | Clean refusal | `job.py` refuses cleanly; `gate/route/forge/sandbox` traceback (LAT-003); `collect.py` crashes (LAT-032) |
| 2 | Dangling intent in `build` | Escalate to human | **Refused; recover exits 1** (LAT-001, reproduced) |
| 3 | Malformed `started` timestamp | Show `-` | **Traceback** (LAT-002, reproduced) |
| 4 | `job.py --help` | No side effects | **Creates the state root** (LAT-058, reproduced) |
| 5 | Two `job.py create` at once | One job, one refusal | Works (tested) |
| 6 | `create` concurrent with a locked job command | Both finish | **Possible lock-order deadlock until the 300 s timeout** (LAT-014) |
| 7 | `variants start` with shipped config | Works when swarm is enabled | **Always refused: max_variants 1 < 2 lanes** (LAT-008) |
| 8 | Round advances with settled variants | New variants possible | Refused until `variants clean` (LAT-009) |
| 9 | `gate.py --variant` after a round advance | Evidence in the variant's round | Writes the current round; `select` reads the recorded one (round mismatch) |
| 10 | Crash during `variants start` | No orphans | Earlier worktrees remain untracked (LAT-010) |
| 11 | Crash during forge | Cleanup possible | `_forge-wt-*` dirs leak; cleanup ignores them (LAT-011) |
| 12 | `gh` missing/invalid JSON | One-line error | Traceback (LAT-003) |
| 13 | PR merged by hand while running | Job becomes merged | Works on the next `queue`/`recover` |
| 14 | `gh pr merge` succeeded but state lags | Job proceeds | Job stays `merging` until reconcilued (LAT-004) |
| 15 | Merge gate fails after base merge | Explicit state | Message documents the in-worktree merge; nothing reconciles it (LAT-006) |
| 16 | Checks hang | Timeout + FAIL | Works: timeout, process-tree kill, `GATE: FAIL` |
| 17 | Checks rewrite the worktree | Evidence says so | Works (post-run check, tested) |
| 18 | Protected path changed | Checks never run | Works (tested) |
| 19 | Base branch force-pushed | Resync or escalate | Merge may fail → escalate; not tested |
| 20 | Issue edited instead of commented | needs-info resumes | Works (body hash, tested) |
| 21 | Issue closed while a job runs | Job stops or escalates | Queue only reports `skip`; agents keep running |
| 22 | Hostile board entry | Cannot change policy | Quoted as data (tested); model-level risk remains |
| 23 | Board compaction | Ids never repeat | Works (counter, tested) |
| 24 | Board concurrent appends | Unique ids | Serialized by the engine lock; direct library callers are not |
| 25 | Sandbox `--env GH_TOKEN` | Refused | Works; `--allow-secret` overrides (tested) |
| 26 | Sandbox command hangs | Timeout | **No timeout** (LAT-025) |
| 27 | Bench candidate has a `test_hidden.py` directory | Clear refusal | `copy2` raises (LAT-026 class) |
| 28 | Bench scores hostile candidate code | Isolated | Runs on the host as the user (LAT-026) |
| 29 | Dashboard URL with a payload in `jobs` | Rendered as text | **DOM XSS** (LAT-019) |
| 30 | Target repo has its own `agents/` dir | Bundled Doombots load | **Zero Doombots registered** (LAT-038) |
| 31 | Config sets `state_root` | OpenCode protects it | **Denies the wrong path** (LAT-039) |
| 32 | Fresh `npm install` | Reproducible | Resolves `@opencode/plugin@latest` (LAT-040) |
| 33 | Python 3.10 runtime | Works | Untested in CI (LAT-041) |
| 34 | Windows quoted `checks_command` | Args split correctly | `shlex(posix=False)` keeps quotes; doctor only warns |
| 35 | Read-only state root | PLUGIN_DATA fallback | Engine falls back; hook cannot see it (LAT-022) |
| 36 | Disk full during atomic write | Old state intact | Old state intact; `.tmp` file left behind |
| 37 | Two `metrics.py --out` at once | One report | Shared `.tmp` name can clobber |
| 38 | Long merge check + another command | Bounded wait | Waits up to 300 s, then refuses (improved) |
| 39 | Campaign candidate job deleted | Cost preserved | Works (tested) |
| 40 | Campaign reaches budget with open candidates | Stops | Stays `running`; `add` refuses; a human must stop it |

---

## 8. What is solid

Worth protecting during the fixes:

- **The single-writer invariant.** `job.py` is the only writer of `job.json`,
  with atomic replace and a validated state machine. `campaign.json` and the
  board follow the same pattern.
- **The gate as a real judge.** Protected-path fail-fast before execution, a
  timeout with a process-tree kill, a post-run worktree check, commit-bound
  evidence (`GATE` + `COMMIT`), and refusal of a dirty worktree.
- **The write-ahead event log.** Intent → outcome → abort is the right
  design; the gap is in recovery's preconditions (LAT-001), not in the log.
- **Quoting untrusted text.** Issue bodies, board entries and mission files
  are rendered as quoted data, never pasted as instructions.
- **Dry-run mode.** The whole pipeline is testable without GitHub.
- **The core/adapter seam.** Core is environment-agnostic (enforced by a
  purity test); surfaces are thin descriptors.
- **Cross-platform intent.** CI runs Ubuntu, macOS and Windows; the code uses
  `sys.executable`, list-form subprocesses, and a portable lock.
- **Test breadth and prompt parity.** 140 tests; the OpenCode bundle is
  byte-compared against the canonical prompts.
- **The swarm features stay inside the pipeline.** Variants and campaigns never
  bypass the job state machine; the forge refuses protected-path candidates;
  campaign merges remain human-owned.
- **Clean-room and licensing hygiene.** The third-party reference clone is
  untracked and gitignored; `NOTICE` is accurate; MIT is consistent.

---

## 9. Prioritized remediation roadmap

### P0 — before the next unattended run

1. **LAT-001** forced escalation in recovery + tests for every stage.
2. **LAT-002 / LAT-003** full validation on load and clean CLI error handling.
3. **LAT-007** one global lock for every transition into a running stage.
4. **LAT-029** cost capture from the surface, or remove the budget claims.
5. **LAT-028** measure noise and set the forge margin.
6. **LAT-017 / LAT-018** protect the evaluator (checks.ps1, core, bench) and move hidden tests out of agent reach.

### P1 — before v1

7. **LAT-015 / LAT-016** sandbox the gate or scope credentials; write the threat model.
8. **LAT-019** dashboard escaping + a DOM test.
9. **LAT-037 / LAT-038 / LAT-039 / LAT-040** package the engine and references, fix agent shadowing and state-root resolution, pin the dependency.
10. **LAT-032** fix the pilot collector (or merge it into `metrics.py`).
11. **LAT-030 / LAT-031** forge fingerprint and process-tree timeout.
12. **LAT-008 / LAT-009 / LAT-010 / LAT-011** variant lifecycle and cleanup.
13. **LAT-051 / LAT-052** real GitHub fake coverage, concurrency and crash matrix.
14. **LAT-053** type checker and coverage gate; widen ruff.
15. **LAT-021 / LAT-022** permission scope and hook resolution.
16. **LAT-045** reconcile the swarm docs with shipped behavior.

### P2 — polish

17. LAT-004–006, LAT-012–014, LAT-025–027, LAT-033–036, LAT-041–044,
    LAT-046–050, LAT-054–057, LAT-058–062.

---

## 10. Reconciliation with the 2026-12-11 audit

The earlier audit's remediation table was re-checked against the code:

- **Confirmed fixed:** path-id validation, protected-path fail-fast, gate
  timeout and post-run check, create locking, Windows bounded-wait locks,
  sandbox credential refusal, non-root POSIX sandbox default, forge
  interleaving/deadline/fingerprint (partially, LAT-030), campaign cost
  persistence, metrics round-1 first pass, board counter/compaction, corrupt
  event-log tolerance, prompt bundling, ADR-0008, repo-root clone hygiene.
- **Partially addressed:** gate executing branch code (LAT-015), credential
  scope (LAT-016), prompt injection (LAT-020), board scrubbing (LAT-024),
  process-lifetime locks (LAT-014), cost tracking (LAT-029), Windows quoting,
  fake-`gh` coverage (LAT-051), concurrency tests (LAT-052), lint/type/coverage
  (LAT-053), schema versioning (LAT-059).
- **Not fixed despite the claim:** the state-root write probe on every import
  (LAT-058, reproduced).
- **Disputed:** the earlier audit marked dashboard escaping "verified". A
  concrete unescaped interpolation exists (LAT-019).
- **Still environment-gated:** the Docker sandbox test (LAT-056).
- **Still deferred:** slow-test markers (LAT-055), campaign view in the
  dashboard (LAT-062).

---

## 11. Closing assessment

Latveria's architecture remains its strongest part: a small deterministic
core with explicit invariants, wrapped by agents instead of ruled by them, now
extended with a board, variants, a comparative forge and campaigns without
bypassing the state machine. The engine and its tests deserve trust.

What does not yet deserve trust is the outer shell: recovery has a confirmed
stuck-state path, several advertised swarm limits are inert, the noise number
that every comparative claim depends on is unmeasured, the OpenCode package
cannot run standalone, and the evaluator is still partly inside the tree it
judges. None of this needs a redesign; it needs the P0 list, honest status docs,
and one real GitHub loop. Do that, and the pilot data becomes something to
believe.

---

## 12. P0 remediation (branch `audit-2026-12-17`, 2026-12-17)

Implemented after this audit was written; the text above is the snapshot that
motivated it. Full suite after the changes: **151 tests, OK** (1 Docker test
skipped).

| P0 item | Status | What changed |
| :--- | :--- | :--- |
| LAT-001 | **Fixed** | `job.py force_escalate`: a journaled, forced `needs-human` move for recovery that bypasses the normal evidence preconditions and notifies the issue/PR best-effort. Tests cover `build`, `gate`, `review`, `approve`, `merging` and a missing worktree. |
| LAT-002, LAT-003 | **Fixed** | `validate_job` now checks optional fields (timestamps, pr, cost, intake, gate, schema, reviewer map); `_lib.read_job` is used by gate/route/forge/sandbox; every CLI turns a bad record or a missing `gh` into a one-line error instead of a traceback. |
| LAT-007 | **Fixed** | One `ENGINE_LOCK` serializes create, needs-info resume, feedback and recover; the slot decision happens inside it. A test fills the only slot and proves feedback is refused. |
| LAT-029 | **Partially addressed** | Campaigns enforce candidate (20) and wall-clock (8 h) caps beside the dollar budget; `swarm start` warns when cost tracking is off; the unused `variant_budget_usd` was removed. Automatic surface usage capture is still missing (needs the surface APIs). |
| LAT-028 | **Addressed for checks** | `metrics.py --calibrate` measures repeated check runs. Measured 3/3 pass, spread 0.0 → `forge.noise_pass_rate` is 0.0. Model-output noise still needs the benchmark; seconds noise was large (SD 148.9 s). |
| LAT-017, LAT-018 | **LAT-017 fixed; LAT-018 partial** | `protected_paths` now covers `checks.ps1`, core, adapters, `hooks.json` and the benchmark tasks, and the Antigravity hook matches. Hidden tests are still readable from the main checkout; true isolation is an open ADR (noted in `bench/README.md`). |

## 13. P1 remediation (same branch, 2026-12-17)

Second batch. Full suite after P1: **162 tests, OK** (1 Docker test skipped).
Ruff (widened) and mypy (3.10 target) pass; coverage is 92% with a CI gate at
88% (the gate is a regression gate over the whole tree - engine logic that runs
in subprocesses is not counted).

| P1 item | Status | What changed |
| :--- | :--- | :--- |
| LAT-015, LAT-016 | **Partially addressed** | `docs/THREAT-MODEL.md` written and linked from DESIGN/README; the gate withholds credential-shaped environment variables (`checks_env_allow` opts back in). A sandboxed gate and scoped credentials remain future work. |
| LAT-019 | **Fixed** | The dashboard status line is a text node, job fields are escaped, link schemes are restricted, reviewer names are sanitized in URLs; node-based DOM tests were added. |
| LAT-037–LAT-040 | **Fixed** | The OpenCode package bundles the engine and skill references at pack time (`npm run check-pack`), merges workspace and bundled agents, resolves the state/data roots like the engine, and pins `@opencode/plugin`. |
| LAT-032 | **Fixed** | Pilot collector: tolerant loads, numeric round order, event-based escalation, state-root resolution, escaped table cells. The selftest covers a corrupt record and a resumed escalation. |
| LAT-030, LAT-031 | **Fixed** | Forge baseline fingerprints include the interpreter and installed packages; the forge shares the gate's process-tree timeout (a grandchild is proven dead). |
| LAT-008–LAT-011 | **Fixed** | Variants can start in a later round with unique ids, roll back on a partial start, and promote within their own round; cleanup removes forge worktrees. |
| LAT-051, LAT-052 | **Partially addressed** | The fake `gh` now covers the full PR lifecycle against a real bare remote, and tests cover a full merge, concurrent feedback, and recovery from every stage. The crash-point matrix and more concurrency cases remain. |
| LAT-053 | **Partially addressed** | Ruff widened to `E4,E7,E9,F`; mypy added to CI; coverage gate at 88%. `E501` and subprocess coverage remain. |
| LAT-021, LAT-022 | **Partially addressed** | The plugin resolves state/data roots like the engine and denies board/swarm/campaign state; the hook guards the `PLUGIN_DATA` fallback, normalizes Windows case and expands `~`. Subagent permission inheritance is still unverified. |
| LAT-045 | **Mostly addressed** | Swarm docs now state what is shipped versus planned; DESIGN, README, REFERENCE and plan status lines were refreshed. |

## 14. P2 remediation (same branch, 2026-12-17)

Third batch. Full suite: **166 tests, OK** (1 Docker test skipped). Ruff,
mypy, `tsc` and the node tests pass. Implemented where it was safe; the rest is
recorded with the reason.

| P2 item | Status | What changed |
| :--- | :--- | :--- |
| LAT-004 | **Fixed** | `job.py merge` waits up to 30 s for GitHub to report `MERGED` before the transition. |
| LAT-005 | **Partial** | `gh_json` retries the command and its parse. Mutating `gh` commands are deliberately not retried (a retry could duplicate a comment or label). |
| LAT-006 | **Fixed** | A post-sync gate failure resets the worktree to the pre-merge commit and says so; a test drives a merge that fails the gate and asserts the reset. |
| LAT-012 | **Fixed** | Campaign id allocation runs under the engine lock. |
| LAT-013 | **Fixed** | The gate writes its log, JSON and Markdown atomically (the forge already did). |
| LAT-014 | **Fixed (leak); accepted (lifetime)** | A failed lock acquisition no longer leaks the handle. Locks are still held per process: releasing them early would let another process interleave with a transition, and the bounded wait makes it safe. |
| LAT-025 | **Fixed** | Sandbox containers are named, timed out (`swarm.sandbox.timeout_s`) and removed on expiry. The dry-run argv is unchanged. Not runtime-tested here (no Docker). |
| LAT-026 | **Open** | Benchmark scoring still executes candidate code on the host. A sandbox flag needs a container flow for the hidden tests; recorded for later. |
| LAT-027 | **Fixed** | The benchmark HTML report escapes every field; a test feeds hostile values. |
| LAT-033 | **Fixed** | Metrics reads tokens from `usage` events, counts a current `needs-human` stage, and averages rounds over started jobs. |
| LAT-034 | **Documented** | The two collectors remain (engine metrics vs pilot human-log metrics); `metrics/BASELINE.md` now names each and its output. |
| LAT-035 | **Partial** | The forge retries when the base side is also mostly invalid. Identical-resubmission refusal and overload detection remain open. |
| LAT-036 | **Fixed** | Bench records `no tests ran` on a discovery error and validates `--cost` as a finite non-negative number. |
| LAT-041 | **Fixed** | A Python 3.10 CI leg was added (no 3.11+ syntax is used; ruff targets 3.10). |
| LAT-042 | **Blocked** | No `agy` in this environment or on the CI runner; Antigravity validation stays manual. |
| LAT-043 | **Blocked** | `index.ts` cannot load in plain node (`@opencode/plugin`'s schema import needs the host bundler), so the load smoke stays on `agents.ts`. |
| LAT-044 | **Blocked** | Manifest field validity needs `agy plugin validate`. |
| LAT-046–LAT-050 | **Fixed** | Done in the P1 batch: engine README/DESIGN trees, plan statuses, swarm docs, REFERENCE and the missing-ADR note. |
| LAT-054 | **Fixed** | Done in P1: dashboard DOM tests and OpenCode plugin tests. |
| LAT-055 | **Fixed** | `LATVERIA_FAST=1` skips the slow engine and forge integration tests; documented in `latveria/README.md`. |
| LAT-056 | **Blocked** | No Docker daemon available. |
| LAT-057 | **Fixed** | Artifact readers and the context provider tolerate invalid UTF-8; a robustness test covers it. |
| LAT-058 | **Accepted** | The once-per-process writability probe is deliberate (documented in `state_root`): it is the only reliable cross-platform way to pick the read-only fallback before the first state write. |
| LAT-059 | **Fixed** | `schema` is checked on load for jobs and campaigns; an unsupported version is refused. A migration policy is still just a documented convention. |
| LAT-060 | **Fixed** | Backup/restore runbook added to `latveria/README.md`. |
| LAT-061 | **Fixed** | `doctor` now checks `gh auth`, the dashboard, `checks.ps1` on Windows and campaign readability. |
| LAT-062 | **Partial** | The Command Board shows campaigns (escaped, tested). The Royal Archives board is still CLI-only. |
| LAT-063 | **Info** | No action; files-only observability is appropriate for a local plugin. |
