# 02 — What to Borrow

Where Latveria is today, what the swarm does better, and an honest
adopt / adapt / avoid split.

---

## 1. The two engines have different jobs

| | Latveria pipeline | Swarm |
| :--- | :--- | :--- |
| Purpose | Deliver a known issue as a verified PR | Discover changes that make the base system better |
| Shape | Deterministic state machine (`intake → spec → build → gate → review → approve → merging`) | Emergent search loop over a shared world |
| Unit of work | One issue, one job, one branch | One mission, many agents, many PRs |
| State | `job.json`, sole writer `job.py`, write-ahead event log (`DESIGN.md` §5) | Board history + forge state; no single writer |
| Success | PR merged with evidence, least human attention | Measurable improvement over baseline |
| Cost profile | Per delivery, bounded by `max_rounds` | Per campaign, potentially large (their run: ~$500) |
| Failure mode | Stuck job → escalate to human | Drift, noise, wasted spend, merge starvation |

They are complementary. Latveria's determinism is an asset the swarm lacks;
the swarm's *epistemics* are what Latveria lacks.

---

## 2. Gaps in Latveria that the swarm addresses

| Gap today | Evidence in this repo | Swarm mechanism that answers it |
| :--- | :--- | :--- |
| **One builder = one idea.** If the first approach fails the gate, Latveria retries the same approach. | `max_rounds: 3` (`latveria/config.json`), one builder per round (`agents/latveria-builder.md`) | Multiple lanes / variants try different approaches in parallel (`swarm/spec.yaml`, `swarm/prompts/roles/`) |
| **No memory between jobs.** Each job folder is isolated; the next builder repeats the last one's failed experiment. | Job artifacts live under `.latveria/jobs/<job-id>/`; nothing is shared across jobs | The message board as shared memory (`swarm/prompts/team.md` §"The board") |
| **Binary gate.** A change can pass and still be slower, bigger or costlier than main. | `gate.py` writes `GATE: PASS\|FAIL` from checks + protected paths | The forge's comparative rule: better pass rate, or same with fewer tokens / less time / smaller code (`forge/world.py::decide`) |
| **Coordination load.** The orchestrator routes every step; a human watches the board. | `skills/latveria/SKILL.md` "Advancing a job" |
| **No self-improvement loop.** Latveria improves only when a human files an issue or edits prompts. | `latveria/config.json` + agent prompts are hand-edited | The whole swarm: main improves by measured selection |
| **Retry without diagnosis.** A failed round gets the log, but there is no lane whose job is to classify failures across jobs. | The orchestrator sends the log back to the builder (`skills/latveria/SKILL.md`) | The `failures` lane: read logs, diagnose the *kind*, route it |
| **No held-out check of our own agents.** We test the engine, not whether the agents got better. | `latveria/tests/` tests code, not agent performance | Practice vs hidden split (`tasks/make_split.py`, `scripts/hidden_tracker.py`) |

---

## 3. Adopt / adapt / avoid

### Adopt now (low risk, high value)

| Idea | Why | Latveria form |
| :--- | :--- | :--- |
| **Shared board** | Cross-job memory is the cheapest compounding mechanism. | Append-only board under the state root; engine auto-posts gate/review/escalation events; agents post intent and results. |
| **Lane specialization** | Different mandates produce different ideas from the same model. | Variant builder prompts per lane (`tools`, `context`, `prompt`, `failures`). |
| **One idea per PR / one lead per round** | Keeps evaluation clean and diffs reviewable. | Already close: keep one coherent change per round; enforce in variant prompts. |
| **Post failures, not just successes** | Saves the next agent an hour. | Board entries for refuted approaches, with the evidence. |
| **Cheap pre-check before model time** | The forge gate catches broken uploads before the expensive check. | Latveria's gate already does this (`gate.py`); keep it as the first filter for every variant. |
| **Repeat measurements** | One run proves little. | Comparative forge runs checks N times; report variance. |
| **Baseline freshness** | A stale baseline is an unfair one. | Re-measure `main` before comparing if older than a configured age. |
| **Discard invalid runs** | Overload is not a result. | Classify timeouts/infrastructure errors and exclude them, with a cap. |

### Adapt (valuable, but needs design)

