#!/usr/bin/env bash
# Project Latveria's checks. Runs in the current checkout: the gate runs it
# inside a job worktree, and CI runs it on the repository itself.
# Keep it fast, deterministic and non-interactive: no watch modes, no prompts,
# nothing that rewrites files.
set -euo pipefail

if command -v python >/dev/null 2>&1; then
  PY=python
else
  PY=python3
fi

# Manifests must stay valid JSON.
"$PY" -m json.tool plugin.json > /dev/null
"$PY" -m json.tool latveria/config.json > /dev/null

# Engine scripts must compile.
"$PY" -m compileall -q latveria/bin latveria/core latveria/adapters

# Engine tests (created in Phase 05).
if [ -d latveria/tests ]; then
  "$PY" -m unittest discover -s latveria/tests -p "test_*.py"
fi
