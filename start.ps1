$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) { throw 'Run setup.ps1 first.' }
Write-Host 'Open http://127.0.0.1:8003/ . Press Ctrl+C to stop.'
& '.\.venv\Scripts\python.exe' -m uvicorn inference:app --host 127.0.0.1 --port 8003
