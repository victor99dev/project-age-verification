#!/usr/bin/env bash
# =====================================================================
# Age Verification POC — setup (Linux / macOS)
# Uso: ./scripts/setup.sh [--dev]
#   --dev : apenas prepara o ambiente (instala dependências locais)
#   padrão: prepara e inicia com docker compose up --build
# =====================================================================
set -euo pipefail

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$RAIZ"

MODO_DEV=false
[[ "${1:-}" == "--dev" ]] && MODO_DEV=true

echo "==> Verificando pré-requisitos"

faltando=0
if ! command -v docker >/dev/null 2>&1; then
  echo "  [ERRO] Docker não encontrado: https://docs.docker.com/get-docker/"
  faltando=1
fi
if ! command -v node >/dev/null 2>&1; then
  echo "  [ERRO] Node.js >= 22 não encontrado: https://nodejs.org/"
  faltando=1
fi
if ! command -v pnpm >/dev/null 2>&1; then
  echo "  [AVISO] pnpm não encontrado — habilitando via corepack..."
  corepack enable pnpm 2>/dev/null || npm install -g pnpm@10
fi
if ! command -v uv >/dev/null 2>&1 && ! command -v docker >/dev/null 2>&1; then
  echo "  [AVISO] uv não encontrado (necessário só para rodar a API fora do Docker)."
fi
[[ $faltando -ne 0 ]] && exit 1
echo "  OK"

echo "==> Preparando variáveis de ambiente (.env)"
if [[ ! -f .env ]]; then
  cp .env.example .env
  echo "  .env criado a partir de .env.example"
else
  echo "  .env já existe — mantido"
fi

if $MODO_DEV; then
  echo "==> Modo dev: instalando dependências TypeScript"
  pnpm install
  echo "==> Pronto. Para subir os serviços manualmente, consulte README.md"
  exit 0
fi

echo "==> Subindo serviços (docker compose up --build)"
echo "    Dashboard: http://localhost:3000"
echo "    Demo:      http://localhost:3001"
echo "    API:       http://localhost:8000  (Swagger: /docs)"
docker compose up --build