| Idea | Why it needs adaptation | Proposed adaptation |
| :--- | :--- | :--- |
| **Parallel diverse builders** | Latveria's round model assumes one worktree/branch and one PR. | Variants run in side worktrees before the PR exists; the engine promotes one winner to the canonical branch, then the normal pipeline continues. See [`04-architecture.md`](04-architecture.md). |
| **Comparative merge check** | The delivery gate must stay binary and fast for routine issues. | Use the comparative check only in swarm/self-improvement mode; delivery keeps `GATE: PASS\|FAIL`. |
| **Peer review between agents** | Latveria's reviewers are already independent, but they don't review each other's variants. | Reviewers see a `variants.md` comparison and judge the winner; no agent self-approves. |
| **Steward role** | Latveria has an approver, not a continuous flow keeper. | A "steward" Doombot in swarm campaigns only: triages board, dedupes work, reviews queue. Not in the delivery path. |
| **Hidden exam** | We have no benchmark for our own agent quality. | Build a small held-out benchmark of representative issues with hidden tests, owned by the main checkout. See [`07-metrics-and-evaluation.md`](07-metrics-and-evaluation.md). |
| **Container isolation** | Latveria runs locally with the user's credentials. | Default stays worktrees. Optional hardened mode on a separate machine with no credentials, only for swarm campaigns. |

### Avoid

| Idea | Why not |
| :--- | :--- |
| **Agents self-merging** | Violates Latveria's merge-authority invariant (`job.py merge` only). The swarm's forge can auto-merge because it owns the repo; Latveria's repo is the user's. |
| **Fully emergent coordination as the default** | The swarm's own run shows drift: 8 silent hours, 301 posts, 3 merges. Latveria's deterministic state machine is a feature. |
| **Running the evaluator inside the agent-writable tree** | The swarm deliberately keeps `forge/adapter.py` outside the repo. Latveria already has `protected_paths`; extend that principle to the forge code and benchmark tasks. |
| **Giving swarm agents the user's git/gh credentials** | The swarm's security model assumes no credentials. Latveria's local model assumes the opposite. Mixing them breaks the trust boundary. |
| **Unbounded runs and budgets** | Their run spent ~$145 after the agents were out of ideas. Latveria needs hard budget and stop conditions. |
| **Copying Docker/Legion/Modal wholesale** | Heavy operational cost for a local plugin. Keep as an optional, separately-documented mode. |

---

## 4. The priority order and why

1. **Shared board (S1).** It is file-based, cheap, and immediately reduces
   repeated failures. It requires no new execution model and no new
   credentials. It also creates the raw material for everything later: the
   history of what worked and failed is what a swarm would read.

2. **Variant builders (S2).** This changes the builder step only. The gate
   stays authoritative, the engine stays the sole writer, and the winner is
   chosen with existing evidence. It directly attacks "one builder = one
   idea" without touching the delivery guarantees.

3. **Comparative forge (S3).** Only useful once there is something to compare
   (variants) and something to compare on (a benchmark). It turns evidence
   from "passes" into "is better". It is also the foundation of any
   self-improvement campaign.

4. **Swarm campaign (S4).** The full loop: mission, lanes, board, forge,
   rounds. This is where the swarm's shape appears, but bounded by Latveria's
   engine and the human's authority.

5. **Hardened multi-agent mode (S5).** Optional and last: containers on a
   separate machine only if the first four prove value and isolation becomes
   a real need.

---

## 5. What "superintelligent" honestly means here

The swarm does not make Latveria intelligent in a mystical sense. It creates
a **compounding improvement loop**:

```text
attempt → measure → keep the better → remember why → attempt differently
    ↑                                              │
    └──────────────────────────────────────────────┘
```

Each turn of the loop is small. The compounding comes from three things:

- **Selection**: only measured improvements survive, so the base gets better
  monotonically (on the measured distribution).
- **Memory**: failures are written down, so the search does not revisit them.
- **Diversity**: different mandates explore different regions, so the search
  does not collapse to one idea.

That combination is what makes a system improve itself with less human input.
It is also exactly why the loop needs honest measurement and a human-owned
merge gate: a compounding loop on a wrong metric compounds the wrong thing.
