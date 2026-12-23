# Age Verification API

Backend FastAPI da POC de aferição etária.

## Estrutura (Clean Architecture pragmática)

```text
src/
├── domain/          # Entidades, regras de negócio e casos de uso (pt-BR)
├── application/     # Casos de uso / orquestração
├── infrastructure/  # Banco de dados, configurações, logs, modelos IA
└── presentation/    # Rotas FastAPI (api/v1) e factory da aplicação
migrations/          # Alembic
tests/               # Pytest
```

## Desenvolvimento

```bash
uv sync --extra dev
uv run alembic upgrade head
uv run uvicorn presentation.main:app --reload --port 8000
uv run pytest
```

Swagger: <http://localhost:8000/docs>
