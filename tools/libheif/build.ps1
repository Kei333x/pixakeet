# Compila in Docker la libheif per l'exe: con Kvazaar (BSD) al posto di x265 (GPL). Uso: pwsh tools\libheif\build.ps1
# Crea in vendor\libheif: libheif.dll, le licenze e libheif-<versione>-sources.zip, da allegare a ogni release (LGPL).
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$target = Join-Path (Split-Path (Split-Path $PSScriptRoot)) 'vendor/libheif'
$context = Join-Path ([IO.Path]::GetTempPath()) "libheif-build-$([guid]::NewGuid().ToString('N'))"
$sources = Join-Path $context 'sources'
New-Item -ItemType Directory -Force $sources, $target | Out-Null
try {
    foreach ($line in Get-Content (Join-Path $PSScriptRoot 'sources.txt') | Where-Object { $_.Trim() }) {
        $sha256, $url = $line -split ' ', 2
        $file = Join-Path $sources ([IO.Path]::GetFileName($url))
        Invoke-WebRequest -Uri $url -OutFile $file -TimeoutSec 300
        if ((Get-FileHash $file).Hash -ne $sha256) { throw "IMPRONTA DIVERSA: $url" }
        Write-Host "verificato $([IO.Path]::GetFileName($url))"
    }
    foreach ($name in 'Dockerfile', 'build.sh', 'sources.txt', 'build.ps1') { Copy-Item (Join-Path $PSScriptRoot $name) $context }
    docker build --progress=plain --output "type=local,dest=$context/out" $context
    if ($LASTEXITCODE -ne 0) { throw 'COMPILAZIONE NON RIUSCITA' }
    Copy-Item "$context/out/*" $target -Recurse -Force
    $version = [regex]::Match((Get-Content (Join-Path $PSScriptRoot 'sources.txt') -Raw), 'libheif-([\d.]+)\.tar').Groups[1].Value
    Compress-Archive -Force -DestinationPath (Join-Path $target "libheif-$version-sources.zip") `
        -Path $sources, "$context/Dockerfile", "$context/build.sh", "$context/sources.txt", "$context/build.ps1"
    Write-Host "OK: $target"
} finally { Remove-Item $context -Recurse -Force -ErrorAction SilentlyContinue }
