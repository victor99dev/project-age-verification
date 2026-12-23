"""Endpoint de saúde: estado da aplicação e do banco de dados."""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from infrastructure.config import get_settings
from infrastructure.database import banco_disponivel, get_db

router = APIRouter()

VERSAO = "0.1.0"


@router.get("/health", summary="Saúde da API")
def health(response: Response, db: Session = Depends(get_db)) -> dict:
    """Retorna 200 quando a API e o banco estão utilizáveis; 503 caso contrário."""
    inicio = time.perf_counter()
    banco_ok = banco_disponivel(db)
    tempo_ms = round((time.perf_counter() - inicio) * 1000, 2)

    if not banco_ok:
        response.status_code = 503

    return {
        "status": "ok" if banco_ok else "degraded",
        "service": "age-verification-api",
        "version": VERSAO,
        "environment": get_settings().api_env,
        "database": "ok" if banco_ok else "unavailable",
        "latency_ms": tempo_ms,
    }
