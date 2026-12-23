from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON

from infrastructure.database import Base


class Verificacao(Base):
    __tablename__ = "verificacoes"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    aplicacao_id: Mapped[str] = mapped_column(ForeignKey("aplicacoes.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64))
    origin: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(32))
    idade_minima: Mapped[int]
    metodos: Mapped[list] = mapped_column(JSON)
    evidencias: Mapped[dict] = mapped_column(JSON)
    criada_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expira_em: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    processamento_ms: Mapped[float]
    jti: Mapped[str | None] = mapped_column(String(64), unique=True)
    emitido_em: Mapped[int | None]
    consumido: Mapped[bool]

