# Project Latveria's checks (Windows / PowerShell).
# Runs in the current checkout: the gate runs it inside a job worktree.
$ErrorActionPreference = "Stop"

Get-Content plugin.json -Raw | ConvertFrom-Json | Out-Null
Get-Content latveria/config.json -Raw | ConvertFrom-Json | Out-Null

python -m compileall -q latveria/bin latveria/core latveria/adapters
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Test-Path latveria/tests) {
    python -m unittest discover -s latveria/tests -p "test_*.py"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
