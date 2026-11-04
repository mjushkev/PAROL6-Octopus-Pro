[CmdletBinding()]
param(
    [string]$Python = "",
    [string]$NativeCxx = $env:PAROL6_NATIVE_CXX
)
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $Python) { $Python = Join-Path $env:USERPROFILE ".cache\parol6-waldo\.venv\Scripts\python.exe" }
if (-not (Test-Path -LiteralPath $Python)) { throw "Pass -Python or install Commander first; see docs/SETUP.md." }
# Child-process environment only. Tests do not connect to COM4 or run programs.
$env:PAROL6_FAKE_SERIAL = "1"
$env:PAROL6_COLLISION_CHECK = "0"
$env:PAROL6_ALLOW_NO_COLLISION = "1"
if ($NativeCxx) { $env:PAROL6_NATIVE_CXX = $NativeCxx }
Push-Location $repoRoot
try {
    & $Python "SOFTWARE-FIRMWARE/tools/run_commander_checks.py"
    if ($LASTEXITCODE -ne 0) { throw "Commander offline checks failed." }
} finally { Pop-Location }
