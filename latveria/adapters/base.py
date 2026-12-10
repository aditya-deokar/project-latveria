"""What differs between surfaces, and nothing else."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class SurfaceSpec:
    """A surface's capabilities. Implements core.contracts.Surface structurally."""

    name: str
    spawn_tool: str
    message_tool: str
    read_tool: str
    browser_tool: str | None
    permission_model: str
    model_tiers: tuple = ("pro", "flash", "inherit", "flash_lite")
