#requires -Version 5.1
<#
.SYNOPSIS
Serve CareerPilot publicly from this machine in demo mode.
.DESCRIPTION
Starts FastAPI on loopback, Streamlit on a local port and a temporary
cloudflared quick tunnel, then prints the public HTTPS address. Uses a
separate SQLite file under .storage so the local demo database is untouched.
Stop with Ctrl+C; the tunnel and public address end with this process.
#>
param(
    [int]$ApiPort = 8000,
    [int]$UiPort = 7860,
    [switch]$NoTunnel
)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    Write-Error "Missing .venv. Run setup.bat first."
}
if (-not (Test-Path ".storage")) {
    New-Item -ItemType Directory -Path ".storage" | Out-Null
}
if (-not (Test-Path ".env")) {
    if (-not $env:APP_ENV) { $env:APP_ENV = "demo" }
    if (-not $env:DATABASE_URL) { $env:DATABASE_URL = "sqlite:///.storage/public-demo.db" }
    if (-not $env:CHROMA_PERSIST_DIRECTORY) { $env:CHROMA_PERSIST_DIRECTORY = ".storage/chroma-public" }
    if (-not $env:LLM_PROVIDER) { $env:LLM_PROVIDER = "offline" }
}
if (-not $env:BACKEND_API_URL) { $env:BACKEND_API_URL = "http://127.0.0.1:$ApiPort" }

function Wait-Healthy([string]$url, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -eq 200) { return $true }
        } catch {
            Start-Sleep -Seconds 2
        }
    }
    return $false
}

function Stop-Tree([int]$processId) {
    if ($processId) {
        & taskkill.exe /PID $processId /T /F 2>$null | Out-Null
    }
}

$api = $null
$ui = $null
$tunnel = $null
try {
    & $python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw "Database migration failed." }
    $api = Start-Process -FilePath $python -WindowStyle Hidden -PassThru -ArgumentList (
        "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$ApiPort", "--no-access-log"
    )
    if (-not (Wait-Healthy "http://127.0.0.1:$ApiPort/health" 90)) {
        throw "API did not become ready on port $ApiPort."
    }
    $ui = Start-Process -FilePath $python -WindowStyle Hidden -PassThru -ArgumentList (
        "-m", "streamlit", "run", "frontend/app.py", "--server.address=127.0.0.1",
        "--server.headless=true", "--server.port=$UiPort"
    )
    if (-not (Wait-Healthy "http://127.0.0.1:$UiPort/_stcore/health" 60)) {
        throw "Streamlit did not become ready on port $UiPort."
    }
    Write-Host "Local:  http://127.0.0.1:$UiPort"
    if ($NoTunnel) {
        Read-Host "Press Enter to stop"
        return
    }
    $tools = ".storage\tools"
    $exe = Join-Path $tools "cloudflared.exe"
    if (-not (Test-Path $exe)) {
        New-Item -ItemType Directory -Force -Path $tools | Out-Null
        Write-Host "Downloading cloudflared..."
        Invoke-WebRequest -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -OutFile $exe -UseBasicParsing
    }
    $log = ".storage\tunnel.log"
    if (Test-Path $log) { Remove-Item $log -Force }
    $tunnel = Start-Process -FilePath $exe -WindowStyle Hidden -PassThru -ArgumentList (
        "tunnel", "--url", "http://localhost:$UiPort", "--no-autoupdate", "--logfile", $log
    )
    $public = $null
    $deadline = (Get-Date).AddSeconds(45)
    while ((Get-Date) -lt $deadline -and -not $public) {
        Start-Sleep -Seconds 2
        if (Test-Path $log) {
            $match = Select-String -Path $log -Pattern "https://[a-z0-9-]+\.trycloudflare\.com" -AllMatches |
                ForEach-Object { $_.Matches } | Select-Object -First 1
            if ($match) { $public = $match.Value }
        }
    }
    if (-not $public) { throw "cloudflared did not print a public address. See $log." }
    Write-Host "Public: $public"
    Write-Host "Temporary: the link works while this window stays open. Ctrl+C stops everything."
    Wait-Process -Id $tunnel.Id
} finally {
    Stop-Tree $tunnel.Id
    Stop-Tree $ui.Id
    Stop-Tree $api.Id
}
