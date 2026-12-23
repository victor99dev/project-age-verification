"""Qualidade da captura medida no servidor (espelha o gate do navegador).

O frontend já bloqueia rosto ausente/múltiplo, escuridão, excesso de brilho e
rosto pequeno antes de enviar; o backend recalcula de forma independente
(backend decide) e acrescenta a **nitidez** (variância do Laplaciano), que o
não navegador não avalia. Os limiares de iluminação e tamanho são os mesmos
do ``avaliarQualidadePreliminar`` de ``apps/web`` para não haver divergência
de parede entre as duas verificações.
"""

from __future__ import annotations

import cv2
import numpy as np

from domain.laboratorio import RostoDetecado


def tamanho_minimo_rosto(largura_imagem: int, base_px: int) -> int:
    """Regra espelhada do frontend: ``max(base, 18% da largura)``."""
    return max(base_px, round(largura_imagem * 0.18))


def avaliar_qualidade(
    imagem_bgr: np.ndarray,
    rosto: RostoDetecado,
    *,
    base_tamanho_px: int,
    nitidez_min: float,
    iluminacao_min: int,
    iluminacao_max: int,
) -> dict:
    """Retorna o dict ``qualidade`` do contrato do endpoint de estimativa."""
    altura, largura = imagem_bgr.shape[:2]
    recorte = imagem_bgr[rosto.topo : rosto.topo + rosto.altura, rosto.esquerda : rosto.esquerda + rosto.largura]
    if recorte.size == 0:
        return {
            "apto": False,
            "nitidez": 0.0,
            "iluminacao": 0.0,
            "tamanho_rosto_px": 0,
            "motivo": "Não foi possível avaliar o recorte do rosto.",
        }

    cinza = cv2.cvtColor(recorte, cv2.COLOR_BGR2GRAY)
    nitidez = float(cv2.Laplacian(cinza, cv2.CV_64F).var())
    iluminacao = float(cinza.mean())
    tamanho = int(min(rosto.largura, rosto.altura))

    motivo: str | None = None
    if iluminacao < iluminacao_min:
        motivo = "Ambiente muito escuro. Melhore a iluminação frontal."
    elif iluminacao > iluminacao_max:
        motivo = "Excesso de brilho/estouro de luz. Evite luz direta atrás ou na câmera."
    elif tamanho < tamanho_minimo_rosto(largura, base_tamanho_px):
        motivo = "Aproxime o rosto da câmera para melhorar a leitura."
    elif nitidez < nitidez_min:
        motivo = "Imagem pouco nítida. Evite movimento e mantenha o foco."

    return {
        "apto": motivo is None,
        "nitidez": round(nitidez, 2),
        "iluminacao": round(iluminacao, 2),
        "tamanho_rosto_px": tamanho,
        "motivo": motivo,
    }
