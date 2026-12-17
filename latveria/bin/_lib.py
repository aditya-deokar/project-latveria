"""Shared helpers for the Latveria engine.

No third-party dependencies. Imported by job.py, gate.py and route.py, which
all live in latveria/bin/.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import NoReturn

# Make the `latveria` package importable (core lives in latveria/core).
_CODE_ROOT = Path(__file__).resolve().parents[2]
if str(_CODE_ROOT) not in sys.path:
    sys.path.insert(0, str(_CODE_ROOT))

from latveria.core.errors import Refused  # noqa: E402,F401  (re-exported for bin scripts)
from latveria.core.state import validate_job  # noqa: E402


def _repo() -> Path:
    override = os.environ.get("LATVERIA_REPO")
    if override:
        return Path(override).resolve()
    return Path(__file__).resolve().parents[2]


def _engine(repo: Path) -> Path:
    """Engine code: LATVERIA_ENGINE, else the project's copy, else this script's.

    Code and state are separate: a project without an engine still has its own
    `.latveria/jobs`, while the engine can run from the plugin or another repo
    (that is what `job.py init` copies from).
    """
    override = os.environ.get("LATVERIA_ENGINE")
    if override:
        return Path(override).resolve()
    local = repo / "latveria"
    if (local / "bin" / "job.py").exists():
        return local
    return Path(__file__).resolve().parents[1]


REPO = _repo()
ENGINE = _engine(REPO)
LOCK_TIMEOUT = float(os.environ.get("LATVERIA_LOCK_TIMEOUT", "300"))


def safe_name(value, what: str = "name") -> str:
    """One plain path component: no separators, no dot-dot, no drive/ADS colon."""
    text = str(value)
    if not text or text in (".", "..") or any(ch in text for ch in ("/", "\\", ":", "\0")):
        raise Refused(f"invalid {what}: {value!r}")
    return text


def lock_handle(handle, timeout: float | None = None) -> None:
    """Exclusive lock with a bounded wait (msvcrt on Windows, flock elsewhere)."""
    timeout = LOCK_TIMEOUT if timeout is None else float(timeout)
    deadline = time.monotonic() + timeout
    while True:
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)  # type: ignore[attr-defined]
            return
        except OSError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.2)


def unlock_handle(handle) -> None:
    if os.name == "nt":
        import msvcrt

        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)  # type: ignore[attr-defined]


def retry_call(fn, attempts: int = 1, backoff: float = 0.0):
    """Call fn(), retrying up to `attempts` times with backoff; re-raise the last error."""
    attempts = max(1, int(attempts))
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except Exception:
            if attempt >= attempts:
                raise
            if backoff:
                time.sleep(float(backoff))


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_config() -> dict:
    # utf-8-sig tolerates a BOM (common when edited on Windows) and plain UTF-8.
    return json.loads((ENGINE / "config.json").read_text(encoding="utf-8-sig"))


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


def run_captured(cmd, cwd=None, timeout=None, env=None):
    """Run a command, killing the whole process tree when the timeout expires.

    Returns (returncode, combined output, seconds, timed_out). A timed-out run
    has returncode 124. The tree kill matters: a check that spawns helpers can
    otherwise keep the pipes open and hang the caller after the timeout.
    """
    start = time.monotonic()
    kwargs = {}
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    proc = subprocess.Popen(
        [str(c) for c in cmd],
        cwd=str(cwd or REPO),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        **kwargs,
    )
    try:
        out, err = proc.communicate(timeout=timeout)
        return proc.returncode, (out or "") + (err or ""), round(time.monotonic() - start, 3), False
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
        else:
            import signal

            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except OSError:
                proc.kill()
        out, err = proc.communicate()
        note = f"\n[latveria] timed out after {timeout}s and was killed\n"
        return 124, (out or "") + (err or "") + note, round(time.monotonic() - start, 3), True


def git(*args, cwd=None, check=True):
    return run(["git", *args], cwd=cwd, check=check)


def read_job(path: Path) -> dict:
    """Read and validate one job.json; a bad record is a one-line refusal, never a traceback."""
    try:
        job = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as e:
        raise Refused(f"cannot read {path}: {e}") from e
    except ValueError as e:
        raise Refused(f"{path} is not valid JSON: {e}") from e
    validate_job(job)
    return job


def require(cond, msg):
    if not cond:
        raise Refused(msg)


def die(prefix: str, msg: str) -> NoReturn:
    print(f"{prefix}: {msg}", file=sys.stderr)
    sys.exit(1)


def state_root(config: dict, create: bool = True) -> Path:
    """Where runtime job state lives (ADR-0002).

    Order: explicit override -> repo-local `.latveria/jobs` -> `PLUGIN_DATA/jobs`
    fallback when the repo location is not writable (read-only plugin installs).
    With create=False it only resolves the path (read-only commands).

    With create=True it probes writability by writing and deleting
    `.write-probe` once per process. That is deliberate: a read-only plugin
    install must fall back to `PLUGIN_DATA` before the first state write, and
    the probe is the only reliable cross-platform check of that.
    """
    configured = os.environ.get("LATVERIA_STATE_ROOT") or config.get("state_root")
    candidate = Path(configured) if configured else REPO / ".latveria" / "jobs"
    if not create:
        return candidate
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


def data_root(config: dict, state: Path | None = None) -> Path:
    """Where shared Latveria data lives: the board, swarm campaigns, reports.

    Jobs live in the state root (ADR-0002), by default `<repo>/.latveria/jobs/`.
    Shared data lives beside them in `<repo>/.latveria/`. An explicit
    LATVERIA_DATA_ROOT or config.json `data_root` wins; when the state root is
    not a `jobs` directory (an override), it is the data root itself.
    """
    configured = os.environ.get("LATVERIA_DATA_ROOT") or config.get("data_root")
    if configured:
        return Path(configured)
    resolved = Path(state) if state is not None else state_root(config)
    return resolved.parent if resolved.name == "jobs" else resolved


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def atomic_write_json(path: Path, data) -> None:
    atomic_write(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


class JobLock:
    """Cross-platform exclusive file lock with a bounded wait."""

    def __init__(self, path: Path, timeout: float | None = None):
        self.path = path
        self.timeout = timeout
        self.fh = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self.path, "a+", encoding="utf-8")
        try:
            lock_handle(handle, self.timeout)
        except OSError:
            handle.close()
            raise
        self.fh = handle
        return self

    def __exit__(self, *exc):
        if not self.fh:
            return False
        unlock_handle(self.fh)
        self.fh.close()
        self.fh = None
        return False


def has_remote() -> bool:
    remote = git("remote", check=False)
    return "origin" in (remote.stdout or "")


_SECRET_NAME = re.compile(r"(^|_)(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH)(_|$)", re.I)


def looks_secret(name: str) -> bool:
    """True for credential-shaped environment names (GH_TOKEN, AWS_SECRET_ACCESS_KEY, ...)."""
    return bool(_SECRET_NAME.search(str(name)))


def scrubbed_env(allow=()):
    """The caller's environment minus credential-shaped names, unless explicitly allowed."""
    allowed = {str(name).upper() for name in allow}
    return {
        name: value
        for name, value in os.environ.items()
        if not looks_secret(name) or name.upper() in allowed
    }


def base_ref(config: dict) -> str:
    """`origin/<base>` when a remote exists, else the local base branch."""
    base = config["base_branch"]
    return f"origin/{base}" if has_remote() else base
