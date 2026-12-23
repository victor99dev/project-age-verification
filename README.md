# 🪪 | Age Verification

## 💻 | Projeto de estudo sobre verificação de idade na web

Fiz este projeto para estudar como funciona a aferição etária em aplicações web. Montei uma prova de conceito com um laboratório para testar cada método e um site demonstrativo para acompanhar o fluxo completo, da captura à decisão da API.

- Testar a estimativa de idade pela webcam e a prova de vida.
- Extrair a data de nascimento de RG, CIN e CNH com OCR.
- Explorar como a API combina as evidências e decide se o limiar etário foi atingido.
- Integrar o fluxo a um site de exemplo usando um SDK e um widget.

A estimativa facial indica uma faixa etária provável. A avaliação do estudo se limita às amostras e aos cenários descritos abaixo.

## ⚙️ | API e aplicações

### ✔️ | Tecnologias

- Python 3.12, FastAPI, SQLAlchemy e Alembic.
- PostgreSQL 16 e Docker Compose.
- Node.js 22+, pnpm, TypeScript, React, Vite e Tailwind CSS.
- ONNX Runtime em CPU, MediaPipe no navegador via WebAssembly e RapidOCR.

### 📁 | Uma breve visão do projeto

Organizei a API em quatro camadas, seguindo Clean Architecture. Assim, consigo testar as regras de decisão do domínio separadas do HTTP, do banco e dos modelos.

| Camada | Responsabilidade |
| --- | --- |
| `domain` | Define entidades, estados e regras de decisão. |
| `application` | Orquestra a análise facial, a leitura documental e a avaliação das evidências. |
| `infrastructure` | Integra PostgreSQL, SQLAlchemy e os modelos de inferência em CPU. |
| `presentation` | Valida a entrada HTTP e expõe as rotas FastAPI. |

O dashboard tem um laboratório para testar cada método e um painel para gerenciar aplicações e sessões. O laboratório usa MediaPipe e WebAssembly para analisar a captura no navegador. O widget envia as evidências à API, que executa a inferência e determina o resultado.

```mermaid
flowchart LR
    Painel["Dashboard e laboratório"] --> API["FastAPI"]
    Site["Site cliente"] --> SDK["SDK e widget"]
    SDK -->|"Sessão e evidências"| API
    Servidor["Backend do site cliente"] -->|"Sessão, resultado e comprovante"| API
    API --> Aplicacao["Casos de uso"]
    Aplicacao --> Dominio["Regras de decisão"]
    Aplicacao --> Modelos["Modelos locais em CPU"]
    API --> Banco[("PostgreSQL")]
```

```text
age-verification/
├── apps/
│   ├── api/
│   │   └── src/
│   │       ├── domain/
│   │       ├── application/
│   │       ├── infrastructure/
│   │       └── presentation/
│   ├── web/
│   └── demo-client/
├── packages/
│   ├── shared-types/
│   ├── verification-sdk/
│   └── verification-widget/
├── models/
├── infrastructure/
└── scripts/
```

### 🧠 | Modelos usados no estudo

| Etapa | Modelo | Função |
| --- | --- | --- |
| Pré-análise no laboratório | MediaPipe BlazeFace e Face Landmarker | Detectam o rosto e extraem pontos faciais no navegador. |
| Estimativa facial | OpenCV YuNet e `age-v1.onnx` | Localizam o rosto e estimam a idade aparente após o alinhamento. |
| Prova de vida | MiniFASNet V2 e análise temporal | Combinam sinais de apresentação com evidências de movimento em uma sequência de quadros. |
| Leitura de documento | RapidOCR | Lê o campo de nascimento em amostras de RG, CIN e CNH após a correção de perspectiva. |
| Comparação facial opcional | OpenCV SFace | Compara a selfie com o retrato do documento. |

O build da API prepara os pesos de YuNet, MiniFASNet e SFace com verificação de integridade. O modelo de idade e o OCR vêm com suas dependências Python. O manifesto registra fontes, licenças, hashes e ressalvas sobre os pesos. [Manifesto de modelos](models/manifest.json)

### ⌨️ | Comandos

Na raiz do projeto, copie o arquivo de ambiente e suba os serviços com Docker Compose.

| Ambiente | Comando para criar o `.env` |
| --- | --- |
| Windows PowerShell | `Copy-Item .env.example .env` |
| Linux ou macOS | `cp .env.example .env` |

```bash
docker compose up --build -d --wait
```

Os scripts `.\scripts\setup.ps1` e `./scripts/setup.sh` também preparam e sobem o ambiente. Use `-Dev` no PowerShell ou `--dev` no Bash para preparar o `.env` e instalar as dependências TypeScript.

Para desenvolver com recarga automática, execute os comandos em terminais separados.

