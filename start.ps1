# ============================================================================
#  AI Crime Intelligence System — Windows one-command launcher
#  Starts the FastAPI backend and the Next.js frontend in separate windows.
# ============================================================================

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "Starting AI Crime Intelligence System..." -ForegroundColor Cyan

# --- Backend ---
Write-Host "→ Launching FastAPI backend on http://127.0.0.1:8000" -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\backend'; if (Test-Path venv\Scripts\Activate.ps1) { . venv\Scripts\Activate.ps1 }; uvicorn app.main:app --reload --port 8000"
)

Start-Sleep -Seconds 3

# --- Frontend ---
Write-Host "→ Launching Next.js frontend on http://localhost:3000" -ForegroundColor Yellow
Start-Process powershell -ArgumentList @(
    "-NoExit", "-Command",
    "cd '$root\frontend'; if (-not (Test-Path node_modules)) { npm install }; npm run dev"
)

Write-Host ""
Write-Host "Both services are starting." -ForegroundColor Green
Write-Host "  Frontend : http://localhost:3000" -ForegroundColor Green
Write-Host "  API docs : http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "  Login    : admin / admin123" -ForegroundColor Green
