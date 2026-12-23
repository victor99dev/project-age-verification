# =====================================================================
# Age Verification POC — setup (Windows PowerShell)
# Uso: .\scripts\setup.ps1 [-Dev]
#   -Dev : apenas prepara o ambiente (instala dependências locais)
#   padrão: prepara e inicia com docker compose up --build
# =====================================================================
[CmdletBinding()]
param(
    [switch]$Dev
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz

Write-Host "==> Verificando pré-requisitos"

$faltando = $false
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "  [ERRO] Docker não encontrado: https://docs.docker.com/get-docker/"
    $faltando = $true
}
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Host "  [ERRO] Node.js >= 22 não encontrado: https://nodejs.org/"
    $faltando = $true
}
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
    Write-Host "  [AVISO] pnpm não encontrado — instalando via npm..."
    npm install -g pnpm@10
}
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "  [AVISO] uv não encontrado (necessário só para rodar a API fora do Docker)."
}
if ($faltando) { exit 1 }
Write-Host "  OK"

Write-Host "==> Preparando variáveis de ambiente (.env)"
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
    Write-Host "  .env criado a partir de .env.example"
} else {
    Write-Host "  .env já existe — mantido"
}

if ($Dev) {
    Write-Host "==> Modo dev: instalando dependências TypeScript"
    pnpm install
    Write-Host "==> Pronto. Para subir os serviços manualmente, consulte README.md"
    exit 0
}

Write-Host "==> Subindo serviços (docker compose up --build)"
Write-Host "    Dashboard: http://localhost:3000"
Write-Host "    Demo:      http://localhost:3001"
Write-Host "    API:       http://localhost:8000  (Swagger: /docs)"
docker compose up --build
