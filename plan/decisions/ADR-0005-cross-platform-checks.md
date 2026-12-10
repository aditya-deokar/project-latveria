# ADR-0005 — Cross-Platform Checks Execution

- **Status:** Accepted
- **Date:** 2026-12-10
- **Phase:** 05 (Runtime Engine, Config & Dashboard)
- **Deciders:** Project owner

## Context

The upstream engine assumed a POSIX environment: bash-only checks, `fcntl`
file locks, and `#!/usr/bin/env python3` shebangs. Project Latveria must run on
Windows, macOS and Linux (development is on Windows).

## Options

| Option | Pros | Cons |
| :--- | :--- | :--- |
| A. Keep bash-only checks | Simple, CI-friendly | Needs Git Bash on Windows; no PowerShell-native path |
| B. Configurable command string | One knob per repo | Shell quoting differs per platform |
| C. Configurable argv array | No shell, no quoting issues | Slightly more verbose config |

## Decision

Support **both B and C**, executed **without a shell**:

- `checks_argv` (array) wins when set — used by tests and Windows setups.
- otherwise `checks_command` (string, default `bash latveria/checks.sh`) is
  split with `shlex` (non-POSIX quoting on Windows).
- `latveria/checks.sh` (POSIX) and `latveria/checks.ps1` (Windows) are both
  shipped.
- Child Python processes are invoked with `sys.executable`.
- `JobLock` uses `msvcrt` on Windows and `fcntl` elsewhere.

## Consequences

- `gate.py` has no Claude hook path and no shell invocation.
- On Windows the default checks need Git Bash (or set `checks_argv`, e.g.
  `["powershell", "-NoProfile", "-File", "latveria/checks.ps1"]`).
- CI runs the checks on a three-OS matrix in Phase 10.
