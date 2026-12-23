"""OCR de documentos com RapidOCR (PP-OCRv6 em ONNX, CPU, Apache-2.0).

Os três modelos (det/cls/rec) vêm embutidos no pacote PyPI ``rapidocr`` e são
carregados na primeira chamada; a instância é cacheada porque a inicialização
custa ~1 s. Nada é persistido: a imagem entra em memória e sai como texto.
"""

from __future__ import annotations

import logging
import threading

import numpy as np

from domain.laboratorio import ModeloIndisponivel

logger = logging.getLogger(__name__)

_MODELO_NOME = "rapidocr-pp-ocrv6"

_engine = None
_lock = threading.Lock()


def nome_modelo() -> str:
    return _MODELO_NOME


def _obter_engine():
    global _engine
    with _lock:
        if _engine is None:
            try:
                from rapidocr import RapidOCR

                _engine = RapidOCR()
            except Exception as erro:
                raise ModeloIndisponivel(
                    f"Modelo OCR indisponível (RapidOCR): {erro}"
                ) from erro
        return _engine


def ler_texto(imagem: str | np.ndarray) -> tuple[list[str], list[float]]:
    """Executa o OCR e retorna ``(linhas, confiancas)`` por bloco de texto.

    Aceita caminho de arquivo ou array BGR em memória (nenhum arquivo
    temporário é criado). Linhas vazias são descartadas. Levanta
    ``ModeloIndisponivel`` se o motor não carregar.
    """
    engine = _obter_engine()
    try:
        with _lock:
            resultado = engine(imagem)
    except Exception as erro:
        raise ModeloIndisponivel(f"Falha na inferência de OCR: {erro}") from erro

    if resultado is None:
        return [], []

    txts = list(getattr(resultado, "txts", None) or [])
    scores = list(getattr(resultado, "scores", None) or [])
    linhas: list[str] = []
    confiancas: list[float] = []
    for texto, score in zip(txts, scores, strict=False):
        limpo = str(texto).strip()
        if limpo:
            linhas.append(limpo)
            confiancas.append(float(score))
    return linhas, confiancas
