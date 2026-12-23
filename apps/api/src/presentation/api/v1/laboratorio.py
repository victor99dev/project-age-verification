"""Endpoints do Laboratório experimental: estimativa facial (Fase 2) e
prova de vida (Fase 3).

Contrato consumido por ``apps/web`` (``lib/api.ts``):

- ``POST /laboratorio/face``      — campo ``file`` (JPEG/PNG/WebP);
- ``POST /laboratorio/liveness``  — campos repetidos ``frames`` (8..12),
  ``desafio``, ``frames_intervalo_ms`` e opcional ``evidencias`` (JSON).

A API é experimental: nenhum resultado aqui aprova verificação etária —
o motor de decisão definitivo é da Fase 5.
"""

from __future__ import annotations

import json
import logging

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool
from starlette.requests import Request

from application.documento import leitura_documental
from application.laboratorio import estimativa_facial, prova_de_vida
from domain.laboratorio import ImagemInvalida, ModeloIndisponivel
from infrastructure.config import get_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/laboratorio", tags=["laboratório"])

_MIN_FRAMES = 8
_MAX_FRAMES = 12
_MIN_INTERVALO_MS = 100
_MAX_INTERVALO_MS = 2000


# ---------------------------------------------------------------------------
# Handlers de erro (formato do contrato: {"erro": <codigo>, "detalhe": <msg>})
# ---------------------------------------------------------------------------


async def tratar_imagem_invalida(_request: Request, erro: ImagemInvalida) -> JSONResponse:
    """422 para qualquer entrada rejeitada pela validação de domínio."""
    return JSONResponse(
        status_code=422,
        content={"erro": erro.codigo, "detalhe": erro.detalhe},
    )


async def tratar_modelo_indisponivel(_request: Request, erro: ModeloIndisponivel) -> JSONResponse:
    """503 quando um modelo de IA está ausente ou falhou no servidor."""
    logger.warning("Modelo de IA indisponível: %s", erro)
    return JSONResponse(
        status_code=503,
        content={"erro": "modelo_indisponivel", "detalhe": str(erro)},
    )


# ---------------------------------------------------------------------------


async def _ler_upload(arquivo: UploadFile, codigo: str) -> bytes:
    """Lê o upload respeitando o limite configurado de tamanho."""
    limite = get_settings().upload_tamanho_max_bytes
    conteudo = await arquivo.read(limite + 1)
    if len(conteudo) > limite:
        raise ImagemInvalida(
            "arquivo_muito_grande",
            f"Arquivo excede o limite de {limite // (1024 * 1024)} MB.",
        )
    if codigo == "imagem_invalida" and not conteudo:
        raise ImagemInvalida("imagem_invalida", "Arquivo vazio.")
    return conteudo


@router.post(
    "/face",
    summary="Estimativa facial experimental (Fase 2)",
    response_description="Idade aparente estimada e qualidade da captura",
)
async def endpoint_estimativa_facial(file: UploadFile = File(...)) -> dict:
    """Estima idade aparente de uma única foto.

    Não persiste a imagem: ela é processada em memória e descartada.
    """
    conteudo = await _ler_upload(file, "imagem_invalida")
    return estimativa_facial(conteudo)


@router.post(
    "/liveness",
    summary="Prova de vida experimental (Fase 3)",
    response_description="Anti-spoofing, análise temporal e conclusão do desafio",
)
async def endpoint_prova_de_vida(
    frames: list[UploadFile] = File(...),
    desafio: str = Form(...),
    frames_intervalo_ms: int = Form(320),
    evidencias: str | None = Form(None),
) -> dict:
    """Avalia uma sequência de frames (8..12) capturados pelo navegador.

    Combina classificação anti-spoofing por frame, métricas temporais e a
    conclusão do desafio ativo (evidências do navegador têm precedência).
    Nenhum frame é armazenado.
    """
    if desafio not in {"pisque", "vire_cabeca", "abra_boca"}:
        raise ImagemInvalida(
            "desafio_invalido",
            f"Desafio '{desafio}' não reconhecido. Use: abra_boca, pisque, vire_cabeca.",
        )
    if len(frames) < _MIN_FRAMES:
        raise ImagemInvalida(
            "frames_insuficientes",
            f"São necessários pelo menos {_MIN_FRAMES} frames; {len(frames)} recebidos.",
        )
    if len(frames) > _MAX_FRAMES:
        raise ImagemInvalida(
            "frames_excedentes",
            f"No máximo {_MAX_FRAMES} frames por sequência; {len(frames)} recebidos.",
        )
    if not _MIN_INTERVALO_MS <= frames_intervalo_ms <= _MAX_INTERVALO_MS:
        raise ImagemInvalida(
            "intervalo_invalido",
            f"frames_intervalo_ms deve estar entre {_MIN_INTERVALO_MS} e {_MAX_INTERVALO_MS}.",
        )

    conteudos = [
        await _ler_upload(frame, "frame_invalido") for frame in frames
    ]

    # Evidências do navegador são JSON serializado; malformadas viram None
    # dentro do caso de uso (o backend cai para os sinais próprios).
    if evidencias is not None:
        try:
            json.loads(evidencias)
        except (json.JSONDecodeError, TypeError):
            evidencias = None

    return prova_de_vida(conteudos, desafio, evidencias)


@router.post(
    "/documento",
    summary="Leitura documental experimental (Fase 4)",
    response_description="OCR, data de nascimento e idade cronológica",
)
async def endpoint_leitura_documental(
    file: UploadFile = File(...), selfie: UploadFile | None = File(None)
) -> dict:
    """Lê um documento (RG, CIN ou CNH) enviado como imagem.

    Detecta o documento, corrige perspectiva, extrai o texto por OCR e a
    data de nascimento. **Não é autenticação**: ver ``limitacao`` na resposta.
    Nada é armazenado.
    """
    try:
        conteudo = await _ler_upload(file, "imagem_invalida")
        comparacao = await _ler_upload(selfie, "imagem_invalida") if selfie else None
    finally:
        await file.close()
        if selfie:
            await selfie.close()
    return await run_in_threadpool(leitura_documental, conteudo, comparacao)
