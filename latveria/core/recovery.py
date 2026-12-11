"""Event-log replay and reconciliation for interrupted jobs (vision §5.8)."""

from __future__ import annotations

from .state import legal_transition

# Stages a replay may resume into (side effects are re-derived by `advance`).
RESUMABLE = frozenset({"spec", "build", "gate", "review", "approve", "merging"})


def expected_stage(events: list, initial: str = "intake") -> str:
    """Replay transition events to rebuild the stage the log says we reached."""
    stage = initial
    for event in events:
        if event.get("kind") == "transition" and event.get("to"):
            stage = event["to"]
    return stage


def pending_intent(events: list):
    """The last intent neither completed nor aborted, or None.

    A dangling intent means a transition started (and may have performed side
    effects) but never recorded its outcome. That is ambiguous by nature, so
    recovery escalates instead of guessing.
    """
    for event in reversed(events):
        kind = event.get("kind")
        if kind in ("transition", "transition_aborted"):
            return None
        if kind == "transition_intent":
            return event
    return None


def reconcile(job: dict, events: list, worktree_exists: bool) -> dict:
    """Compare the replayed stage with job.json and propose an action.

    Returns {expected, actual, action: none|advance|escalate, reason}.
    Fails safe: anything ambiguous escalates to a human.
    """
    expected = expected_stage(events)
    actual = job["stage"]
    result = {"expected": expected, "actual": actual, "action": "none", "reason": ""}
    intent = pending_intent(events)
    if intent:
        result.update(
            action="escalate",
            reason=(
                f"a transition {intent.get('from')} -> {intent.get('to')} was started but never finished; "
                "side effects may have happened"
            ),
        )
        return result
    if expected == actual:
        return result
    if legal_transition(actual, expected) and expected in RESUMABLE:
        if expected != "spec" and not worktree_exists:
            result.update(action="escalate", reason="the event log is ahead but the worktree is missing")
        else:
            result.update(action="advance", reason="the event log is ahead of job.json")
        return result
    result.update(action="escalate", reason="the event log and job.json disagree")
    return result
