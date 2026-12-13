# Rebuild the flying-wing model and print its viewer link.
# Usage: pwsh -File drone-low-rcs\cad\build.ps1
param([string]$Model = "drone-low-rcs\cad\flying_wing.py")

$ErrorActionPreference = "Stop"
# The venvs and the CAD cache live at the project root, two levels up.
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

$env:PATH = "$root\.venv\Scripts;$env:PATH"
$env:CAD_ENGINE_DIR = "$root\tmp\cad\engine"
$env:CAD_STATE_DIR = "$root\tmp\cad\state"
$env:CAD_CACHE_DIR = "$root\tmp\cad\cache"
$env:CAD_UPDATE_CHECK = "0"

& "$root\.cad-venv\Scripts\cad.exe" server start
& "$root\.cad-venv\Scripts\cad.exe" run $Model
