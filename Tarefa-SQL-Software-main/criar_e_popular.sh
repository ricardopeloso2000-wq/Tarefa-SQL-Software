#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -f ".env" ]; then
    echo "Erro: arquivo .env nao encontrado na raiz do projeto." >&2
    echo "Copie .env-example para .env e preencha as variaveis antes de executar." >&2
    exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
    echo "Erro: docker nao encontrado no PATH." >&2
    exit 1
fi

echo "1/4 Subindo banco PostgreSQL e APIs Flask..."
docker compose up -d --build --wait db api_gestao api_notificacao

echo "2/4 Garantindo criacao das tabelas no PostgreSQL..."
docker compose exec -T api_gestao python -m data.criar_banco

echo "3/4 Garantindo populacao base no PostgreSQL..."
docker compose exec -T api_gestao python -m data.popular_banco

echo "4/4 Executando controlador (SQLite + Faker + envio via HTTPie)..."
docker compose up --build controlador

echo "Concluido! API de Gestao em http://127.0.0.1:5000 e API de Notificacao em http://127.0.0.1:5001."
