"""Rotas v1 da API."""

from fastapi import APIRouter

from presentation.api.v1 import health, laboratorio, verificacoes

router = APIRouter()
router.include_router(health.router, tags=["saúde"])
router.include_router(laboratorio.router)
router.include_router(verificacoes.router)
