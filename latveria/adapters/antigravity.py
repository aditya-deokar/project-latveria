"""Antigravity surface: declarative plugin bundle, subagent tools, fail-open hooks."""

from .base import SurfaceSpec

SURFACE = SurfaceSpec(
    name="antigravity",
    spawn_tool="invoke_subagent",
    message_tool="send_message",
    read_tool="read_file",
    browser_tool="browser",
    permission_model="tool-allowlist + fail-open hooks",
)
