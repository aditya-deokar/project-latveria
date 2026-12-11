"""The Latveria job state machine: stages, legal transitions, record schema."""

from __future__ import annotations

from .errors import Refused

STAGES = (
    "intake",
    "needs-info",
    "spec",
    "build",
    "gate",
    "review",
    "approve",
    "merging",
    "needs-human",
    "merged",
    "rejected",
)

TRANSITIONS = {
    "intake": frozenset({"needs-info", "rejected", "spec"}),
    "needs-info": frozenset({"intake", "rejected"}),
    "spec": frozenset({"build"}),
    "build": frozenset({"gate", "needs-human"}),
    "gate": frozenset({"review", "build", "needs-human"}),
    "review": frozenset({"approve", "build", "needs-human"}),
    "approve": frozenset({"merging", "needs-human"}),
    "merging": frozenset({"needs-human"}),
    "needs-human": frozenset({"build", "rejected"}),
}

TERMINAL = frozenset({"merged", "rejected"})
WAITING = frozenset({"needs-info", "needs-human"})

REQUIRED_FIELDS = {
    "id": str,
    "issue": int,
    "title": str,
    "branch": str,
    "worktree": str,
    "stage": str,
    "round": int,
    "round_limit": int,
    "reviews": dict,
    "started": str,
}


def is_terminal(stage: str) -> bool:
    return stage in TERMINAL


def is_waiting(stage: str) -> bool:
    return stage in WAITING


def is_running(stage: str) -> bool:
    return stage not in TERMINAL | WAITING


def legal_transition(old: str, new: str) -> bool:
    """A PR merged on GitHub can end any unfinished job; otherwise follow the table."""
    return new in TRANSITIONS.get(old, frozenset()) or (new == "merged" and old not in TERMINAL)


def validate_job(job: dict) -> None:
    if not isinstance(job, dict):
        raise Refused("job.json: not an object")
    for key, kind in REQUIRED_FIELDS.items():
        if key not in job or not isinstance(job[key], kind):
            raise Refused(f"job.json: {key} missing or wrong type")
    if job["stage"] not in set(TRANSITIONS) | TERMINAL:
        raise Refused(f"job.json: unknown stage {job['stage']!r}")
