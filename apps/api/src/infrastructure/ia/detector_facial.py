"""Detecção facial no servidor com YuNet (OpenCV Zoo, licença MIT).

O mesmo detector alimenta a estimativa de idade (caixa para o alinhamento do
pacote ``age-and-gender``) e a prova de vida (caixa para o recorte 2,7x do
MiniFASNet). Sessão criada sob demanda e reutilizada; ``detect`` roda sob lock
porque objetos do OpenCV DNN não são garantidamente thread-safe.
"""

from __future__ import annotations

import threading
from pathlib import Path

import cv2
import numpy as np

from domain.laboratorio import ModeloIndisponivel, RostoDetecado

# score 0.6: mesmo limiar do exemplo oficial do YuNet; NMS 0.3; 5000 candidatos.
_SCORE_MINIMO = 0.6
_NMS = 0.3
_TOP_K = 5000

_instancias: dict[str, DetectorFacial] = {}
_instancias_lock = threading.Lock()


class DetectorFacial:
    """Wrapper do ``cv2.FaceDetectorYN`` com cache de instância por caminho."""

    def __init__(self, caminho_modelo: str | Path) -> None:
        caminho = Path(caminho_modelo)
        if not caminho.is_file():
            raise ModeloIndisponivel(
                f"Modelo de detecção facial não encontrado em '{caminho}'. "
                "Rode: python scripts/download_models.py"
            )
        try:
            self._detetor = cv2.FaceDetectorYN.create(
                str(caminho), "", (320, 320), _SCORE_MINIMO, _NMS, _TOP_K
            )
        except cv2.error as erro:  # pragma: no cover - corrompido/incompatível
            raise ModeloIndisponivel(f"Falha ao carregar YuNet ({caminho.name}): {erro}") from erro
        self._lock = threading.Lock()

    def detectar(self, imagem_bgr: np.ndarray) -> list[RostoDetecado]:
        """Detecta rostos na imagem BGR; retorna lista vazia se nenhum."""
        altura, largura = imagem_bgr.shape[:2]
        with self._lock:
            self._detetor.setInputSize((largura, altura))
            _, faces = self._detetor.detect(imagem_bgr)
        if faces is None or len(faces) == 0:
            return []
        rostos: list[RostoDetecado] = []
        for linha in faces:
            # Linha do YuNet: [x, y, w, h, 5 landmarks x 2, score] = 15 valores.
            pontos = tuple(
                (float(linha[4 + 2 * i]), float(linha[5 + 2 * i])) for i in range(5)
            )
            rostos.append(
                RostoDetecado(
                    esquerda=int(linha[0]),
                    topo=int(linha[1]),
                    largura=int(linha[2]),
                    altura=int(linha[3]),
                    landmarks=pontos,
                    pontuacao=float(linha[14]),
                )
            )
        # Maior rosto primeiro: em empates de cena, estima-se sobre o mais próximo.
        rostos.sort(key=lambda r: r.largura * r.altura, reverse=True)
        return rostos


def obter_detector(caminho_modelo: str | Path) -> DetectorFacial:
    """Retorna (e cria uma vez) o detector para o caminho informado."""
    chave = str(Path(caminho_modelo).resolve())
    with _instancias_lock:
        if chave not in _instancias:
            _instancias[chave] = DetectorFacial(chave)
        return _instancias[chave]