| Diretório | Comando | Descrição |
| --- | --- | --- |
| Raiz | `docker compose up -d postgres` | Inicia o PostgreSQL na porta local 5434. |
| `apps/api` | `uv sync --extra dev`, `uv run python scripts/download_models.py`, `uv run alembic upgrade head` e `uv run uvicorn presentation.main:app --reload --port 8000` | Instala as dependências, prepara os modelos, aplica as migrações e inicia a API. |
| Raiz | `pnpm install` e `pnpm dev` | Instala as dependências e inicia as interfaces web. |

## 📝 | Usando a aplicação

| Serviço | Acesso |
| --- | --- |
| Dashboard e laboratório | [localhost:3000](http://localhost:3000) |
| Site demonstrativo | [localhost:3001](http://localhost:3001) |
| API | [localhost:8000](http://localhost:8000) |
| Swagger | [localhost:8000/docs](http://localhost:8000/docs) |

No dashboard, abra o laboratório para testar a estimativa facial, a prova de vida ou o OCR. A gestão de aplicações usa a chave administrativa `DASHBOARD_ADMIN_KEY` configurada no Compose. Ao executar a API diretamente, defina essa variável no ambiente do processo para usar o painel de gestão.

No site demonstrativo, **Usar câmera ou documento** abre o widget com uma sessão real. Para testar OCR, use os documentos sintéticos disponíveis no repositório. **Aprovação**, **Reprovação**, **Inconclusivo** e **Sessão expirada** exercitam os desfechos do motor com evidências sintéticas. [Amostras de teste](apps/api/tests/fixtures)

### 🌐 | Endpoints

As rotas abaixo usam o prefixo `/api/v1`. Os esquemas de requisição e resposta estão no [Swagger](http://localhost:8000/docs).

| Método | Rota | Acesso | Finalidade |
| --- | --- | --- | --- |
| GET | `/health` | Local | Estado da API e do banco. |
| POST, GET | `/aplicacoes` | `X-Admin-Key` | Cadastra ou lista aplicações. |
| PUT, DELETE | `/aplicacoes/{id}` | `X-Admin-Key` | Edita ou revoga uma aplicação. |
| GET | `/verificacoes`, `/painel/indicadores`, `/painel/configuracoes` | `X-Admin-Key` | Sessões recentes, métricas e configuração. |
| POST | `/verificacoes` | `X-API-Key` | Cria uma sessão vinculada à origem do site. |
| GET | `/verificacoes/{id}`, `/verificacoes/{id}/resultado` | Sessão Bearer ou `X-API-Key` | Consulta o estado ou resultado da sessão. |
| POST | `/verificacoes/{id}/face`, `/verificacoes/{id}/liveness`, `/verificacoes/{id}/documento` | Sessão Bearer ou `X-API-Key` | Envia evidências em multipart. |
| POST | `/verificacoes/{id}/finalizar`, `/verificacoes/{id}/cancelar` | Sessão Bearer ou `X-API-Key` | Registra a decisão ou cancela a sessão. |
| GET | `/verificacoes/{id}/comprovante` | `X-API-Key` | Emite o comprovante para uma sessão aprovada. |
| POST | `/comprovantes/validar` | `X-API-Key` | Valida e consome o comprovante em uma única operação. |
| GET | `/comprovantes/chave-publica` | Local | Retorna a chave pública em PEM. |
| POST | `/laboratorio/face`, `/laboratorio/liveness`, `/laboratorio/documento` | Local | Executa cada análise isoladamente. |

Os uploads aceitam JPEG, PNG ou WebP, com limite padrão de 8 MB por arquivo. A estimativa facial recebe `file`. O OCR recebe `file` e uma `selfie` opcional. A prova de vida recebe de 8 a 12 campos `frames` e o campo `desafio`.

Uma sessão começa em `pending` e pode passar por `processing`. Os estados finais são `approved_experimental`, `rejected`, `inconclusive`, `expired`, `cancelled` e `error`. O resultado inclui o limiar aplicado, o método e os campos `environment: "sandbox"` e `certified: false`.

## 🔌 | Integração com o SDK

1. Cadastre a aplicação no painel de **Gestão** e informe a origem completa do site, com protocolo e porta quando aplicável. Inclua a mesma origem em `API_CORS_ORIGINS` e guarde a API Key exibida no cadastro no backend do site.
2. No seu backend, chame `POST /api/v1/verificacoes` com `X-API-Key` e o JSON `{"origin":"http://localhost:3001"}`. Associe o `verificationId` retornado à sessão do usuário no seu backend e entregue o `sessionToken` ao navegador.
3. Carregue o bundle servido pelo dashboard via Docker e chame `abrirVerificacao` com o token de sessão. A câmera exige permissão e um contexto seguro, como HTTPS ou localhost.
4. Implemente `POST /api/verificacao/concluir` no backend do seu site. Recupere o `verificationId` associado à sessão do usuário, consulte `GET /api/v1/verificacoes/{id}/resultado` com a API Key e confirme o estado `approved_experimental`. Solicite o comprovante em `GET /api/v1/verificacoes/{id}/comprovante` e envie o JSON `{"token":"<comprovante>"}` a `POST /api/v1/comprovantes/validar` com a mesma chave. Libere o acesso somente quando a validação retornar `valid: true`.

```html
<script src="http://localhost:3000/sdk/age-verification.js"></script>
<script>
  function abrirVerificacao(sessionToken) {
    AgeVerification.start({
      sessionToken,
      baseUrl: "http://localhost:8000",
      onComplete: async ({ result, reason }) => {
        if (result?.status !== "approved_experimental") {
          console.info(result?.status ?? reason);
          return;
        }

        try {
          const resposta = await fetch("/api/verificacao/concluir", { method: "POST" });
          if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
        } catch (erro) {
          console.error("Falha ao confirmar a verificação.", erro);
        }
      },
      onError: ({ message }) => console.error(message),
    });
  }
</script>
```

O callback do widget sinaliza o término do fluxo. A autorização acontece no backend do site. A API emite comprovantes JWT com prazo de expiração, vinculados à aplicação destinatária e com consumo único. A chave de assinatura do ambiente local é efêmera, então reiniciar a API invalida os comprovantes anteriores.

## 📊 | Benchmarks em CPU

Medição registrada em 22/12/2026 no Docker Desktop com Windows 11 e Intel Core i7-10700K a 3,80 GHz. A API rodou em um contêiner Linux, com inferência em CPU e acesso por HTTP local. Cada cenário teve uma chamada de aquecimento e dez amostras sequenciais. Os tempos da API incluem pré-processamento e inferência, com p95 calculado pelo método nearest rank. O p50 HTTP mede a requisição inteira.

| Operação | Média API (ms) | p50 API (ms) | p95 API (ms) | p50 HTTP (ms) |
| --- | ---: | ---: | ---: | ---: |
| Estimativa facial | 17,47 | 17,27 | 19,05 | 20,02 |
| Prova de vida com 10 quadros | 120,26 | 119,37 | 130,71 | 126,51 |
| OCR de CIN | 359,27 | 354,22 | 375,68 | 358,61 |
| OCR e comparação com SFace | 435,01 | 431,19 | 454,28 | 435,62 |

- **Documentos sintéticos** — a API leu o tipo e a idade nas amostras de RG, CIN e CNH após a correção de perspectiva.
- **Concorrência** — quatro requisições simultâneas de OCR terminaram em 3.099,90 ms no total, com p50 HTTP de 2.565,42 ms. A instância compartilhada do OCR atende uma inferência por vez.
- **Primeiro uso** — em um contêiner novo com rede desabilitada, a estimativa facial levou 359,01 ms, a prova de vida 130,31 ms e o OCR 1.317,32 ms. A primeira comparação SFace após o aquecimento do OCR levou 952,39 ms. As medições incluem a carga dos modelos, e o cenário de prova de vida com quadros repetidos retornou inconclusivo.
- **Memória** — uma leitura pontual do contêiner com OCR carregado registrou 407,6 MiB.

Para repetir a medição de latência, inicie o Compose e rode na raiz do projeto.

```bash
uv run --project apps/api --extra dev python apps/api/scripts/benchmark_cpu.py --samples 10
```

O cenário de prova de vida usa quadros de teste para medir a inferência e a resposta do endpoint. Acurácia por grupo demográfico, desempenho perto do limiar de idade e capacidade sustentada em outras máquinas seguem sem medição neste ensaio.

## 🧪 | Testes

| Diretório | Comando | Cobertura |
| --- | --- | --- |
| `apps/api` | `uv run --extra dev pytest` | Configuração, rotas, inferência e regras do fluxo de verificação. |
| Raiz | `pnpm typecheck` | Checagem de tipos das interfaces e dos pacotes. |
| Raiz | `pnpm exec playwright install chromium`, depois `pnpm test:e2e` | Navegação no dashboard e no site demonstrativo com o Compose em execução. |

## 🔒 | Privacidade e limitações

- As imagens, os documentos e os vetores faciais são processados temporariamente. O banco guarda os metadados da sessão e a resposta ao site inclui apenas o resultado técnico da verificação.
- As chaves de aplicação são armazenadas como hash. As sessões têm prazo de expiração, limite de criação por aplicação e vínculo com a origem autorizada.
- O OCR lê campos do documento. A autenticidade do documento e a identidade da pessoa ficam fora do escopo validado. A comparação facial opcional mede similaridade.
- A prova de vida foi avaliada em amostras controladas. Máscaras tridimensionais, deepfakes, injeção de vídeo e calibração com uma amostra representativa ficam fora da cobertura validada.
- A prova de conceito é experimental e o estudo não inclui certificação, homologação ou avaliação de conformidade regulatória.

## 👨‍💻 | Meus links

- [GitHub](https://github.com/torugo99)
- [LinkedIn](https://www.linkedin.com/in/victor-hugo99/)

## 📄 | Licença

Licença do projeto a definir. Consulte as licenças e ressalvas dos modelos antes de redistribuir os pesos. [Manifesto de modelos](models/manifest.json)
