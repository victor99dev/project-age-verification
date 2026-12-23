"""Estados possíveis de uma verificação de idade (motor de decisão)."""

from __future__ import annotations

from enum import StrEnum


class StatusVerificacao(StrEnum):
    """Estados do ciclo de vida de uma sessão de verificação (spec §10)."""

    PENDENTE = "pending"
    PROCESSANDO = "processing"
    APROVADO_EXPERIMENTAL = "approved_experimental"
    REPROVADO = "rejected"
    INCONCLUSIVO = "inconclusive"
    EXPIRADO = "expired"
    CANCELADO = "cancelled"
    ERRO = "error"


class MetodoVerificacao(StrEnum):
    """Métodos de evidência aceitos pela plataforma."""

    FACIAL = "facial"
    LIVENESS = "liveness"
    DOCUMENTO = "documento"
