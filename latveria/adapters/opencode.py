"""OpenCode surface: TypeScript server plugin, permission rules, engine tools."""

from .base import SurfaceSpec

SURFACE = SurfaceSpec(
    name="opencode",
    spawn_tool="subagent",
    message_tool="subagent",
    read_tool="read",
    browser_tool="browser",
    permission_model="permission-rules",
)
