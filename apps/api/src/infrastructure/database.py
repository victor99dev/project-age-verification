"""Acesso a banco de dados: engine SQLAlchemy, sessão e checagem de saúde."""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from infrastructure.config import get_settings


class Base(DeclarativeBase):
    """Base declarativa para todos os modelos persistidos."""


def _criar_engine() -> Engine:
    url = get_settings().database_url
    opcoes: dict = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        # SQLite (testes locais): mesma conexão entre threads
        opcoes["connect_args"] = {"check_same_thread": False}
        from sqlalchemy.pool import StaticPool

        opcoes["poolclass"] = StaticPool
    return create_engine(url, **opcoes)


engine = _criar_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Dependência FastAPI fornece uma sessão por requisição."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def banco_disponivel(db: Session) -> bool:
    """Verifica a disponibilidade do banco com uma consulta mínima."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
