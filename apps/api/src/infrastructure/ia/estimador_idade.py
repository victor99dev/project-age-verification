"""Estimativa de idade aparente com o pacote ``age-and-gender`` (MIT, CC0).

O pacote embute exatamente o ``age-v1.onnx`` escolhido em
``docs/MODEL_SELECTION.md`` e executa o alinhamento oficial (preditor dlib de
5 pontos, chip 64x64 com padding 0,2) e o pós-processamento legado (média das
81 classes com pesos ``0.25, 1..80``). Reimplementar isso manualmente só
introduziria divergência — por isso delegamos ao pacote.

O modelo também calcula gênero internamente; não o expomos (minimização de
dados: o Laboratório responde apenas idade aparente).
"""

from __future__ import annotations

import threading
from typing import TYPE_CHECKING

import cv2
import numpy as np

from domain.laboratorio import ModeloIndisponivel, RostoDetecado

if TYPE_CHECKING:  # pragma: no cover
    from age_and_gender import AgeAndGender

_MODELO_NOME = "age-v1.onnx"

# Margem ao redor da caixa do YuNet antes de passar o recorte ao preditor de
# landmarks do pacote (tolerância documentada em predict_face).
_MARGEM_RECORTE = 0.15

_modelo: AgeAndGender | None = None
_lock = threading.Lock()


def nome_modelo() -> str:
    return _MODELO_NOME


def _obter_modelo() -> AgeAndGender:
    global _modelo
    with _lock:
        if _modelo is None:
            try:
                from age_and_gender import AgeAndGender

                _modelo = AgeAndGender()
            except Exception as erro:  # FileNotFoundError/ValueError de recursos
                raise ModeloIndisponivel(
                    f"Modelo de estimativa de idade indisponível: {erro}"
                ) from erro
        return _modelo


def estimar_idade(imagem_bgr: np.ndarray, rosto: RostoDetecado) -> tuple[float, int]:
    """Retorna ``(idade_aparente, confianca_percentual)`` para um rosto.

    Levanta ``ModeloIndisponivel`` se os recursos do pacote não carregarem.
    """
    altura, largura = imagem_bgr.shape[:2]
    margem_x = int(rosto.largura * _MARGEM_RECORTE)
    margem_y = int(rosto.altura * _MARGEM_RECORTE)
    esquerda = max(0, rosto.esquerda - margem_x)
    topo = max(0, rosto.topo - margem_y)
    direita = min(largura - 1, rosto.esquerda + rosto.largura + margem_x)
    inferior = min(altura - 1, rosto.topo + rosto.altura + margem_y)

    if direita - esquerda < 2 or inferior - topo < 2:
        raise ModeloIndisponivel("Recorte do rosto degenerado para estimativa de idade.")

    recorte_rgb = cv2.cvtColor(imagem_bgr[topo:inferior, esquerda:direita], cv2.COLOR_BGR2RGB)
    try:
        resultado = _obter_modelo().predict_face(recorte_rgb)
    except ModeloIndisponivel:
        raise
    except Exception as erro:
        raise ModeloIndisponivel(f"Falha na inferência de idade: {erro}") from erro

    idade = resultado["age"]
    return float(idade["value"]), int(idade["confidence"])
