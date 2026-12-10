"""Headless CLI surface plus an in-memory environment for contract tests."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..core.contracts import AgentInvocation
from .base import SurfaceSpec

SURFACE = SurfaceSpec(
    name="cli",
    spawn_tool="subprocess",
    message_tool="stdin",
    read_tool="read_file",
    browser_tool=None,
    permission_model="none (headless)",
)


@dataclass
class FakeEnvironment:
    """ExecutionEnvironment that records calls instead of running agents."""

    surface: SurfaceSpec = SURFACE
    calls: list = field(default_factory=list)

    def spawn_agent(self, invocation: AgentInvocation):
        handle = {"agent": invocation.agent, "messages": []}
        self.calls.append(("spawn", invocation))
        return handle

    def deliver_message(self, handle: dict, text: str) -> None:
        handle["messages"].append(text)
        self.calls.append(("message", handle["agent"], text))
