"""Shared helpers for the Latveria engine.

No third-party dependencies. Imported by job.py, gate.py and route.py, which
all live in latveria/bin/.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Make the `latveria` package importable (core lives in latveria/core).
_CODE_ROOT = Path(__file__).resolve().parents[2]
if str(_CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(_CODE_ROOT))

from latveria.core.errors import Refused  # noqa: E402,F401  (re-exported for bin scripts)


def _repo() -> Path:
    override = os.environ.get("LATVERIA_REPO")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[2]


REPO = _repo()
ENGINE = REPO / "latveria"


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config() -> dict:
    return json.loads((ENGINE / "config.json").read_text(encoding="utf-8"))


def run(cmd, cwd=None, check=True, env=None):
    res = subprocess.run(
        [str(c) for c in cmd],
        cwd=str(cwd or REPO),
        capture_output=True,
        text=True,
        env=env,
    )
    if check and res.returncode != 0:
        detail = (res.stderr or res.stdout).strip()
        raise Refused(f"`{' '.join(str(c) for c in cmd)}` failed: {detail}")
    return res


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check)


def require(cond, msg):
    if not cond:
        raise Refused(msg)


def die(prefix: str, msg: str):
    print(f"{prefix}: {msg}", file=sys.stderr)
    sys.exit(1)


def state_root(config: dict) -> Path:
    """Where runtime job state lives (ADR-0002).

    Order: explicit override -> repo-local `.latveria/jobs` -> `PLUGIN_DATA/jobs`
    fallback when the repo location is not writable (read-only plugin installs).
    """
    configured = os.environ.get("LATVERIA_STATE_ROOT") or config.get("state_root")
    candidate = Path(configured) if configured else REPO / ".latveria" / "jobs"
    try:
        candidate.mkdir(parents=True, exist_ok=True)
        probe = candidate / ".write-probe"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return candidate
    except OSError:
        fallback = os.environ.get("PLUGIN_DATA")
        if fallback:
            alt = Path(fallback) / "jobs"
            alt.mkdir(parents=True, exist_ok=True)
            return alt
        raise


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def atomic_write_json(path: Path, data) -> None:
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


class JobLock:
    """Cross-platform exclusive file lock (msvcrt on Windows, fcntl elsewhere)."""

    def __init__(self, path: Path):
        self.path = path
        self.fh = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, "a+", encoding="utf-8")
        if os.name == "nt":
            import msvcrt

            self.fh.seek(0)
            msvcrt.locking(self.fh.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if not self.fh:
            return False
        if os.name == "nt":
            import msvcrt

            self.fh.seek(0)
            msvcrt.locking(self.fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
        self.fh.close()
        self.fh = None
        return False


def has_remote() -> bool:
    remote = git("remote", check=False)
    return "origin" in (remote.stdout or "")


def base_ref(config: dict) -> str:
    """`origin/<base>` when a remote exists, else the local base branch."""
    base = config["base_branch"]
    return f"origin/{base}" if has_remote() else base
