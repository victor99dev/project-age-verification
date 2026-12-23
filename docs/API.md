# API de verificação etária

A API usa JSON, com OpenAPI em /openapi.json e documentação interativa em /docs. O prefixo das rotas é /api/v1. Sessões e resultados têm Cache-Control no-store.

| Método e rota | Acesso | Finalidade |
| --- | --- | --- |
| GET /health | Local | Estado da API e do banco |
| POST, GET /aplicacoes | X-Admin-Key | Criar e listar aplicações. A API Key aparece na criação |
| PUT, DELETE /aplicacoes/{id} | X-Admin-Key | Editar ou revogar uma aplicação |
| POST /verificacoes | X-API-Key | Criar sessão vinculada à origin autorizada e retornar sessionToken |
| GET /verificacoes | X-Admin-Key | Consultar sessões recentes e resultados técnicos mínimos |
| GET /verificacoes/{id}, /resultado | Bearer da sessão ou X-API-Key | Consultar estado, métodos, prazo ou resultado |
| POST /verificacoes/{id}/face | Bearer da sessão ou X-API-Key | Upload multipart de file |
| POST /verificacoes/{id}/liveness | Bearer da sessão ou X-API-Key | Multipart com 8 a 12 campos frames e desafio |
| POST /verificacoes/{id}/documento | Bearer da sessão ou X-API-Key | Multipart com file e selfie opcional |
| POST /verificacoes/{id}/finalizar, /cancelar | Bearer da sessão ou X-API-Key | Decisão final sobre as evidências ou cancelamento |
| GET /verificacoes/{id}/comprovante | X-API-Key | Emitir comprovante de aprovação experimental |
| POST /comprovantes/validar | X-API-Key | Validar e consumir o JWT enviado em token |
| GET /comprovantes/chave-publica | Local | Chave pública PEM |
| GET /painel/indicadores, /painel/configuracoes | X-Admin-Key | Métricas e configuração técnica |
| POST /laboratorio/face, /liveness, /documento | Local | Análise experimental com amostras autorizadas |

As extensões aceitas são JPEG, PNG e WebP, verificadas pela decodificação do conteúdo. A configuração padrão limita uploads a 8 MB por arquivo. O OCR não transfere nome, CPF ou data de nascimento à aplicação cliente. O laboratório local exibe resultados técnicos para amostras autorizadas.

O resultado contém verificationId, status, ageThreshold, thresholdMet, method, environment e certified. Estados possíveis são pending, processing, approved_experimental, rejected, inconclusive, expired, cancelled e error. A API responde 503 quando um modelo necessário está indisponível. Evidência ambígua, contraditória ou insuficiente não autoriza acesso. O serviço está restrito ao ambiente experimental.

