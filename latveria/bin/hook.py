#!/usr/bin/env python3
"""Antigravity PreToolUse guard: deny edits to job state and protected engine files.

Defense-in-depth only: Antigravity ignores hooks that fail (non-zero exit), so
the deterministic orchestrator gate remains the authoritative enforcement.
This hook always exits 0 and prints {"decision": "deny", "reason": ...} or {}.

Reads the hook event JSON on stdin. Configured from hooks.json.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from _lib import ENGINE, REPO, load_config, state_root  # noqa: E402

PATH_KEYS = {"file_path", "path", "file", "files", "target", "uri", "directory", "dir", "cwd"}


def path_strings(value, key=""):
    """Only strings under path-like keys, so ordinary content can't trigger a deny."""
    if isinstance(value, str):
        if key.lower() in PATH_KEYS:
            yield value
    elif isinstance(value, dict):
        for child_key, child in value.items():
            yield from path_strings(child, child_key)
    elif isinstance(value, list):
        for item in value:
            yield from path_strings(item, key)


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, OSError):
        # Fail open: PreToolUse requires an explicit decision, and a broken
        # hook must never deadlock the pipeline.
        print('{"decision": "allow"}')
        return 0

    config = load_config()
    # The engine may have fallen back to PLUGIN_DATA/jobs; guard both locations.
    states = [state_root(config, create=False)]
    if os.environ.get("PLUGIN_DATA"):
        states.append(Path(os.environ["PLUGIN_DATA"]) / "jobs")
    state_keys = [Path(os.path.normcase(str(p.resolve()))) for p in states]
    targets = [
        ENGINE / "config.json",
        ENGINE / "checks.sh",
        ENGINE / "checks.ps1",
        ENGINE / "bin",
        ENGINE / "core",
        ENGINE / "adapters",
        REPO / "bench" / "tasks",
        REPO / "hooks.json",
    ]
    resolved = []
    for target in targets:
        try:
            resolved.append(Path(target).resolve())
        except OSError:
            continue

    base = event.get("cwd") or next(iter(event.get("workspacePaths") or []), None)
    base = base if isinstance(base, str) else None
    for text in path_strings(event):
        try:
            candidate = Path(text).expanduser()
            if not candidate.is_absolute() and base:
                candidate = Path(base).expanduser() / candidate
            path = candidate.resolve()
        except OSError:
            continue
        key = Path(os.path.normcase(str(path)))
        # Engine-owned state: job.json and the write-ahead event log only.
        # Agents legitimately write intake/spec/build/review/decision markdown
        # in the same folders, so guarding the whole state root would deadlock
        # the pipeline.
        if path.name in {"job.json", "events.jsonl"} and any(root in key.parents for root in state_keys):
            print(json.dumps({
                "decision": "deny",
                "reason": f"Latveria protects {path.name}. Change state through the engine, not an agent edit.",
            }))
            return 0
        for target in resolved:
            target_key = Path(os.path.normcase(str(target)))
            if key == target_key or target_key in key.parents:
                print(json.dumps({
                    "decision": "deny",
                    "reason": f"Latveria protects {target}. Change state through the engine, not an agent edit.",
                }))
                return 0
    print('{"decision": "allow"}')
    return 0


if __name__ == "__main__":
    sys.exit(main())
