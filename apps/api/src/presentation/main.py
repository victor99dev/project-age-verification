"""Factory da aplicação FastAPI."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from domain.laboratorio import ImagemInvalida, ModeloIndisponivel
from infrastructure.config import get_settings
from infrastructure.logging import configurar_logging
from presentation.api.v1 import router as v1_router
from presentation.api.v1.laboratorio import (
    tratar_imagem_invalida,
    tratar_modelo_indisponivel,
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Cria a aplicação com CORS restritivo e rotas v1 montadas."""
    settings = get_settings()
    configurar_logging(settings.log_level)

    app = FastAPI(
        title="Age Verification API",
        version="0.1.0",
        description=(
            "API da POC de aferição etária. "
            "Experimenta e não certificada — consulte docs/KNOWN_LIMITATIONS.md."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    @app.middleware("http")
    async def limitar_upload(request: Request, call_next):
        if request.headers.get("Content-Type", "").lower().startswith("multipart/form-data"):
            length = request.headers.get("Content-Length", "")
            count = 12 if request.url.path.endswith("/liveness") else 2
            limit = count * settings.upload_tamanho_max_bytes + 65536
            if not length.isascii() or not length.isdecimal() or len(length) > 10:
                return JSONResponse({"erro": "tamanho_ausente"}, status_code=411)
            if int(length) > limit:
                return JSONResponse({"erro": "arquivo_muito_grande"}, status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Admin-Key"],
    )

    @app.get("/", include_in_schema=False)
    def raiz() -> dict:
        return {"service": "age-verification-api", "docs": "/docs", "health": "/api/v1/health"}

    app.include_router(v1_router, prefix="/api/v1")

    # Erros do Laboratório no formato do contrato do frontend
    # ({"erro": <codigo>, "detalhe": <msg>}): 422 entrada, 503 modelo.
    app.add_exception_handler(ImagemInvalida, tratar_imagem_invalida)
    app.add_exception_handler(ModeloIndisponivel, tratar_modelo_indisponivel)

    logger.info("API iniciada", extra={"extras": {"ambiente": settings.api_env}})
    return app


app = create_app()
