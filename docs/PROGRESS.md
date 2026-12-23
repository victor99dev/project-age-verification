# Progresso — Age Verification POC

> Registro de continuidade do projeto. Atualizar a cada fase concluída.

## Status geral

| Fase | Escopo | Estado |
| --- | --- | --- |
| 1 — Fundação | Pesquisa de modelos, monorepo, backend, frontend, Docker Compose | **concluída** (smoke validado) |
| 2 — Estimativa facial | Webcam, MediaPipe, modelo de idade, laboratório web | **concluída** (backend + frontend validados) |
| 3 — Prova de vida | Captura temporal, desafios ativos, anti-spoofing | **concluída** (backend + frontend validados) |
| 4 — Documentos | Upload, OCR, data de nascimento, comparação facial | **implementada e validada em CPU** |
| 5 — Integração | Sessões, motor de decisão, widget, comprovante, demo | **implementada** |
| 6 — Validação | Testes, benchmarks, segurança, documentação final | **validada no sandbox local** |

## Fase 1 — o que foi entregue

- **Pesquisa de modelos e licenças** → `docs/MODEL_SELECTION.md` (fontes citadas, licenças de código
  e de pesos separadas, lacunas marcadas como "não confirmado"; escolhas recomendadas por categoria).
- **Monorepo pnpm**: `apps/{api,web,demo-client}` + `packages/{shared-types,verification-sdk,verification-widget}`
  + `models/manifest.json` + `infrastructure/nginx` + `scripts/{setup.sh,setup.ps1}`.
- **Backend FastAPI** (`apps/api`): Clean Architecture pragmática (`domain/application/infrastructure/presentation`),
  config via `pydantic-settings`, logs JSON estruturados sem dados sensíveis, CORS restritivo,
  `GET /api/v1/health` (200/503 com estado do banco), Alembic com baseline `0001_criar_aplicacoes`
  (API Key armazenada apenas como hash).
- **Frontends**: dashboard `apps/web` (React 19 + Vite 7 + Tailwind 4 + TanStack Query, :3000)
  com cartão de estado dos serviços; `apps/demo-client` (:3001) com página fictícia
  "Área exclusiva para maiores de 18 anos." e aviso explícito de pendências da Fase 5.
- **SDK/widget**: esqueleto explícito — `AgeVerification.start()` retorna erro `nao_implementado`
  (sem mock silencioso de IA).
- **Infra**: `docker-compose.yml` (postgres:16 + api + web + demo, healthchecks), Dockerfiles
  multi-stage, `.env.example`, `.dockerignore`.
- **Docs**: README + ARCHITECTURE (Mermaid), API, INTEGRATION, SECURITY, PRIVACY, BENCHMARKS
  (vazio por design até Fase 6), KNOWN_LIMITATIONS, REGULATORY_REQUIREMENTS, DEMO_GUIDE.

### Evidências (Fase 1)

- `uv sync` + 8 testes pytest (`tests/test_health.py`, `tests/test_config.py`).
- `pnpm -r build` OK (shared-types, sdk, widget, web, demo-client).
- Migração aplicada em PostgreSQL 16 real: tabelas `aplicacoes` e `alembic_version` criadas.
- **Smoke da stack**: `docker compose up -d --build` com os 4 serviços healthy; `GET /api/v1/health`
  → `{"status":"ok",...,"database":"ok"}`; `/docs` → 200; :3000 e :3001 → 200.

## Fases 2 e 3 — Laboratório experimental (o que foi entregue)

### Backend (`apps/api/`)

- **Endpoints** (`presentation/api/v1/laboratorio.py`):
  - `POST /api/v1/laboratorio/face` — campo `file` (JPEG/PNG/WebP, ≤ 8 MB);
  - `POST /api/v1/laboratorio/liveness` — campos repetidos `frames` (8..12), `desafio`
    (`pisque|vire_cabeca|abra_boca`), `frames_intervalo_ms` (100..2000) e opcional `evidencias` (JSON).
  - Erros no contrato do frontend: 422 `{"erro": <codigo>, "detalhe": ...}` e
    503 `{"erro": "modelo_indisponivel", ...}`.
- **Inferência real em CPU, sem mocks** (`infrastructure/ia/`):
  - `detector_facial.py` — YuNet (`face_detection_yunet_2023mar.onnx`, MIT) para bbox + 5 landmarks;
  - `estimador_idade.py` — pacote `age-and-gender>=2.0` (MIT; `age-v1.onnx` CC0 embutido) com
    alinhamento e pós-processamento oficiais; ~9,5 ms/rosto;
  - `anti_spoofing.py` — MiniFASNet V2 (`minifasnet_v2.onnx`, Apache-2.0), crop 2,7× 80×80 BGR
    float32 **0..255** (sem `/255` — ver decisão abaixo), `score_live = p[classe 1]`;
  - `qualidade.py` — nitidez (variância do Laplaciano), iluminação e tamanho do rosto
    (limiares espelhados do gate do navegador: 45..235/255 e `max(110, 18% da largura)`);
  - `analise_temporal.py` — variância de luminosidade, movimento médio, frames úteis e
    heurísticas de fallback (piscadas/cabeça/boca) para quando não há evidências do navegador.
- **Decisão** (`domain/laboratorio.py`): evidências do navegador (478 landmarks + blendshapes)
  têm precedência sobre as heurísticas do servidor; evidências insuficientes nunca aprovam
  (`inconclusivo` em vez de aprovar). Imagens/frames processados em memória e descartados
  (nenhuma persistência — spec §privacidade).
