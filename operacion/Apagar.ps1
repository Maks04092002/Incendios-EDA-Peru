$ErrorActionPreference = 'Stop'
$runtime = Join-Path (Split-Path $PSScriptRoot -Parent) '.runtime'
$activo = Join-Path $runtime 'activo'
if (!(Test-Path -LiteralPath $activo)) { return }
New-Item -ItemType File -Path (Join-Path $runtime 'detener') -Force | Out-Null
for ($i=0; $i -lt 25; $i++) {
    if (!(Test-Path -LiteralPath $activo)) { return }
    Start-Sleep -Seconds 2
}
throw 'El supervisor continúa activo. Consulte su consola y los registros en .runtime.'
