"""Policy: protected paths, risk routing, model tiers and checks resolution.

Pure and config-driven: functions take the parsed config (and environment
facts) as arguments, so the core stays free of globals and secrets.
"""

from __future__ import annotations

import fnmatch
import shlex

from .errors import Refused

MODEL_TIERS = ("pro", "flash", "inherit", "flash_lite")


def is_model_tier(value: str) -> bool:
    return value in MODEL_TIERS


def route_reviewers(config: dict, risk: str, surfaces: list[str]) -> dict:
    """Merge the risk-level inspectors with every affected surface's inspectors."""
    table = (config.get("routing") or {}).get(risk)
    if table is None:
        raise Refused(f"risk {risk!r} isn't in config.json routing ({', '.join(config.get('routing') or {})})")
    reviewers = dict(table)
    for surface in surfaces:
        extra = (config.get("surface_reviewers") or {}).get(surface)
        if extra is None:
            raise Refused(
                f"surface {surface!r} isn't in config.json surface_reviewers "
                f"({', '.join(config.get('surface_reviewers') or {})})"
            )
        reviewers.update(extra)
    return reviewers


def protected_changes(diff_text: str, patterns: list[str]) -> list[str]:
    """Existing files under protected patterns that a branch modified or deleted.

    `diff_text` is `git diff --name-status <base>...HEAD`. New files are allowed;
    `*` in a pattern also matches `/` (fnmatch semantics on the whole path).
    """
    hits = []
    for line in diff_text.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status, paths = parts[0], parts[1:]
        if status.startswith("A"):
            continue
        old = paths[0]  # for renames and copies, the original path
        if any(fnmatch.fnmatch(old, pattern) for pattern in patterns):
            hits.append(f"{status[0]} {old}")
    return hits


def checks_argv(config: dict, override: str | None = None, posix: bool = True) -> list:
    """Resolve the checks command: explicit argv wins over a command string."""
    if override:
        return shlex.split(override, posix=posix)
    if config.get("checks_argv"):
        return [str(a) for a in config["checks_argv"]]
    command = config.get("checks_command") or "bash latveria/checks.sh"
    return shlex.split(command, posix=posix)
