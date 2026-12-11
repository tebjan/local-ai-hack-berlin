#Requires -Version 7.0
[CmdletBinding()]
param(
    [string]$CacheRoot = (Join-Path $env:LOCALAPPDATA 'LocalAiHackBerlin'),
    [int]$LemonadePort = 0,
    [int]$GaiaPort = 0,
    [switch]$LemonadeOnly
)

$ErrorActionPreference = 'Stop'
$kit = Import-PowerShellDataFile (Join-Path $PSScriptRoot 'LocalAiKit.psd1')
$CacheRoot = [IO.Path]::GetFullPath($CacheRoot)
if (-not $LemonadePort) { $LemonadePort = $kit.LemonadePort }
if (-not $GaiaPort) { $GaiaPort = $kit.GaiaPort }
$lemonadeName = [IO.Path]::GetFileNameWithoutExtension($kit.Packages.Lemonade.Name)
$lemonade = Join-Path (Join-Path $CacheRoot 'lemonade') $lemonadeName
$lemond = Join-Path $lemonade 'lemond.exe'
$lemonadeCli = Join-Path $lemonade 'lemonade.exe'
$gaia = Join-Path $CacheRoot 'gaia-core/gaia.exe'
$gaiaDist = Join-Path $CacheRoot 'gaia-desktop/resources/dist'
$baseUrl = "http://127.0.0.1:$LemonadePort"
$endpoint = "$baseUrl/api/v1"

if (-not (Test-Path -LiteralPath $lemond) -or -not (Test-Path -LiteralPath $gaia)) {
    throw 'Run Install-LocalAi.ps1 with the same cache directory first.'
}

$logPath = Join-Path $CacheRoot 'logs'
New-Item -ItemType Directory -Path $logPath -Force | Out-Null
$listener = Get-NetTCPConnection -LocalPort $LemonadePort -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($listener) {
    if ((Get-Process -Id $listener.OwningProcess).Path -ne $lemond) {
        throw "The requested Lemonade port $LemonadePort is occupied. Choose another port."
    }
} else {
    $start = @{
        FilePath = $lemond
        WorkingDirectory = $lemonade
        ArgumentList = @('cache', 'config', '--host', '127.0.0.1', '--port', $LemonadePort, '--no-broadcast', '--log-file', 'disabled')
        RedirectStandardOutput = (Join-Path $logPath 'lemonade.stdout.log')
        RedirectStandardError = (Join-Path $logPath 'lemonade.stderr.log')
        WindowStyle = 'Hidden'
        PassThru = $true
    }
    $server = Start-Process @start
    $server.Id | Set-Content (Join-Path $logPath 'lemonade.pid')
}

$ready = $null
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    try { $ready = Invoke-RestMethod "$endpoint/health" -TimeoutSec 2 } catch { Start-Sleep -Seconds 1 }
    if ($ready.status -eq 'ok') { break }
}
if ($ready.status -ne 'ok') { throw "Lemonade did not report ready. See $logPath." }

function Invoke-Lemonade([string[]]$Arguments) {
    & $lemonadeCli --host 127.0.0.1 --port $LemonadePort @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Lemonade $($Arguments[0]) exited with code $LASTEXITCODE" }
}

$hub = if ($env:HF_HUB_CACHE) { $env:HF_HUB_CACHE }
       elseif ($env:HF_HOME) { Join-Path $env:HF_HOME 'hub' }
       else { Join-Path $env:USERPROFILE '.cache/huggingface/hub' }
$snapshot = Join-Path $hub ("models--" + $kit.ModelRepository.Replace('/', '--') + "/snapshots/" + $kit.ModelRevision)
$model = Join-Path $snapshot $kit.ModelFile
if (-not (Test-Path -LiteralPath $model)) { Invoke-Lemonade @('pull', $kit.Model) }
if (-not (Test-Path -LiteralPath $model) -or (Get-FileHash -LiteralPath $model -Algorithm SHA256).Hash -ne $kit.ModelSha256) {
    throw "The downloaded model differs from the verified revision in LocalAiKit.psd1."
}

$loaded = $ready.all_models_loaded | Where-Object model_name -EQ $kit.Model | Select-Object -First 1
if ($loaded.recipe_options.ctx_size -ne $kit.Context -or $loaded.device -ne $kit.Backend) {
    $modelConfig = Get-Content -LiteralPath (Join-Path $snapshot 'config.json') -Raw | ConvertFrom-Json
    $kv = [int64]$modelConfig.num_hidden_layers * 2 * $modelConfig.num_key_value_heads * $modelConfig.head_dim * 2 * $kit.Context * $kit.Slots
    $free = [int64](Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory * 1024
    if ((Get-Item -LiteralPath $model).Length + $kv + 1GB -ge $free) {
        throw 'The CPU model, its full context cache and its working memory do not fit in available RAM.'
    }
    if ($loaded) { Invoke-Lemonade @('unload', $kit.Model) }
    Invoke-Lemonade @('load', $kit.Model, '--llamacpp', $kit.Backend, '--ctx-size', $kit.Context,
                      '--llamacpp-args', "-np $($kit.Slots) --no-warmup", '--save-options')
}

Write-Output "Lemonade app  $baseUrl/app"
Write-Output "Lemonade API  $endpoint"
if ($LemonadeOnly) { return }

$env:LEMONADE_BASE_URL = $endpoint
$env:GAIA_HOME = Join-Path $CacheRoot 'gaia-state'
$env:GAIA_CTX_SIZE = [string]$kit.Context
$work = Join-Path $CacheRoot 'demo-workspace'
New-Item -ItemType Directory -Path $env:GAIA_HOME, $work -Force | Out-Null
& $gaia config set default_model $kit.Model
if ($LASTEXITCODE) { throw 'GAIA could not select the local model.' }
& $gaia config set default_device $kit.Backend
if ($LASTEXITCODE) { throw 'GAIA could not select the demo device.' }
& $gaia config set network_policy local_ai_only
if ($LASTEXITCODE) { throw 'GAIA could not select its local inference policy.' }

& $gaia --ui --ui-port $GaiaPort --base-url $endpoint --ui-dist $gaiaDist --working-dir $work
if ($LASTEXITCODE) { throw "GAIA exited with code $LASTEXITCODE" }
