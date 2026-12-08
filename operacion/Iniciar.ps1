$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot -Parent
$pythonExe = Join-Path $raiz '.runtime/venv/Scripts/python.exe'
& $pythonExe (Join-Path $PSScriptRoot 'supervisor-local.py')
exit $LASTEXITCODE
