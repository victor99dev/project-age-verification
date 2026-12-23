# Privacidade

> **Status:** Fase 1 — princípios e desenho (spec §16). Detalhamento operacional nas Fases 2–5.

## Privacy by Design / Privacy by Default

- **Não persistência** de fotografias, documentos ou embeddings biométricos.
- Processamento **temporário**: imagens são eliminadas após a inferência; o banco guarda apenas metadados técnicos da sessão (status, método, tempos, resultado).
- **Auditoria minimizada**: eventos técnicos (identificador da verificação, estado, latência) sem conteúdo sensível.
- **Minimização na resposta à aplicação cliente**: sem nome, CPF, fotografia, data de nascimento ou dados biométricos (spec §11).
- **Sem identificadores universais** que permitam rastrear usuários entre sites (spec §12).
- Logs estruturados com bloqueio de campos sensíveis (`infrastructure/logging.py`).

## Referências legais a considerar (não implementadas nesta POC)

- LGPD (Lei 13.709/2018) — base legal, minimização e direitos do titular.
- ECA Digital (Lei 14.811/2024) e regulamentações da ANPD.
- Consultar fontes oficiais antes de qualquer requisito regulatório específico.

> A POC **não** é apresentada como homologada, certificada ou plenamente adequada à legislação.