- **Config** (`infrastructure/config.py` + `docker-compose.yml`): `MODELOS_DIR`,
  `QUALIDADE_*` e `LIVENESS_*` expostos como variáveis de ambiente.

### Frontend (`apps/web/` — entregue pelo VGH Engineer/Gemini)

- Rota `/laboratorio` com abas **Estimativa facial** e **Prova de vida**; webcam + MediaPipe
  (FaceDetector BlazeFace + FaceLandmarker com blendshapes) com modelos locais em
  `public/models/` e WASM servido localmente (sem CDN).
- Cliente `lib/api.ts` tipado contra o contrato; erros 422/503 mapeados para mensagens humanas.
- **Evidências do liveness** (ajuste desta rodada): durante a captura acumula `piscadas`
  (borda de `eyeBlink > 0.45`), `boca_aberta` (`jawOpen > 0.35`) e `desvio_horizontal`
  (nariz vs. centro do quadro normalizado pela largura do rosto) e envia no campo opcional
  `evidencias`; sem landmarks, o campo é omitido.

### Infra

- `scripts/download_models.py` baixa YuNet e MiniFASNet com SHA-256 fixado;
  `age-v1.onnx` vem embutido no pacote `age-and-gender` (não é baixado).
- Dockerfile da API executa o download no build e copia `models/` para o runtime.
- `scripts/smoke_laboratorio.py` — smoke E2E contra a stack em execução (reproduzível).

### Evidências (Fases 2 e 3)

- **22 testes pytest passando** (`tests/test_laboratorio.py` com inferência REAL, sem mocks):
  idade em rosto real, sem rosto, entrada inválida, formato não suportado, contagem de frames,
  desafio inválido, sequência real aprovada, ataque impresso reprovado, evidências
  (válidas/malformadas) e OpenAPI.
- **Smoke E2E em Docker** (`uv run python scripts/smoke_laboratorio.py`): **21/21 checagens** —
  face T1 → `experimental`, idade **23** (faixa 18-24, qualidade apta, ~345 ms);
  10 frames reais + evidências → `aprovado_experimental` com **score_live 0.9998**;
  8 frames de ataque impresso (F1) → `reprovado` com **score_live 0.018**;
  arquivo inválido → 422 `imagem_invalida`; 5 frames → 422 `frames_insuficientes`.
- `pnpm --filter @age-verification/web build` exit 0 (após ajuste das evidências).
- Stack completa de pé e healthy (postgres, api, web, demo).

## Decisões relevantes

- Porta do PostgreSQL do projeto: **5434** (evita conflito com `postgres-hestia-condo` em 5432
  e `vgh-auth-gateway-postgres` em 5433).
- Estados da verificação em inglês na API (`approved_experimental`, etc.) conforme exemplo da spec §11;
  nomenclatura de código de negócio em pt-BR.
- Comprovante etário: JWT RS256 com `jti` (Fase 5).
- **Pré-processamento do MiniFASNet validado empiricamente** contra as amostras oficiais do autor
  (`image_T1` real, `image_F1` impresso, `image_F2` tela, com os scores publicados nos `*_result.jpg`):
  entrada **BGR float32 0..255 sem `/255`** e `score_live = p[1]` (classe real, conforme o
  `test.py` oficial). Com `/255` (como afirma o README do espelho HF) o modelo **satura** — rosto
  real, impresso, tela, ruído e zeros produzem logits idênticos. Registrado em
  `infrastructure/ia/anti_spoofing.py` e `models/manifest.json`.
- **EXIF de orientação**: o `cv2.imread` aplica a rotação EXIF por padrão e o PIL não; sem
  `ImageOps.exif_transpose` no decode, fotos de celular entram rotacionadas e o detector não
  encontra o rosto (bug encontrado e corrigido na validação com as amostras T1/F1).
- Deteção no servidor: **YuNet** (MIT, 233 kB) — caixa + 5 landmarks para alimentar o
  alinhamento do `age-and-gender` e o crop do MiniFASNet.

## Fases 4, 5 e 6 — entrega integrada

- Detecção de contorno, correção de perspectiva, RapidOCR em CPU e leitura de RG, CIN e CNH sintéticos. A data é extraída do campo Nascimento e a idade é calculada em anos completos. A comparação individual usa YuNet e SFace em memória. O upload temporário é fechado antes da inferência.
- Aplicações com cadastro, edição e revogação, chaves de API privadas, sessões vinculadas à origem e resultados técnicos mínimos. O motor cobre oito estados. O comprovante RS256 é limitado à aplicação destinatária e o consumo do jti é atômico.
- SDK instalável por script, widget para câmera ou upload, painel de gestão e demonstração com quatro desfechos explícitos e fluxo real de OCR.
- Docker Compose verificado com quatro serviços saudáveis. O build e a checagem de tipos do workspace passaram. Foram executados 40 testes Python e sete E2E Chromium, incluindo OCR de CIN sintético e liberação protegida por comprovante.
- Consulte [Benchmarks](BENCHMARKS.md), [API](API.md) e [Integração](INTEGRATION.md).

## Pendências de homologação

Validação manual com câmera física e avaliação com amostras representativas, inclusive na faixa do limiar etário e em hardware de referência. Os resultados se restringem ao ambiente experimental local.
