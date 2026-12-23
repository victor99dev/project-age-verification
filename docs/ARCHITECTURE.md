# Arquitetura — Age Verification POC

> Status: Fase 1 (fundação). Diagrama e descrição serão ampliados nas Fases 2–6.

## Visão geral do monorepo

```mermaid
flowchart TB
    subgraph Navegador["Navegador (cliente)"]
        WEB["apps/web — Dashboard :3000<br/>React + Vite + Tailwind + TanStack Query"]
        DEMO["apps/demo-client — Site demo :3001<br/>conteúdo protegido fictício"]
        WIDGET["packages/verification-widget<br/>modal de verificação (Fase 5)"]
        SDK["packages/verification-sdk<br/>AgeVerification.start()"]
    end

    subgraph Backend["apps/api — FastAPI :8000 (CPU, sem GPU)"]
        PRES["presentation/<br/>rotas /api/v1"]
        APP["application/<br/>casos de uso"]
        DOM["domain/<br/>entidades e motor de decisão (pt-BR)"]
        INFRA["infrastructure/<br/>SQLAlchemy, config, logs, modelos ONNX"]
    end

    subgraph Dados["Persistência"]
        PG[("PostgreSQL<br/>aplicações, sessões, auditoria mínima")]
        TMP["Arquivos temporários<br/>eliminados após processamento"]
    end

    subgraph Modelos["models/ (pesos não versionados)"]
        MAN["manifest.json"]
        ONNX["detecção, idade,<br/>anti-spoofing, OCR, matching"]
    end

    WEB --> SDK
    DEMO --> SDK
    SDK --> WIDGET
    WIDGET -- "REST /api/v1 (API Key/sessão)" --> PRES
    DEMO -- "backend valida comprovante" --> PRES
    PRES --> APP --> DOM
    APP --> INFRA
    INFRA --> PG
    INFRA --> TMP
    INFRA --> ONNX
    MAN -.-> ONNX
```

## Princípios

- **Clean Architecture pragmática**: quatro camadas (`domain`, `application`, `infrastructure`, `presentation`), sem CQRS nem handlers abstratos demais. Nomenclatura de regras de negócio em **pt-BR**.
- **Decisão sempre no backend**: o navegador envia evidências; o frontend nunca aprova uma verificação unilateralmente.
- **Privacidade por design**: imagens e documentos processados temporariamente e eliminados; sem embeddings ou fotografias persistidos; logs estruturados sem dados sensíveis.
- **CPU first**: inferência ONNX no backend (onnxruntime CPU) e, quando cabível, no navegador via WebAssembly (onnxruntime-web/MediaPipe), sem exigir WebGPU.

## Fluxo de verificação (alvo das Fases 2–5)

```mermaid
sequenceDiagram
    participant U as Usuário
    participant D as Site demo (backend do cliente)
    participant W as Widget (navegador)
    participant A as API Age Verification
    participant PG as PostgreSQL

    U->>D: Acessa conteúdo protegido
    D->>A: POST /verificacoes (API Key)
    A->>PG: Cria sessão pendente
    A-->>D: verificationId + token temporário
    D->>W: AgeVerification.start({sessionToken})
    W->>U: Seleciona método e captura webcam/documento
    W->>A: POST /verificacoes/{id}/face | /liveness | /documento
    A->>A: Inferência CPU + motor de decisão
    W->>A: POST /verificacoes/{id}/finalizar
    A-->>W: resultado (aprovado experimental / reprovado / inconclusivo)
    A-->>D: comprovante JWT (quando aprovado)
    D->>A: valida comprovante (chave pública)
    D-->>U: libera ou bloqueia o conteúdo
```

## Estados do motor de decisão (spec §10)

| Estado | Valor (API) |
| --- | --- |
| Pendente | `pending` |
| Processando | `processing` |
| Aprovado experimentalmente | `approved_experimental` |
| Reprovado | `rejected` |
| Inconclusivo | `inconclusive` |
| Expirado | `expired` |
| Cancelado | `cancelled` |
| Erro | `error` |

Resultados contraditórios, falhas técnicas ou evidências insuficientes **impedem** aprovação.

## Ports e serviços (Docker Compose)

| Serviço | Porta | Tecnologia |
| --- | --- | --- |
| Dashboard | 3000 | nginx + build Vite |
| Demo | 3001 | nginx + build Vite |
| API | 8000 | FastAPI + uvicorn (CPU) |
| PostgreSQL | 5432 | postgres:16-alpine |

## Decisões de Fase 1

- `pnpm` para o workspace TypeScript; `uv` para o backend Python (3.12, gerenciamento independente).
- Alembic com `script_location = migrations/`; baseline `0001_criar_aplicacoes`.
- Cada aplicação cliente recebe API Key armazenada **apenas como hash** (tabela `aplicacoes`).
- Comprovante etário: JWT RS256 (chave assimétrica), com `jti` para mitigar reutilização.
- Seleção de modelos e licenças: [MODEL_SELECTION.md](MODEL_SELECTION.md).
