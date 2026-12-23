"""Modelos persistidos (infraestrutura). A lógica de negócio fica fora destas classes."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from infrastructure.database import Base


def _novo_id() -> str:
    return f"app_{uuid.uuid4().hex}"


class Aplicacao(Base):
    """Aplicação cliente registrada na plataforma (site que exige verificação)."""

    __tablename__ = "aplicacoes"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=_novo_id)
    nome: Mapped[str] = mapped_column(String(120), nullable=False)
    # API Key armazenada apenas como hash (nunca em texto puro)
    chave_api_hash: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    chave_api_prefixo: Mapped[str] = mapped_column(String(16), nullable=False)
    dominios_autorizados: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    idade_minima: Mapped[int] = mapped_column(Integer, nullable=False, default=18)
    metodos_permitidos: Mapped[list] = mapped_column(
        JSON, nullable=False, default=lambda: ["facial", "liveness", "documento"]
    )
    expiracao_sessao_minutos: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    criado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )
