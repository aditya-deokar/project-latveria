# Swarm Docs

Analysis of the cloned **Build your first agent swarm** project
(`build-your-first-agent-swarm/`) and a concrete plan for bringing its best
ideas into Project Latveria.

**Status:** the mechanisms described here are implemented as engine commands,
artifacts and config (S0–S5); the statistical validation of the swarm track is
still open. Per-phase status is in `03-integration-plan.md`, and the system
audit with its remediation state is `audit.md`. Nothing in this folder changes
shipped behavior: these documents are the design record and the explanation of
why.

---

## Executive summary

Latveria today is a **production line**: one issue → one builder → gate →
reviewers → PR (`DESIGN.md` §6). It is good at delivering a known piece of
work with little human attention.

The swarm is a different machine: an **R&D team**. Many agents try many ideas
on the *same* codebase for a long time, share what they learn on a message
board, and only changes that measure better than the current baseline survive
a comparative merge check.

> The pipeline answers: *"How do we deliver this issue with least human
> attention?"*
> The swarm answers: *"How does Latveria get better at delivering, without a
> human improving it by hand?"*

We should **not** replace the pipeline with the swarm. We should steal its
three strongest mechanisms, in this order:

| Order | Mechanism | Latveria name | Why first |
| :--- | :--- | :--- | :--- |
| 1 | Shared message board between jobs | Royal Archives (write side) | Cheapest. Solves repeated failures between jobs tomorrow. |
| 2 | Parallel diverse builders per spec | Variant Doombots | Small change to the existing round model; gate picks the winner. |
| 3 | Comparative merge check | The Forge | Turns the binary gate into "better than base, or cheaper/faster". |

The heavy parts (Legion containers, Docker swarm, rented GPUs) stay out of the
default path and may return later as an optional self-improvement mode.

---

## Documents

| File | What it covers |
| :--- | :--- |
| [`01-swarm-anatomy.md`](01-swarm-anatomy.md) | How the swarm project actually works, from substrate to forge to board to results, with file references. |
| [`02-what-to-borrow.md`](02-what-to-borrow.md) | Gap analysis: what Latveria is missing, and what to adopt, adapt or avoid. |
| [`03-integration-plan.md`](03-integration-plan.md) | The phased plan (S0–S5) with deliverables, acceptance criteria, effort and risks. |
| [`04-architecture.md`](04-architecture.md) | Technical design of the shared board, variant builders, comparative forge and swarm campaigns. |
| [`05-multiverse-vocabulary.md`](05-multiverse-vocabulary.md) | Extended story vocabulary mapped to real mechanisms, plus naming cautions. |
| [`06-safety-and-guardrails.md`](06-safety-and-guardrails.md) | Trust boundaries, sandboxing, prompt-injection defense, budgets and human authority. |
| [`07-metrics-and-evaluation.md`](07-metrics-and-evaluation.md) | How we measure both delivery and self-improvement without fooling ourselves. |

**Reading order:** 01 → 02 → 03 for the plan; 04–07 for the details behind it.

---

## One-paragraph recommendation

Adopt the swarm's *epistemics* (shared memory, diverse attempts, comparative
evidence, held-out evaluation), not its *operations* (a separate Linux box,
Docker containers, GPU rent, fully emergent coordination). Latveria's
deterministic engine is an asset the swarm did not have; keep it. Add swarm
behavior *inside* the engine's boundaries, and keep the human as the ruler
who sets the mission, the budget and the final merge authority.
