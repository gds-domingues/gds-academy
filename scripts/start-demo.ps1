# Reabre a demonstracao ja instalada no Ubuntu do WSL.
$ErrorActionPreference = 'Stop'
Push-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
try {
    if (!(Test-Path -LiteralPath '.env') -or
        !(Select-String -LiteralPath '.env' -Pattern '^DEMO_MODE=true$' -Quiet)) {
        throw 'O ambiente atual nao esta configurado para demonstracao.'
    }
    & (Join-Path $PSScriptRoot 'ensure-images.ps1')
    wsl.exe -d Ubuntu -u root -- docker compose up -d --no-build --wait --wait-timeout 120
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao iniciar os servicos.' }
    python scripts/smoke.py
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao verificar a origem local.' }
    Write-Host 'GDS Academy em http://127.0.0.1:8080. Mantenha este terminal aberto para o WSL.'
    wsl.exe -d Ubuntu -u root -- docker compose wait proxy
} finally {
    Pop-Location
}
