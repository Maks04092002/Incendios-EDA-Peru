function Invoke-Docker {
    & docker @args
    if ($LASTEXITCODE -ne 0) { throw "Docker terminó con código $LASTEXITCODE." }
}

function Get-ContenedorPostGIS {
    $material = Join-Path (Split-Path $PSScriptRoot -Parent) '.runtime/infra.env'
    if (!(Test-Path -LiteralPath $material -PathType Leaf)) { throw 'Arranque primero el perfil local.' }
    $compose = Join-Path $PSScriptRoot 'compose.local.yml'
    $id = Invoke-Docker compose -f $compose --env-file $material ps -q postgres
    if ($id -notmatch '^[a-f0-9]{12,64}$') { throw 'PostGIS del perfil local no está disponible.' }
    return $id
}
