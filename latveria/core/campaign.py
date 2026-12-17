"""Swarm campaign state: stages, legal transitions and record validation (S4).

A campaign is a bounded self-improvement search. It owns its own state file
(campaign.json) exactly like a job owns job.json: one writer, a validated
shape, and a small state machine. Individual candidates are ordinary
Latveria jobs.
"""

from __future__ import annotations

from .errors import Refused

STAGES = ("running", "paused", "stopped", "done")

TRANSITIONS = {
    "running": frozenset({"paused", "stopped", "done"}),
    "paused": frozenset({"running", "stopped"}),
    "stopped": frozenset(),
    "done": frozenset(),
}

TERMINAL = frozenset({"stopped", "done"})

CANDIDATE_STATUSES = ("open", "forged", "merged", "refused", "pruned", "abandoned")

REQUIRED_FIELDS: dict[str, type | tuple[type, ...]] = {
    "id": str,
    "mission": str,
    "status": str,
    "round": int,
    "max_rounds": int,
    "budget_usd": (int, float),
    "spent_usd": (int, float),
    "lanes": list,
    "candidates": list,
    "started": str,
}


def legal_transition(old: str, new: str) -> bool:
    return new in TRANSITIONS.get(old, frozenset())


def validate_campaign(campaign: dict) -> None:
    if not isinstance(campaign, dict):
        raise Refused("campaign.json: not an object")
    for key, kind in REQUIRED_FIELDS.items():
        if key not in campaign or not isinstance(campaign[key], kind):
            raise Refused(f"campaign.json: {key} missing or wrong type")
    if campaign["status"] not in STAGES:
        raise Refused(f"campaign.json: unknown status {campaign['status']!r}")
    if campaign["round"] < 0 or campaign["max_rounds"] < 1:
        raise Refused("campaign.json: round out of range")
    for candidate in campaign["candidates"]:
        if not isinstance(candidate, dict):
            raise Refused("campaign.json: a candidate is not an object")
        for key in ("id", "lane", "job", "status"):
            if key not in candidate:
                raise Refused(f"campaign.json: candidate {candidate.get('id', '?')} has no {key}")
        if candidate["status"] not in CANDIDATE_STATUSES:
            raise Refused(f"campaign.json: candidate {candidate['id']} has unknown status {candidate['status']!r}")
    if "max_candidates" in campaign and (
        not isinstance(campaign["max_candidates"], int)
        or isinstance(campaign["max_candidates"], bool)
        or campaign["max_candidates"] < 1
    ):
        raise Refused("campaign.json: max_candidates out of range")
    if "max_wall_clock_h" in campaign and (
        not isinstance(campaign["max_wall_clock_h"], (int, float))
        or isinstance(campaign["max_wall_clock_h"], bool)
        or campaign["max_wall_clock_h"] <= 0
    ):
        raise Refused("campaign.json: max_wall_clock_h out of range")
    if "schema" in campaign and campaign["schema"] != 1:
        raise Refused(f"campaign.json: unsupported schema {campaign['schema']!r} (this engine writes 1)")
