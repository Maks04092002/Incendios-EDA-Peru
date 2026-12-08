$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot -Parent
$runtime = Join-Path $raiz '.runtime'
$codigo = Join-Path $raiz 'codigo/06-implementacion'
if (!(Test-Path -LiteralPath $codigo -PathType Container)) {
    $codigo = Join-Path $raiz '06-implementacion'
}
$frontend = Join-Path $codigo 'frontend'
$backend = Join-Path $codigo 'backend'
New-Item -ItemType Directory -Path $runtime -Force | Out-Null
$pythonExe = Join-Path $runtime 'venv/Scripts/python.exe'
if (!(Test-Path -LiteralPath $pythonExe)) {
    py -3.12 -m venv (Join-Path $runtime 'venv')
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}
& $pythonExe -m pip install --require-hashes --only-binary=:all: -r (Join-Path $backend 'requirements-lock.txt')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
Push-Location $frontend
try {
    npm ci
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    $env:VITE_API_URL='.'
    $env:VITE_METEO_PUBLICO='1'
    npm run build -- --outDir (Join-Path $runtime 'dist') --emptyOutDir
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }
