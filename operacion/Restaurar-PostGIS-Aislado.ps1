param(
    [Parameter(Mandatory)][string]$Origen,
    [Parameter(Mandatory)][ValidatePattern('^rc4_restore_[a-z0-9_]{1,50}$')][string]$NuevaBase,
    [ValidatePattern('^[a-z_][a-z0-9_]{0,62}$')][string]$Esquema = 'producto_rc4'
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'PostGIS-Local.ps1')
$archivo = Get-Item -LiteralPath $Origen
if ($archivo.PSIsContainer) { throw 'Indique un archivo de respaldo generado por pg_dump.' }
$contenedor = Get-ContenedorPostGIS
$temporal = "/tmp/rc4-$([guid]::NewGuid().ToString('N')).dump"
try {
    Invoke-Docker cp $archivo.FullName "${contenedor}:$temporal"
    Invoke-Docker exec $contenedor pg_restore --list $temporal | Out-Null
    Invoke-Docker exec $contenedor createdb -U rc4_owner $NuevaBase
    Invoke-Docker exec $contenedor psql -X -v ON_ERROR_STOP=1 -U rc4_owner -d $NuevaBase -c 'CREATE EXTENSION IF NOT EXISTS postgis;'
    Invoke-Docker exec $contenedor pg_restore --single-transaction --exit-on-error --no-owner --no-privileges -U rc4_owner -d $NuevaBase $temporal
    $total = Invoke-Docker exec $contenedor psql -X -v ON_ERROR_STOP=1 -U rc4_owner -d $NuevaBase -Atc "SELECT count(*) FROM pg_tables WHERE schemaname='$Esquema';"
    if ([int]$total -le 0) { throw 'La base de destino no contiene tablas en el esquema esperado.' }
    Write-Output "Restauración verificada en $NuevaBase ($total tablas)."
} finally {
    Invoke-Docker exec $contenedor rm -f -- $temporal
}
