<# 
.SYNOPSIS
    Start all 3 AVIS agents for local development.

.DESCRIPTION
    Launches climate (8000), market (8001), and orchestrator (8002) each in 
    a new PowerShell window with .env loaded. Close all windows to stop.

.EXAMPLE
    .\start-agents.ps1
#>

$root = Split-Path -Parent $PSScriptRoot
if (-not $root) { $root = (Get-Location).Path }

$agents = @(
    @{ Name = "climate";      Dir = "src\climate";      Port = 8000; Module = "climate_agent.app:app" },
    @{ Name = "market";       Dir = "src\market";       Port = 8001; Module = "market_agent.app:app" },
    @{ Name = "orchestrator"; Dir = "src\orchestrator";  Port = 8002; Module = "orchestrator_agent.app:app" }
)

foreach ($agent in $agents) {
    $dir = Join-Path $root $agent.Dir
    $envFile = Join-Path $dir ".env"
    $title = "AVIS $($agent.Name) :$($agent.Port)"

    if (-not (Test-Path $envFile)) {
        Write-Warning "No .env found at $envFile — skipping $($agent.Name)"
        continue
    }

    $cmd = @"
`$Host.UI.RawUI.WindowTitle = '$title'
Set-Location '$dir'
Get-Content .env | Where-Object { `$_ -match '^\w' } | ForEach-Object {
    `$k, `$v = `$_ -split '=', 2
    [System.Environment]::SetEnvironmentVariable(`$k.Trim(), `$v.Trim(), 'Process')
}
Write-Host "Starting $($agent.Name) on port $($agent.Port)..." -ForegroundColor Cyan
uvicorn $($agent.Module) --host 0.0.0.0 --port $($agent.Port) --reload
"@

    Start-Process powershell -ArgumentList "-NoExit", "-Command", $cmd
    Write-Host "  Started $($agent.Name) on port $($agent.Port)" -ForegroundColor Green
}

Write-Host "`nAll agents launching. Wait for 'Application startup complete' in each window." -ForegroundColor Yellow
Write-Host "Then run:  python src/demo-client/test_e2e_demo.py --auto" -ForegroundColor Yellow
