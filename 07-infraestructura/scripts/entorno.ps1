# Cargar con dot-source si se necesitan variables en la terminal actual.
$archivo = Join-Path (Split-Path $PSScriptRoot -Parent) '.env.local'
if (!(Test-Path $archivo)) { throw 'Ejecuta scripts/preparar.ps1 primero.' }
$permitidas = @('DATABASE_URL','RABBITMQ_PASSWORD','REDIS_PASSWORD','JWT_SECRET','RABBITMQ_PORT','RABBITMQ_UI_PORT','REDIS_PORT','CACHE_TTL_SECONDS')
foreach ($linea in Get-Content $archivo) {
    if ($linea -match '^([A-Z_]+)=(.*)$' -and
        ($permitidas -contains $Matches[1] -or $Matches[1] -eq 'NASA_FIRMS_MAP_KEY')) {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
foreach ($nombre in $permitidas) {
    if ([string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable($nombre,'Process'))) { throw "Falta $nombre en la configuración local." }
}
$env:BROKER_MODE = 'rabbitmq'
$env:DB_SCHEMA = 'incendios'
$env:DB_AUTO_MIGRATE = '1'
$env:RABBITMQ_URL = "amqp://incendios:$($env:RABBITMQ_PASSWORD)@127.0.0.1:$($env:RABBITMQ_PORT)/%2F"
$env:REDIS_URL = "redis://:$($env:REDIS_PASSWORD)@127.0.0.1:$($env:REDIS_PORT)/0"
