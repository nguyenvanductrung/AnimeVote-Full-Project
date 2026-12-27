param(
    [switch]$BuildAndInstall,
    [switch]$KeepData
)

$ErrorActionPreference = 'Stop'
$serverPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectPath = Split-Path -Parent $serverPath
$evidencePath = Join-Path $projectPath 'evidence\demo-btl'
$databasePath = Join-Path $serverPath 'instance\animevote-btl-demo.sqlite3'
$venvPath = Join-Path $serverPath '.venv'
$venvPython = Join-Path $venvPath 'Scripts\python.exe'
$pythonPath = $venvPython
if (-not (Test-Path $venvPython)) {
    $pythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
}
$dependenciesReady = $false
if ($pythonPath) {
    try {
        & $pythonPath -B -c "import flask; from zoneinfo import ZoneInfo; ZoneInfo('Asia/Ho_Chi_Minh')" 2>$null
        $dependenciesReady = $LASTEXITCODE -eq 0
    } catch {
        $dependenciesReady = $false
    }
}
if (-not $dependenciesReady) {
    if (-not (Test-Path $venvPython)) {
        py -3 -m venv $venvPath
        if ($LASTEXITCODE -ne 0) { throw 'Unable to create the demo Python environment.' }
    }
    $pythonPath = $venvPython
    & $pythonPath -m pip install -r (Join-Path $serverPath 'requirements.txt')
    if ($LASTEXITCODE -ne 0) { throw 'Unable to install the demo backend dependencies.' }
}

New-Item -ItemType Directory -Path $evidencePath -Force | Out-Null

Push-Location $serverPath
try {
    $seedArgs = @('-B', '-m', 'demo_btl', '--database', $databasePath)
    if ($KeepData) { $seedArgs += '--keep-data' }
    & $pythonPath @seedArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Unable to seed the isolated BTL demo database.'
    }
} finally {
    Pop-Location
}

$env:ANIMEVOTE_DB = $databasePath
$env:ANIMEVOTE_ADMIN_SESSION_SECRET = (& $pythonPath -B -c 'import secrets; print(secrets.token_hex(32))').Trim()
$env:ANIMEVOTE_ADMIN_INSECURE_HTTP = '1'

$stdoutPath = Join-Path $evidencePath 'backend-5058.log'
$stderrPath = Join-Path $evidencePath 'backend-5058-error.log'
$health = $null
try {
    $health = Invoke-RestMethod -Uri 'http://127.0.0.1:5058/api/health' -TimeoutSec 3
} catch {
    $health = $null
}
if ($health -and $health.status -eq 'ok') {
    Write-Host 'AnimeVote BTL is already healthy on port 5058.'
} else {
    $existing = Get-NetTCPConnection -LocalPort 5058 -State Listen -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($existing) {
        throw 'Port 5058 is open, but AnimeVote health check failed.'
    }
    Start-Process -FilePath $pythonPath `
        -ArgumentList @('-B', '-m', 'flask', '--app', 'app', 'run', '--host', '0.0.0.0', '--port', '5058') `
        -WorkingDirectory $serverPath `
        -WindowStyle Hidden `
        -RedirectStandardOutput $stdoutPath `
        -RedirectStandardError $stderrPath | Out-Null
}

$ready = $false
for ($attempt = 0; $attempt -lt 40; $attempt++) {
    try {
        $health = Invoke-RestMethod -Uri 'http://127.0.0.1:5058/api/health' -TimeoutSec 2
        if ($health.status -eq 'ok') {
            $ready = $true
            break
        }
    } catch {
        Start-Sleep -Milliseconds 500
    }
}
if (-not $ready) {
    throw "The BTL demo backend did not start. See $stderrPath"
}

$anime = Invoke-RestMethod -Uri 'http://127.0.0.1:5058/api/anime' -TimeoutSec 4
$products = Invoke-RestMethod -Uri 'http://127.0.0.1:5058/api/products' -TimeoutSec 4
$votes = Invoke-RestMethod -Uri 'http://127.0.0.1:5058/api/votes/results' -TimeoutSec 4
Write-Output 'AnimeVote BTL demo backend is ready at http://10.0.2.2:5058/'
Write-Output "Anime $($anime.Count) | products $($products.Count) | votes $(($votes | Measure-Object vote_count -Sum).Sum)"
Write-Output 'Demo passwords are in Server/instance/animevote-btl-logins.json.'

if ($BuildAndInstall) {
    $gradlePath = Join-Path $projectPath 'Android\gradlew.bat'
    Push-Location (Join-Path $projectPath 'Android')
    try {
        & $gradlePath --no-daemon ':app:installDebug' '-PverificationInstall' '-PapiUrl=http://10.0.2.2:5058/'
        if ($LASTEXITCODE -ne 0) {
            throw 'Android verification build or emulator install failed.'
        }
    } finally {
        Pop-Location
    }
}
