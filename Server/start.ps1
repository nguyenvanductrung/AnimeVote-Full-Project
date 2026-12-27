param([switch]$Main)

$ErrorActionPreference = 'Stop'
if (-not $Main) {
    & (Join-Path $PSScriptRoot 'run_btl_demo.ps1') -KeepData
    return
}

Set-Location $PSScriptRoot
if (!(Test-Path '.venv\Scripts\python.exe')) { py -3 -m venv .venv; if ($LASTEXITCODE) { exit $LASTEXITCODE } }
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& .\.venv\Scripts\python.exe -m flask --app app run --host 0.0.0.0 --port 5000
