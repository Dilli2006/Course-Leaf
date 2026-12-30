$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$env:UV_PROJECT_ENVIRONMENT = "$env:LOCALAPPDATA/ITECH/assignment4-venv"
$env:HF_HUB_DISABLE_PROGRESS_BARS = '1'
if (Test-Path "$HOME/.cache/huggingface/hub/models--BAAI--bge-small-en-v1.5/snapshots/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a/model.safetensors") {
    $env:HF_HUB_OFFLINE='1'
}
$url = 'http://127.0.0.1:8045'
try { $existing = Invoke-RestMethod "$url/library" -TimeoutSec 2 } catch { $existing=$null }
if ($existing.files) {
    Write-Host "Already running at $url"
    exit 0
}
ollama list
if ($LASTEXITCODE -ne 0) { throw 'Start Ollama and try again.' }
Write-Host "After Application startup complete, open $url"
uv run --locked python -m uvicorn app:app --app-dir src --host 127.0.0.1 --port 8045 --no-access-log
