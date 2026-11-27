param(
    [Parameter(Mandatory=$true)][ValidateSet('api','persistencia','procesamiento','alertas')][string]$Rol,
    [switch]$SinCache
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'entorno.ps1')
if ($SinCache) { Remove-Item Env:REDIS_URL -ErrorAction SilentlyContinue }
$raiz = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$backend = Join-Path $raiz '06-implementacion/backend'
Set-Location $backend
$python = Join-Path $backend '.venv/Scripts/python.exe'
if (!(Test-Path $python)) { throw 'No se encontró el entorno virtual del apartado 06.' }
if ($Rol -eq 'api') { & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 }
else { & $python -m app.worker $Rol }
exit $LASTEXITCODE
