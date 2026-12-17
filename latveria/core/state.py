"""The Latveria job state machine: stages, legal transitions, record schema."""

from __future__ import annotations

from datetime import datetime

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


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_timestamp(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _validate_agent(value, where: str) -> None:
    """agents.current / agents.last: who runs a stage, and since when."""
    if value is None:
        return
    if not isinstance(value, dict):
        raise Refused(f"job.json: {where} is not an object")
    for key in ("stage", "session"):
        if not isinstance(value.get(key), str) or not value[key]:
            raise Refused(f"job.json: {where}.{key} is missing or not a string")
    if value["stage"] not in set(TRANSITIONS) | TERMINAL:
        raise Refused(f"job.json: {where}.stage is unknown")
    for key in ("name", "url", "reason"):
        if value.get(key) is not None and not isinstance(value[key], str):
            raise Refused(f"job.json: {where}.{key} is not a string")
    for key in ("started", "ended"):
        if value.get(key) is not None and not _is_timestamp(value[key]):
            raise Refused(f"job.json: {where}.{key} is not an ISO timestamp")


def validate_job(job: dict) -> None:
    if not isinstance(job, dict):
        raise Refused("job.json: not an object")
    for key, kind in REQUIRED_FIELDS.items():
        if key not in job or not isinstance(job[key], kind):
            raise Refused(f"job.json: {key} missing or wrong type")
    if job["stage"] not in set(TRANSITIONS) | TERMINAL:
        raise Refused(f"job.json: unknown stage {job['stage']!r}")
    if job["round"] < 0 or job["round_limit"] < 1:
        raise Refused("job.json: round out of range")
    if not _is_timestamp(job["started"]):
        raise Refused("job.json: started is not an ISO timestamp")
    if job.get("ended") is not None and not _is_timestamp(job["ended"]):
        raise Refused("job.json: ended is not an ISO timestamp")
    if job.get("stage_since") is not None and not _is_timestamp(job["stage_since"]):
        raise Refused("job.json: stage_since is not an ISO timestamp")
    pr = job.get("pr")
    if pr is not None and (not isinstance(pr, int) or isinstance(pr, bool)):
        raise Refused("job.json: pr is not an integer")
    if "cost_usd" in job and not _is_number(job["cost_usd"]):
        raise Refused("job.json: cost_usd is not a number")
    if job.get("intake") is not None and not isinstance(job["intake"], dict):
        raise Refused("job.json: intake is not an object")
    if job.get("gate") is not None and not isinstance(job["gate"], str):
        raise Refused("job.json: gate is not a string")
    if "schema" in job:
        if not isinstance(job["schema"], int) or isinstance(job["schema"], bool):
            raise Refused("job.json: schema is not an integer")
        if job["schema"] != 1:
            raise Refused(f"job.json: unsupported schema {job['schema']!r} (this engine writes 1)")
    agents = job.get("agents")
    if agents is not None:
        if not isinstance(agents, dict):
            raise Refused("job.json: agents is not an object")
        reviewers = agents.get("reviewers")
        if reviewers is not None:
            as_list = isinstance(reviewers, list) and all(isinstance(r, str) for r in reviewers)
            as_map = isinstance(reviewers, dict) and all(
                isinstance(k, str) and isinstance(v, str) for k, v in reviewers.items()
            )
            if not (as_list or as_map):
                raise Refused("job.json: agents.reviewers is not a list of names or a mapping of names to tiers")
        for key in ("current", "last"):
            _validate_agent(agents.get(key), f"agents.{key}")
