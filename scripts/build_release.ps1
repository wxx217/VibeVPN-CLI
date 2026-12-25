# Build VibeVPN wheel + sdist into .\dist
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

python -m pip install -U build twine | Out-Null
Remove-Item -Recurse -Force dist, build, vibevpn.egg-info -ErrorAction SilentlyContinue
python -m build
python -m twine check dist/*
Get-ChildItem dist
