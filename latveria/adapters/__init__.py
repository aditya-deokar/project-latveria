"""Surface registry and detection.

The calling surface is explicit (`--surface`, `LATVERIA_SURFACE`), never
inferred from tool names.
"""

from __future__ import annotations

import os

from . import antigravity, cli, opencode

SURFACES = {
    "antigravity": antigravity.SURFACE,
    "opencode": opencode.SURFACE,
    "cli": cli.SURFACE,
}


def detect_surface(name: str | None = None):
    key = (name or os.environ.get("LATVERIA_SURFACE") or "cli").lower()
    return SURFACES.get(key, cli.SURFACE)
