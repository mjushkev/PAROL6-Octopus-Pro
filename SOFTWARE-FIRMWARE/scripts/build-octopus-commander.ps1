[CmdletBinding()]
param([string]$Python = "")

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$project = Join-Path $repoRoot "firmware\octopus_h723_commander"
$workspaceRoot = Split-Path -Parent $repoRoot
if (-not $Python) { $Python = $env:PAROL6_BUILD_PYTHON }
if (-not $Python) {
    $buildPython = Join-Path $workspaceRoot ".venv-build\Scripts\python.exe"
    if (Test-Path -LiteralPath $buildPython) { $Python = $buildPython }
}
if (-not $Python) {
    $command = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($command -and $command.Source -notlike "*WindowsApps*") { $Python = $command.Source }
}
if (-not $Python) { throw "Pass -Python with an interpreter containing platformio and pyelftools. See docs/SETUP.md." }
$elf = Join-Path $project ".pio\build\octopus_h723_commander\firmware.elf"
$binary = Join-Path $project ".pio\build\octopus_h723_commander\firmware.bin"
$release = Join-Path $repoRoot "dist\commander-1.0.0-rc25-upstream80"

if (-not $env:PLATFORMIO_CORE_DIR) { $env:PLATFORMIO_CORE_DIR = Join-Path $env:USERPROFILE ".platformio" }
& $Python -c "import platformio; from elftools.elf.elffile import ELFFile"
if ($LASTEXITCODE -ne 0) { throw "Install platformio and pyelftools into -Python's environment; see docs/SETUP.md." }
& $Python -m platformio run --project-dir $project --jobs 1
if ($LASTEXITCODE -ne 0) { throw "Commander firmware compile/verification failed" }

New-Item -ItemType Directory -Path $release -Force | Out-Null
& $Python (Join-Path $project "make_firmware_bin.py") `
    --elf $elf `
    --binary $binary `
    --output (Join-Path $release "firmware.bin") `
    --manifest (Join-Path $release "firmware-manifest.json")
if ($LASTEXITCODE -ne 0) { throw "Commander firmware packaging failed" }

Write-Host "Commander RC image created in $release"
Write-Host "Do not flash until USB logic-only and HIL validation are complete."
