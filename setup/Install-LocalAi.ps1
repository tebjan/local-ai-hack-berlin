#Requires -Version 7.0
[CmdletBinding()]
param([string]$CacheRoot = (Join-Path $env:LOCALAPPDATA 'LocalAiHackBerlin'))

$ErrorActionPreference = 'Stop'
$kit = Import-PowerShellDataFile (Join-Path $PSScriptRoot 'LocalAiKit.psd1')
$CacheRoot = [IO.Path]::GetFullPath($CacheRoot)
$packages = Join-Path $CacheRoot 'packages'
New-Item -ItemType Directory -Path $packages -Force | Out-Null

function Invoke-Checked([string]$Command, [string[]]$Arguments) {
    & $Command @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Command exited with code $LASTEXITCODE" }
}

function Get-ReleaseAsset($Asset) {
    $path = Join-Path $packages $Asset.Name
    if (-not (Test-Path -LiteralPath $path -PathType Leaf)) {
        Invoke-Checked gh @('release', 'download', $Asset.Tag, '-R', $Asset.Repository, '-D', $packages, '-p', $Asset.Name) | Out-Host
    }
    if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash -ne $Asset.Sha256) {
        throw "Release checksum mismatch for $path"
    }
    return $path
}

$lemonadeArchive = Get-ReleaseAsset $kit.Packages.Lemonade
$lemonadeMsi = Get-ReleaseAsset $kit.Packages.LemonadeUi
$gaiaArchive = Get-ReleaseAsset $kit.Packages.Gaia
$gaiaInstaller = Get-ReleaseAsset $kit.Packages.GaiaUi
$lemonade = Join-Path (Join-Path $CacheRoot 'lemonade') ([IO.Path]::GetFileNameWithoutExtension($lemonadeArchive))
$lemonadeDesktop = Join-Path $CacheRoot 'lemonade-desktop'
$gaiaCore = Join-Path $CacheRoot 'gaia-core'
$gaiaDesktop = Join-Path $CacheRoot 'gaia-desktop'

if (-not (Test-Path (Join-Path $lemonade 'lemond.exe'))) {
    Expand-Archive -LiteralPath $lemonadeArchive -DestinationPath (Split-Path $lemonade -Parent) -Force
}
if (-not (Test-Path (Join-Path $lemonade 'resources/web-app/index.html'))) {
    $msiLayout = Start-Process msiexec.exe -ArgumentList @('/a', "`"$lemonadeMsi`"", '/qn', "TARGETDIR=`"$lemonadeDesktop`"") -PassThru -Wait -WindowStyle Hidden
    if ($msiLayout.ExitCode -ne 0) { throw "Lemonade MSI extraction exited with code $($msiLayout.ExitCode)" }
    $officialResources = Join-Path $lemonadeDesktop 'LocalApp/lemonade_server/bin/resources'
    foreach ($folder in 'static', 'web-app') {
        Copy-Item -LiteralPath (Join-Path $officialResources $folder) -Destination (Join-Path $lemonade 'resources') -Recurse -Force
    }
}
if (-not (Test-Path (Join-Path $gaiaCore 'gaia.exe'))) {
    New-Item -ItemType Directory -Path $gaiaCore -Force | Out-Null
    Invoke-Checked tar @('-xf', $gaiaArchive, '-C', $gaiaCore)
}
if (-not (Test-Path (Join-Path $gaiaDesktop 'resources/dist/index.html'))) {
    $sevenZip = (Get-Command 7z -ErrorAction SilentlyContinue).Source
    if (-not $sevenZip) { $sevenZip = Join-Path $env:ProgramFiles '7-Zip/7z.exe' }
    if (-not (Test-Path -LiteralPath $sevenZip)) { throw '7-Zip is required to extract the official GAIA desktop UI.' }
    $scratch = Join-Path $CacheRoot 'gaia-installer'
    Invoke-Checked $sevenZip @('e', $gaiaInstaller, 'app-64.7z', '-r', "-o$scratch", '-y')
    Invoke-Checked $sevenZip @('x', (Join-Path $scratch 'app-64.7z'), "-o$gaiaDesktop", '-y')
    Remove-Item -LiteralPath (Join-Path $scratch 'app-64.7z')
}

Write-Output "Verified applications staged in $CacheRoot"
