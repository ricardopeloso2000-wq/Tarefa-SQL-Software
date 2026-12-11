$ErrorActionPreference = "Stop"

Set-Location -Path $PSScriptRoot

if (-not (Test-Path ".env")) {
    Write-Error "Arquivo .env nao encontrado na raiz do projeto. Copie .env-example para .env e preencha as variaveis antes de executar."
    exit 1
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "Docker nao encontrado no PATH. Instale ou inicie o Docker Desktop."
    exit 1
}

function Invoke-Compose {
    param([string[]]$Arguments)
    & docker compose @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Falha ao executar: docker compose $($Arguments -join ' ')"
    }
}

Write-Host "1/4 Subindo banco PostgreSQL e APIs Flask..."
Invoke-Compose @("up", "-d", "--build", "--wait", "db", "api_gestao", "api_notificacao")

Write-Host "2/4 Garantindo criacao das tabelas no PostgreSQL..."
Invoke-Compose @("exec", "-T", "api_gestao", "python", "-m", "data.criar_banco")

Write-Host "3/4 Garantindo populacao base no PostgreSQL..."
Invoke-Compose @("exec", "-T", "api_gestao", "python", "-m", "data.popular_banco")

Write-Host "4/4 Executando controlador (SQLite + Faker + envio via HTTPie)..."
Invoke-Compose @("up", "--build", "controlador")

Write-Host "Concluido! API de Gestao em http://127.0.0.1:5000 e API de Notificacao em http://127.0.0.1:5001."
