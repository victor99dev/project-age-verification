# Age Verification — POC Web

POC funcional de uma plataforma web brasileira de aferição etária (Age Verification as a Service), com potencial de evolução para SaaS B2B.

> **Status:** POC experimental. Não é homologada, certificada nem plenamente adequada à legislação. A estimativa facial de idade **não** é comprovação de idade cronológica.

## Premissas

- Aplicação exclusivamente web, monorepo (pnpm workspaces + Python).
- Sem GPU dedicada, sem CUDA, sem hardware especializado, sem APIs pagas.
- Inferência ONNX em CPU (backend) e WebAssembly (navegador, quando aplicável).
- Webcam convencional + OCR documental (RG/CIN/CNH).
- Não persiste imagens faciais, documentos ou embeddings biométricos.

## Estrutura

```text
age-verification/
├── apps/
│   ├── api/            # FastAPI + PostgreSQL (motor de decisão, comprovantes)
│   ├── web/            # Dashboard (React + Vite + Tailwind) :3000
│   └── demo-client/    # Site demonstrativo :3001
├── packages/
│   ├── verification-sdk/    # SDK JS de integração (client-side)
│   ├── verification-widget/ # Widget de verificação (modal)
│   └── shared-types/        # Tipos compartilhados
├── models/             # manifest.json dos modelos (pesos não versionados)
├── infrastructure/     # Configuração compartilhada de infraestrutura
├── scripts/            # Scripts de setup (Windows/Linux/macOS)
├── docs/               # Documentação técnica
├── docker-compose.yml
├── pnpm-workspace.yaml
└── .env.example
```

## Execução local

```bash
cp .env.example .env
docker compose up --build
```

| Serviço        | URL                          |
| -------------- | ---------------------------- |
| Dashboard      | http://localhost:3000        |
| Site demo      | http://localhost:3001        |
| API            | http://localhost:8000        |
| Swagger        | http://localhost:8000/docs   |
| PostgreSQL     | localhost:**5434** (evita conflito com outros projetos) |

Desenvolvimento sem Docker (hot reload):

```bash
# Terminal 1 — banco
docker compose up -d postgres

# Terminal 2 — API
cd apps/api && uv sync && uv run alembic upgrade head && uv run uvicorn presentation.main:app --reload --port 8000

# Terminal 3 — frontends
pnpm install
pnpm dev
```

## Documentação

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — arquitetura e fluxos (Mermaid)
- [docs/MODEL_SELECTION.md](docs/MODEL_SELECTION.md) — pesquisa e licenças de modelos
- [docs/API.md](docs/API.md) — referência da API
- [docs/INTEGRATION.md](docs/INTEGRATION.md) — integração via widget/SDK
- [docs/SECURITY.md](docs/SECURITY.md) · [docs/PRIVACY.md](docs/PRIVACY.md)
- [docs/BENCHMARKS.md](docs/BENCHMARKS.md) · [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md)
- [docs/DEMO_GUIDE.md](docs/DEMO_GUIDE.md)

## Licença

A definir. Verifique as licenças dos modelos em [docs/MODEL_SELECTION.md](docs/MODEL_SELECTION.md) antes de redistribuir.
