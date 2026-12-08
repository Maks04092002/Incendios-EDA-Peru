param(
    [Parameter(Mandatory)][string]$Destino,
    [ValidatePattern('^[a-z_][a-z0-9_]{0,62}$')][string]$Base = 'rc4_local',
    [ValidatePattern('^[a-z_][a-z0-9_]{0,62}$')][string]$Esquema = 'producto_rc4'
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'PostGIS-Local.ps1')
$archivo = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destino)
if ((Test-Path -LiteralPath $archivo) -or !(Test-Path -LiteralPath (Split-Path $archivo) -PathType Container)) {
    throw 'El destino debe ser un archivo nuevo en un directorio existente.'
}
$contenedor = Get-ContenedorPostGIS
$nombre = [guid]::NewGuid().ToString('N')
$temporal = "/tmp/rc4-$nombre.dump"
$copia = "$archivo.$nombre.tmp"
try {
    Invoke-Docker exec $contenedor pg_dump -U rc4_owner -d $Base -Fc -n $Esquema -f $temporal
    Invoke-Docker cp "${contenedor}:$temporal" $copia
    [System.IO.File]::Move($copia, $archivo)
    Get-FileHash -LiteralPath $archivo -Algorithm SHA256
} finally {
    Invoke-Docker exec $contenedor rm -f -- $temporal
    if (Test-Path -LiteralPath $copia) { Remove-Item -LiteralPath $copia }
}
