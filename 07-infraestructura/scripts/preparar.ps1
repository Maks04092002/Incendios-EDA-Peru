$ErrorActionPreference = 'Stop'
$archivo = Join-Path (Split-Path $PSScriptRoot -Parent) '.env.local'
if (Test-Path $archivo) { Write-Host 'Ya existe .env.local. Conservando credenciales y configuración.'; return }
function Nuevo-Secreto {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return [BitConverter]::ToString($bytes).Replace('-', '').ToLowerInvariant()
}
$clave = Read-Host 'Contraseña actual de PostgreSQL (no se muestra)' -AsSecureString
$texto = [System.Net.NetworkCredential]::new('', $clave).Password
if ([string]::IsNullOrWhiteSpace($texto)) { throw 'La contraseña no puede estar vacía.' }
$codificada = [Uri]::EscapeDataString($texto)
$lineas = @(
    "DATABASE_URL=postgresql://incendios:${codificada}@127.0.0.1:5434/incendios"
    "RABBITMQ_PASSWORD=$(Nuevo-Secreto)"
    "REDIS_PASSWORD=$(Nuevo-Secreto)"
    "JWT_SECRET=$(Nuevo-Secreto)"
    'RABBITMQ_PORT=5673'
    'RABBITMQ_UI_PORT=15673'
    'REDIS_PORT=6380'
    'CACHE_TTL_SECONDS=15'
)
[IO.File]::WriteAllLines($archivo, [string[]]$lineas, [Text.UTF8Encoding]::new($false))
Write-Host 'Configuración local creada. No publiques .env.local ni compartas su contenido.'
