# Segurança

> **Status:** Fase 1 — controles iniciais. Será ampliado nas Fases 3–6 (spec §16).

## Controles já implementados

- **CORS restritivo**: apenas origens configuradas em `API_CORS_ORIGINS` (dashboard :3000 e demo :3001 por padrão); `allow_credentials = false`.
- **API Key por aplicação**: armazenada apenas como hash (`aplicacoes.chave_api_hash`), com prefixo para exibição.
- **Logs estruturados sem dados sensíveis**: `infrastructure/logging.py` bloqueia campos como senha, token, CPF, documento, imagem e embedding.
- **Configuração de segredos por variáveis de ambiente** (`.env` não versionado; `.env.example` versionado).
- **Migrações versionadas** e usuário não-root no container da API.

## Previstos (Fases 2–6)

- Rate limiting por sessão e por aplicação.
- Validação de uploads (tipo, tamanho, saneamento) e eliminação imediata de arquivos temporários.
- Timeout e limite de concorrência de inferência.
- Validação de origem das sessões (domínios autorizados por aplicação).
- JWT assimétrico (RS256) com `jti` e expiração para o comprovante etário.
- Autorização sempre no servidor; isolamento entre aplicações.
- Referências: OWASP ASVS/API Security, LGPD, ECA Digital.

> Esta POC **não** é uma implementação homologada de segurança. Ver [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md).
