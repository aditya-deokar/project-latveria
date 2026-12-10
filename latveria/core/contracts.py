"""Stable contracts between the Latveria core and surface adapters (vision §9).

Adapters implement these protocols; the core depends only on them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class AgentInvocation:
    """A request to run one Doombot on a surface."""

    agent: str
    prompt: str
    model: str | None = None
    port: int | None = None


@dataclass(frozen=True)
class ToolSpec:
    """A surface tool exposed to agents."""

    name: str
    description: str
    input_schema: dict


@dataclass
class JobFacts:
    """Everything the state machine may need to judge one transition."""

    intake_decision: str | None = None
    intake_risk: str | None = None
    intake_surfaces: tuple[str, ...] = ()
    routed_agents: dict | None = None
    gate_verdict: str | None = None
    gate_commit: str | None = None
    head_commit: str | None = None
    reviews: dict = field(default_factory=dict)
    build_status: str | None = None
    worktree_clean: bool = False
    commits_ahead: int = 0
    branch_pushed: bool = True
    pr_number: int | None = None
    pr_state: str | None = None
    decision_line: str | None = None
    feedback_is_newer: bool = False


@runtime_checkable
class Surface(Protocol):
    """A host environment Latveria can run in."""

    name: str
    spawn_tool: str
    message_tool: str
    read_tool: str
    browser_tool: str | None
    permission_model: str
    model_tiers: tuple[str, ...]


@runtime_checkable
class StateStore(Protocol):
    """The only writer of job state."""

    def load(self, job_id: str) -> dict: ...

    def save(self, job: dict) -> None: ...

    def ids(self) -> list[str]: ...


@runtime_checkable
class ArtifactStore(Protocol):
    """Evidence on disk: job folders, round verdicts and the event log."""

    def job_dir(self, job_id: str) -> Path: ...

    def round_dir(self, job_id: str, round_no: int) -> Path: ...

    def append_event(self, job_id: str, event: dict) -> None: ...

    def events(self, job_id: str) -> list[dict]: ...


@runtime_checkable
class ExecutionEnvironment(Protocol):
    """A surface that can spawn and continue Doombots."""

    @property
    def surface(self) -> Surface: ...

    def spawn_agent(self, invocation: AgentInvocation) -> Any: ...

    def deliver_message(self, handle: Any, text: str) -> None: ...


@runtime_checkable
class AgentRuntime(Protocol):
    """Model selection for surface-neutral tiers."""

    def model_for(self, tier: str) -> str | None: ...


@runtime_checkable
class PolicyEngine(Protocol):
    """Protected paths, risk routing and escalation rules."""

    def protected_changes(self, diff_text: str) -> list[str]: ...

    def route_reviewers(self, risk: str, surfaces: list[str]) -> dict[str, str]: ...


@runtime_checkable
class ContextProvider(Protocol):
    """Bounded project context for agents (vision §5.8)."""

    def context_for(self, job: dict, max_chars: int = 8000) -> str: ...
