# RONA Local Windows / Laragon Production Launcher
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
$Node24Dir = "D:\laragon\bin\nodejs\node-v24.12.0-win-x64\node-v24.12.0-win-x64"

if (Test-Path $Node24Dir) {
    $env:Path = "$Node24Dir;$env:Path"
}

Get-NetTCPConnection -LocalPort 8000,3000 -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue
}

Write-Host "Starting RONA FastAPI backend on http://127.0.0.1:8000 ..."
Start-Process -FilePath $VenvPython `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--app-dir", $BackendDir, "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $BackendDir

Write-Host "Starting RONA Next.js production server on http://localhost:3000 ..."
Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "set PATH=$Node24Dir;%PATH% && npm.cmd run start" `
    -WorkingDirectory $FrontendDir

Write-Host "RONA is starting -> Frontend: http://localhost:3000 | Backend Health: http://127.0.0.1:8000/api/v1/health"
