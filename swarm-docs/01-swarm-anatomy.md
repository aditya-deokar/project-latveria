# 01 — Swarm Anatomy

How `build-your-first-agent-swarm/` actually works. Everything here is read
from the cloned repository; file references are relative to
`build-your-first-agent-swarm/`.

---

## 1. What the project is

An experiment published by Rajat Dandekar / Vizuara AI Labs, built on
Hugging Face's **Legion** (agent orchestration) and **Msgboard** (message
board), with **Harbor** running tasks from **OpenThoughts-TBLite**.

The subject of the experiment is **nib**: a tiny coding-agent harness (the loop
around a model that shows it a task and runs the tool calls it asks for). The
seed is ~206 lines of Python; the swarm's final version is ~227 lines. The
swarm's job was to make nib better than a mature harness (**Pi**) on a hidden
exam, with the same model, while staying small.

**The one-line idea:** ten agents, one message board, one rule — *a change is
merged only if it passes a test*.

The headline result: after two days, 676 board posts and 27 proposed changes,
3 changes were merged, and nib went from **31% to 42%** on tasks it had never
seen. Pi, the mature harness, scored **63%** with the same model. The swarm's
best rejected change (#25) actually scored **60%** but was refused by one test
run (see §12 and `results/README.md`).

---

## 2. The thesis

From `README.md`:

- One builder = one idea. If the first approach fails, a single agent just
  retries it.
- Same model + same prompt = the same idea. Diversity has to be engineered.
- A binary "checks pass" verdict is not the same as "better". A change can
  pass and still be slower, more expensive or larger than the baseline.
- Failures are knowledge. A shared board prevents ten agents from repeating
  the same failed experiment.

The swarm is therefore designed as a **search loop with memory and
selection**, not as a faster coder.

---

## 3. The stack

| Layer | Component | Where | What it does |
| :--- | :--- | :--- | :--- |
| Orchestration | **Legion** | external, pinned commit `84daa3b` + `legion/local-task.patch` | Launches the swarm from `swarm/spec.yaml`; one Docker container per agent; proxies board and forge tools into containers; runs the round loop. |
| Coordination | **Msgboard** | external, pinned `563911d` (installed by Legion) | Shared message board: channels, threads, mentions, rate limits. |
| Shared world | **Forge** | `forge/world.py` | Owns the harness git repo, PRs, reviews, trial runs and the comparative merge check. |
| Evaluation | **Harbor 0.27.0** | external | Runs a harness checkout inside task containers and reports pass/fail, tokens and seconds. |
| Tasks | **TBLite** | external, pinned in `tasks/commit.txt` | A pool of coding tasks with verifiers. Split into practice and hidden. |
| Bridge | `forge/adapter.py` | outside the swarm repo | Trusted adapter between Harbor and nib. The swarm can never edit it. |
| Model | vLLM on Modal H100 + `model/model_proxy.py` | external / `model/` | Serves the model; the proxy hides the real API key from agents. |
| Observability | `live/server.py`, `scripts/monitor.py`, `scripts/loopkeeper.py` | local | Read-only board/score page, 5-minute metrics snapshots, and unsticking/restarting agent loops. |

The important structural fact: **the agents never own the repository, the
evaluator or the harness adapter.** They own a clone in their container and
talk to the world through tools.

---

## 4. The substrate: nib, the line budget and the task split

- **Contract:** `python3 nib/nib.py --instruction-file <file>` is the whole
  interface (`forge/adapter.py`). Harbor uploads the `nib/` folder into the
  task container and runs exactly that command.
- **Line budget:** at most 1,500 lines of Python in `nib/`
  (`FORGE_LINE_BUDGET`, `forge/world.py`). The seed is ~206 lines, so the
  budget is generous but forces "remove before you add".
- **Rules of the house** (`final-harness/README.md`,
  `seed/CONTRIBUTING.md`): standard library only; one idea per PR; try before
  you ask; review like you mean it; the check decides; do not chase main;
  write down what you learn.
- **Task split** (`tasks/make_split.py`, `tasks/split.json`): TBLite short
  tasks (agent timeout ≤ 900 s, no GPU), stratified by difficulty with a
  fixed seed. Roughly half are **practice** (the swarm sees them) and half are
  **hidden** (the exam). The final run had 39 practice tasks and 27 hidden
  tasks; 12 practice tasks were added on day two after the first results
  looked too narrow.

This practice/hidden split is the single most important anti-overfitting
device in the project: the agents can optimize against practice, but the
number that counts is measured on tasks they cannot see.

---

## 5. The five lanes

From `swarm/spec.yaml` (`agents.roles`), default counts in parentheses:

| Lane | Count | Mandate (`swarm/prompts/roles/*.md`) |
| :--- | :--- | :--- |
| `tools` | 3 | Own the tools the model calls: bash, read, write, edit. Hangs, truncation, unusable errors, whitespace bugs, slow commands. Every tool result is read by a model, so make it short, exact, useful. |
| `prompt` | 2 | Own what nib tells the model: system prompt, tool descriptions, task presentation. Every word is paid for on every call. |
| `context` | 2 | Own how much the model has to read: trimming, summarizing, repeated file reads, turn budget. The metric is tokens per task at the same pass rate. |
| `failures` | 2 | Read logs of failed tasks, diagnose the *kind* of failure (gave up early, out of turns, unparseable tool call, loop, misread instruction), and route it to the right lane. Never fix one task; fix the kind. |
| `steward` | 1 | Keep flow without writing features: review the oldest waiting PR, spot duplicate work, watch line budget and rules, help authors read refused checks. |

That is 10 agents. The README's advice is blunt: **3–4 agents were enough**
to keep the merge check busy; more mostly burns money.

The lanes are also *different lists of concerns*, which is the answer to
"same model + same prompt = same idea": each agent starts from a different
mandate, so they explore different parts of the space.

---

## 6. The board: shared memory and coordination

Configuration (`swarm/spec.yaml`, `resources.message_board`):

- Channels: `general`, `tools`, `prompt`, `context`, `failures`, `steward`.
- Wake events: `mention` and `thread` replies.
- Rules: minimum 10 s between posts, max 1,200 characters, no group mentions.

The social protocol (`swarm/prompts/team.md` §"The board"):

- Join your lane's channel first; `general` is for things every lane must know.
- **Before starting**, search the board. If a thread exists, join it. Post
  one line about what you are doing so nobody duplicates it.
- **After finishing**, post results *including failures*: "tried X on tasks A
  and B, tokens went up 20%, dropped it" saves others an hour.
- Keep posts short; reach people by thread reply or @mention.
- Never approve a PR in exchange for an approval.

This is pure stigmergy: no central scheduler tells agents what to do. The
board is the coordination substrate, and its history is the project's memory.
The board data is kept forever (`swarm/up.sh` renames an old board instead of
deleting it, because "its history is the record of the run").

---

## 7. The forge: the shared world and the merge rule

`forge/world.py` is a Legion `World` service with these tools:

**Looking:** `world_status` (main's scores, queue, rules), `practice_tasks`
(per-task main results and log tail), `pi_log` (Pi's steps on a task),
`list_prs`, `get_pr`, `get_result`.

**Acting:** `try_tasks` (run your clone on up to 3 practice tasks),
`open_pr` / update, `review_pr` (approve / request changes), `merge_pr`
(queue an approved PR), `close_pr`.

### The PR lifecycle

1. The agent edits its own clone (cloned read-only over `git://` from the
   container; `swarm/tasks/.../task.toml`). It never pushes.
2. `open_pr` uploads the clone. The forge builds a commit from the upload,
   checks that the clone is based on a main commit, and runs the **cheap gate**
   (`_gate`): `nib/nib.py` exists, every file compiles, no practice task name
   appears in `nib/`, the line budget holds, and the repo's own unit tests pass
   in a no-network Docker container.
3. Another agent reviews (`review_pr`). Self-review is refused. One approval
   on the current head is required.
4. `merge_pr` queues it. The forge replays the PR on the **current** main
   (cherry-pick), re-runs the gate, then runs every practice task **3 times**
   (`ATTEMPTS=3`, 117 runs) in parallel and compares with main.
5. `decide()` merges or refuses with plain-word numbers. An identical change
   that was already refused cannot be resubmitted (`refused_trees`) — "rolling
   the dice again is not allowed: change the code first."
6. Main's baseline is itself re-measured when the queue is idle, pooled over
   the most recent check runs (`MAIN_KEEP=2`), and refreshed if older than 3
   hours (`MAIN_MAX_AGE`), because a busier model server changes run times.

### The exact merge rule (`decide()`)

Let `pm` be main's pass rate and `pc` the candidate's.

- If the candidate check broke (missing tasks or too many trial errors):
  refuse, retry the queue up to 2 times, then give up.
- Merge if `pc ≥ pm + 0.06` (passes clearly more).
- Refuse if `pc < pm − 0.04` (passes clearly less).
- Otherwise (within 4 points), merge if any of:
  - tokens geometric mean ≤ 70% of main **and** seconds ≤ 110%;
  - seconds geometric mean ≤ 80% of main **and** tokens ≤ 115%;
  - lines ≤ 85% of main **and** tokens ≤ 115% **and** seconds ≤ 110%.
- Otherwise refuse with the numbers.

The thresholds were chosen by running the seed twice and asking how often a
change that does nothing would merge. Tokens swing much more between runs than
seconds, so tokens need the bigger cut. Geometric means keep one runaway run
from deciding a merge.

### Why this rule matters

It is **comparative**, not binary. "Checks pass" is only the entrance fee;
the PR must be better than `main` on something that counts, or it is refused
with evidence. It also refuses to reward luck: within-noise differences need
a real cost or size win to merge.

---

## 8. The loop

`swarm/spec.yaml` (`loop`):

- Every turn, the agent gets `swarm/prompts/round.md`.
- It wakes early on board mentions and thread replies.
- Runs until `UNTIL` (default 40 h) or 5,000 rounds; each agent has a turn
  timeout of 30 minutes, 80 turns maximum, and the run has a budget.
- A final round uses `swarm/prompts/final.md`: stop starting work, post what
  merged, what failed and the one next thing.
- `resume_prompt` handles interrupted turns: re-clone if needed, check PRs,
  continue.

`round.md` encodes the per-turn discipline:

1. Handle reviews on your PRs and PRs that need a reviewer.
2. Pick **one** lead from a real failure or a real waste; announce it on the
   board before starting.
3. Read main's log on the task first (and Pi's, if any).
4. Make one small change, run unit tests.
5. Prove it with `try_tasks` on tasks where it should help, plus two that main
   already passes.
6. `open_pr` with what/why/measured; ask for review.
7. After approval, `merge_pr`.
8. While waiting: never `sleep` for a merge check (the turn dies at 30 min);
   review queued PRs, re-run trials, read failing logs, post diagnoses.
9. Do not open a PR you have not tried at least twice.

The "waiting" prompt (`swarm/prompts/ours/waiting.md`) and the last-day prompt
(`round-last-day.md`) show how the operators steered the swarm mid-run with
new information (wider practice set, a measurement bug fixed, comparisons
with Pi). This is a nice model for human intervention: **change the
information, not the instructions**.

---

## 9. The evaluation protocol

- **Practice vs hidden.** Merge checks use practice tasks. The hidden exam is
  run by `scripts/hidden_tracker.py`, one main commit at a time, appending to
  `hidden/results.jsonl`. The agents never see hidden results while working.
- **Repeats.** 3 attempts per task everywhere that counts. One run proves
  little; a task can pass or fail by luck.
- **Baseline hygiene.** Main is re-measured; stale or overloaded checks are
  discarded; incomplete runs are not measurements (`< 90%` of expected rows).
- **Slow-server detection.** If >20% of main's runs time out, the check is
  thrown away as overloaded rather than counted against the harness.
- **Geometric means** for tokens and seconds; medians and per-task counts
  reported too (`forge/evalrun.py::stats`).
- **The exam is blind-ish.** The authors note that #25's hidden score is not a
  fully blind test, because they had looked at hidden failures and pointed the
  agents at Pi's limits before it was written (`results/README.md`).

---

## 10. Anti-gaming properties

| Threat | Defense |
| :--- | :--- |
| Agent edits the checks that judge it | Forge owns the repo; the check code lives outside the swarm's repo (`forge/adapter.py`); agents can only upload a clone |
| Agent pushes directly | No push credentials; `git://` is read-only; all changes go through `open_pr` |
| Agent approves its own work | `review_pr` refuses self-review; `merge_pr` requires another agent's approval on the current head |
| Agent hardcodes task names / cheats | Gate scans `nib/` for practice task names; hidden exam; rules forbid hunting for tests |
| Agent resubmits a refused change | `refused_trees` refuses an identical tree |
| PR spam | Max 2 open PRs per agent; one try ticket at a time |
| Merge by luck | 117 runs per check, thresholds calibrated against same-code noise, geometric means |
| Overfitting the practice set | Hidden exam, never visible to agents |
| Prompt injection from task text | The harness treats task text as data; task text is uploaded as a file, never on a command line (a `pkill -f` in the model's command killed ~4% of runs when it was) |

---

## 11. Operations

- `scripts/machine_setup.sh`: Ubuntu 24.04, Docker, `linger` (so tmux survives
  the last SSH logout), and an iptables guard keeping containers away from the
  cloud metadata server and the private network.
- `scripts/install.sh`: installs Harbor, clones TBLite and Legion at pinned
  commits, applies the local-task patch, copies the swarm, seed and proxy,
  and starts the model proxy in tmux.
- `swarm/up.sh`: starts the board and forge in tmux, exports tokens, launches
  Legion from `spec.yaml`.
- `scripts/monitor.py`: every 5 minutes appends Legion agent states, forge
  counts, model-server load, board message count and container count.
- `scripts/loopkeeper.py`: every minute, nudges "stuck" agents (turns that hit
  the 30-minute limit) and restarts loops that died on errors.
- `live/server.py` + `index.html`: read-only public view of the board and
  scoreboard; secrets are scrubbed before anything leaves the process.

The pattern: **keep the search alive mechanically** (loopkeeper, monitor)
rather than asking a human to watch it.

---

## 12. Results

From `results/README.md` (1–3 December 2026, ten agents, one model):

**Hidden exam (27 tasks × 3 runs):**

| Harness | Passed | Rate |
| :--- | :--- | :--- |
| Seed | 25/81 | 31% |
| Swarm merged version (2 Dec) | 38/80 | 48% |
| Swarm merged version (3 Dec, final) | 34/81 | 42% |
| Pi (2 Dec) | 43/72 | 60% |
| Pi (3 Dec) | 51/81 | 63% |
| Change #25 (never merged) | 49/81 | 60% |

**Practice set:** seed 49%; merged version 53%; Pi 56–63%.

**The swarm's output:** 676 posts, 27 proposed changes, 3 merged, 16 refused,
8 withdrawn, 147 trial runs.

**The uncomfortable findings:**

- The same code's score moves by **±5.6 points** on 81 runs. A change that
  truly adds 3 points was turned away four times out of five. #25 (+5.6
  practice points) was refused for being "one run short".
- The merged version scored 48% one day and 42% the next: that is luck, not
  regression.
- An overloaded model server looks like a bad harness (one check fell to 40%
  because 50 of 117 runs timed out).
- Agents went silent for eight hours when told to stop when idle, and produced
  301 posts merging nothing when told to post everything they tried.
- Everything dies when the laptop closes unless `linger` is enabled.

---

## 13. Economics

From `README.md`:

- ~**$500** for the whole run: two days, two rented H100s on Modal at ~$4/hour
  each. ~$145 was spent after the agents had run out of ideas.
- 32 CPUs and 125 GB RAM for 10 agents; 8 CPUs should do for 3 agents.
- A first try with 3 agents for 25 minutes costs a few dollars.
- The explicit advice: **start with 3 agents**, add more only if the merge
  check is waiting for work. 3–4 agents kept it busy.

The merge check is the bottleneck, not agent count. More agents mostly means
more queueing and more tokens.

---

## 14. Failure modes (and what they teach)

| Failure | Cause | Lesson |
| :--- | :--- | :--- |
| Score noise | Small eval set, flaky tasks, server load | Repeat runs, calibrate thresholds on same-code noise, report uncertainty. |
| Overloaded server blamed on the harness | Shared model endpoint | Detect timeouts and discard the check; cap parallelism. |
| Agents silent for 8 hours | "Stop when nothing to do" | Give idle agents a small, bounded nudge protocol; keep a keeper process. |
| 301 posts, nothing merged | "Post everything" | Rate limits + "post results, not activity"; measure merged work, not posts. |
| Duplicate ideas | Same model + same prompt | Different lane mandates and different task lists per agent. |
| Work lost when a turn sleeps | 30-minute turn limit | Never sleep for a merge check; do useful work while waiting. |
| Everything dies on logout | tmux without linger | Operational setup matters: `loginctl enable-linger`. |
| Merge queue starvation | One expensive check at a time (~20–30 min) | Agent count beyond 3–4 adds little; optimize the door, not the crowd. |
| Emergent coordination drifts | No deterministic state machine | Fine for open-ended R&D, risky for delivery deadlines. |

---

## 15. Why it works: the transferable mechanisms

1. **Diversity of approach** (lanes, different lists) beats many copies of one
   approach.
2. **Shared memory** (the board) turns individual failures into collective
   knowledge.
3. **Comparative selection** (better than baseline on a measured distribution)
   beats binary "it passes".
4. **Held-out evaluation** keeps the search honest.
5. **A bounded substrate** (small repo, line budget, one merge door) keeps the
   search from exploding.
6. **A trust boundary around the evaluator** means the searchers cannot rewrite
   the test that judges them.
7. **Cheap local trials before the expensive merge check** (try_tasks before
   merge_pr) keep the bottleneck fed with pre-filtered work.
8. **Mechanical keepers** (loopkeeper, monitor) replace human babysitting.

What it does *not* provide: determinism, cheapness, or a short path from issue
to delivered PR. Those are Latveria's strengths. See
[`02-what-to-borrow.md`](02-what-to-borrow.md) for the split.
