"""Logs estruturados (JSON) — sem dados sensíveis por padrão."""

from __future__ import annotations

import json
import logging
import sys
from datetime import UTC, datetime

# Campos que jamais devem aparecer em logs
_CAMPOS_PROTEGIDOS = {
    "senha",
    "password",
    "token",
    "api_key",
    "authorization",
    "cpf",
    "documento",
    "imagem",
    "foto",
    "embedding",
    "comprovante_jwt",
}


class FormatadorJson(logging.Formatter):
    """Formatador JSON com timestamp ISO-8601 e campos extras."""

    def format(self, record: logging.LogRecord) -> str:
        dados: dict = {
            "timestamp": datetime.now(UTC).isoformat(),
            "nivel": record.levelname,
            "logger": record.name,
            "mensagem": record.getMessage(),
        }
        extras = getattr(record, "extras", None)
        if isinstance(extras, dict):
            for chave, valor in extras.items():
                if chave.lower() not in _CAMPOS_PROTEGIDOS:
                    dados[chave] = valor
        if record.exc_info:
            dados["excecao"] = self.formatException(record.exc_info)
        return json.dumps(dados, ensure_ascii=False, default=str)


def configurar_logging(nivel: str = "INFO") -> None:
    """Configura o logger raiz com saída JSON estruturada em stdout."""
    raiz = logging.getLogger()
    raiz.setLevel(nivel.upper())
    # Remove handlers duplicados (reload do uvicorn)
    for handler in list(raiz.handlers):
        raiz.removeHandler(handler)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(FormatadorJson())
    raiz.addHandler(handler)


def log_evento(logger: logging.Logger, mensagem: str, **extras: object) -> None:
    """Registra um evento estruturado sem expor dados sensíveis."""
    logger.info(mensagem, extra={"extras": extras})
