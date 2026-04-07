param(
  [ValidateSet("up", "down", "restart", "logs", "status")]
  [string]$Action = "up"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$ComposeFile = Join-Path $RepoRoot "infra\docker-compose.yml"

if (-not (Test-Path $ComposeFile)) {
  throw "Compose file not found at: $ComposeFile"
}

function Invoke-Compose([string[]]$ComposeArgs) {
  & docker compose -f $ComposeFile @ComposeArgs
}

switch ($Action) {
  "up" {
    Write-Host "Starting full stack (build + detached)..." -ForegroundColor Cyan
    Invoke-Compose -ComposeArgs @("up", "-d", "--build")
  }
  "down" {
    Write-Host "Stopping full stack..." -ForegroundColor Yellow
    Invoke-Compose -ComposeArgs @("down")
  }
  "restart" {
    Write-Host "Restarting full stack..." -ForegroundColor Cyan
    Invoke-Compose -ComposeArgs @("down")
    Invoke-Compose -ComposeArgs @("up", "-d", "--build")
  }
  "logs" {
    Write-Host "Streaming full stack logs..." -ForegroundColor Green
    Invoke-Compose -ComposeArgs @("logs", "-f", "--tail", "200")
  }
  "status" {
    Write-Host "Full stack status:" -ForegroundColor Green
    Invoke-Compose -ComposeArgs @("ps")
  }
}

