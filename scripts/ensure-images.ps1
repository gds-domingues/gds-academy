# Executado somente ao abrir uma instalacao local pelo PowerShell.
$ErrorActionPreference = 'Stop'
$version = (Get-Content -Raw -LiteralPath 'apps/web/package.json' | ConvertFrom-Json).version
foreach ($image in @('gds-academy-web:local', 'gds-academy-api:local')) {
    $details = wsl.exe -d Ubuntu -u root -- docker image inspect $image 2>$null
    if ($LASTEXITCODE -eq 0) {
        $metadata = ($details -join "`n") | ConvertFrom-Json
        if ($metadata[0].Config.Labels.'org.opencontainers.image.version' -eq $version) {
            continue
        }
    }
    Write-Host "Preparando imagens locais da GDS Academy $version..."
    wsl.exe -d Ubuntu -u root -- docker compose build migrate web
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao atualizar as imagens locais.' }
    break
}
