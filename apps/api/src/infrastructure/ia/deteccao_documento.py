"""Detecção de documento e correção de perspectiva (OpenCV clássico).

Abordagem sem modelo adicional (spec §9): busca o maior quadrilátero da
imagem (contorno com 4 vértices e área relevante) e aplica ``warpPerspective``
para endireitar. Sem quadrilátero plausível, a imagem é usada como está e
``perspectiva_corrigida`` vem ``False`` — o sinal é reportado, não fabricado.
"""

from __future__ import annotations

import cv2
import numpy as np

# Área mínima do contorno, em fração da imagem, para valer como documento.
_FRACAO_AREA_MINIMA = 0.20
# Quantidade de vértices do approxPolyDP.
_QTD_VERTICES = 4
# Margem de erro do approxPolyDP (fração do perímetro).
_EPSILON = 0.02


def detectar_e_endireizar(imagem_bgr: np.ndarray) -> tuple[np.ndarray, bool, bool]:
    """Retorna ``(imagem, documento_detectado, perspectiva_corrigida)``."""

    escala = min(1.0, 1600 / max(imagem_bgr.shape[:2]))
    if escala < 1.0:
        imagem_bgr = cv2.resize(imagem_bgr, None, fx=escala, fy=escala, interpolation=cv2.INTER_AREA)

    altura, largura = imagem_bgr.shape[:2]
    area_total = float(altura * largura)

    cinza = cv2.cvtColor(imagem_bgr, cv2.COLOR_BGR2GRAY)
    # Suaviza ruído de textura preservando bordas do documento.
    suave = cv2.GaussianBlur(cinza, (5, 5), 0)
    bordas = cv2.Canny(suave, 50, 150)
    # Fecha pequenos buracos nas bordas do documento.
    bordas = cv2.dilate(bordas, np.ones((3, 3), np.uint8), iterations=2)

    contornos, _ = cv2.findContours(bordas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contornos = sorted(contornos, key=cv2.contourArea, reverse=True)[:10]

    for contorno in contornos:
        area = cv2.contourArea(contorno)
        if area < _FRACAO_AREA_MINIMA * area_total:
            break  # ordenados por área: os próximos são menores ainda
        perimetro = cv2.arcLength(contorno, True)
        aproximado = cv2.approxPolyDP(contorno, _EPSILON * perimetro, True)
        if len(aproximado) == _QTD_VERTICES and cv2.isContourConvex(aproximado):
            pontos = _ordenar_pontos(aproximado.reshape(4, 2).astype(np.float32))
            dimensoes = _dimensoes_destino(pontos)
            if dimensoes is None or len(np.unique(pontos, axis=0)) != 4:
                continue
            w, h = dimensoes
            destino = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
            matriz = cv2.getPerspectiveTransform(pontos, destino)
            endireitada = cv2.warpPerspective(
                imagem_bgr,
                matriz,
                dimensoes,
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
            if endireitada.size == 0:
                continue
            return endireitada, True, True

    # Sem quadrilátero plausível: usa a imagem como está.
    return imagem_bgr, False, False


def _ordenar_pontos(pontos: np.ndarray) -> np.ndarray:
    """Ordena como (sup-esq, sup-dir, inf-dir, inf-esq) — convenção do warp."""
    soma = pontos.sum(axis=1)
    diferenca = np.diff(pontos, axis=1).ravel()
    return np.array(
        [
            pontos[np.argmin(soma)],
            pontos[np.argmin(diferenca)],
            pontos[np.argmax(soma)],
            pontos[np.argmax(diferenca)],
        ],
        dtype=np.float32,
    )


def _dimensoes_destino(pontos: np.ndarray) -> tuple[int, int] | None:
    """Largura/altura do retângulo de destino (maior lado superior/inferior)."""
    largura = max(
        np.linalg.norm(pontos[1] - pontos[0]),
        np.linalg.norm(pontos[3] - pontos[2]),
    )
    altura = max(
        np.linalg.norm(pontos[3] - pontos[0]),
        np.linalg.norm(pontos[2] - pontos[1]),
    )
    if largura < 50 or altura < 50:
        return None
    return int(round(largura)), int(round(altura))
