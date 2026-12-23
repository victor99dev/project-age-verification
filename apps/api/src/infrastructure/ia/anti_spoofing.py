"""Anti-spoofing experimental com Silent-Face MiniFASNet V2 (Apache-2.0).

Pré-processamento validado empiricamente contra as amostras oficiais do autor
do modelo (``image_T1`` real, ``image_F1`` impresso, ``image_F2`` tela, com os
verbatim scores publicados nos ``*_result.jpg``):

- recorte com margem 2,7x na caixa do detector (prefixo ``2.7_80x80`` do
  nome do modelo; porta fiel de ``generate_patches.py::_get_new_box``);
- resize para 80x80, canais BGR na ordem do ``cv2.imread`` (o ``ToTensor``
  oficial não converte para RGB);
- **valores float32 em 0..255, sem dividir por 255** — o README do espelho
  ONNX no Hugging Face afirma ``/255``, mas com ``/255`` o modelo satura:
  rosto real, impresso, tela, ruído e zeros produzem logits praticamente
  idênticos. Com 0..255 os três casos se separam exatamente como no teste
  do autor (T1 real, F1/F2 fake), e a classe ``1`` é a real — como manda o
  ``test.py`` oficial (``label == 1`` → RealFace).
- softmax no vetor de 3 logits; ``score_live = probabilidade da classe 1``.
"""

from __future__ import annotations

import threading
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from domain.laboratorio import ModeloIndisponivel, RostoDetecado

_ESCALA_RECORTE = 2.7
_TAMANHO = 80
_CLASSE_REAL = 1

_sessao: ort.InferenceSession | None = None
_sessao_caminho: str | None = None
_lock = threading.Lock()


def nome_modelo() -> str:
    return "minifasnet_v2.onnx"


def _obter_sessao(caminho: str | Path) -> ort.InferenceSession:
    global _sessao, _sessao_caminho
    chave = str(Path(caminho).resolve())
    with _lock:
        if _sessao is None or _sessao_caminho != chave:
            if not Path(chave).is_file():
                raise ModeloIndisponivel(
                    f"Modelo anti-spoofing não encontrado em '{chave}'. "
                    "Rode: python scripts/download_models.py"
                )
            try:
                _sessao = ort.InferenceSession(
                    chave, providers=["CPUExecutionProvider"]
                )
            except Exception as erro:
                raise ModeloIndisponivel(
                    f"Falha ao carregar anti-spoofing ({Path(chave).name}): {erro}"
                ) from erro
            _sessao_caminho = chave
        return _sessao


def _novo_box(src_w: int, src_h: int, box: tuple[int, int, int, int], escala: float):
    """Porte de ``CropImage._get_new_box`` (upstream): escala a caixa ao redor
    do centro e ajusta aos limites da imagem."""
    x, y, box_w, box_h = box
    escala = min((src_h - 1) / box_h, min((src_w - 1) / box_w, escala))
    nova_largura = box_w * escala
    nova_altura = box_h * escala
    centro_x, centro_y = box_w / 2 + x, box_h / 2 + y
    esquerda = centro_x - nova_largura / 2
    topo = centro_y - nova_altura / 2
    direita = centro_x + nova_largura / 2
    inferior = centro_y + nova_altura / 2
    if esquerda < 0:
        direita -= esquerda
        esquerda = 0
    if topo < 0:
        inferior -= topo
        topo = 0
    if direita > src_w - 1:
        esquerda -= direita - src_w + 1
        direita = src_w - 1
    if inferior > src_h - 1:
        topo -= inferior - src_h + 1
        inferior = src_h - 1
    return int(esquerda), int(topo), int(direita), int(inferior)


def pontuar_frame(
    imagem_bgr: np.ndarray, rosto: RostoDetecado, caminho_modelo: str | Path
) -> float:
    """Retorna ``score_live`` (probabilidade de face real) em 0..1."""
    sessao = _obter_sessao(caminho_modelo)
    altura, largura = imagem_bgr.shape[:2]
    esquerda, topo, direita, inferior = _novo_box(
        largura,
        altura,
        (rosto.esquerda, rosto.topo, rosto.largura, rosto.altura),
        _ESCALA_RECORTE,
    )
    recorte = imagem_bgr[topo : inferior + 1, esquerda : direita + 1]
    recorte = cv2.resize(recorte, (_TAMANHO, _TAMANHO))
    # BGR float32 0..255 (ver docstring: validado contra as amostras oficiais).
    entrada = recorte.astype(np.float32).transpose(2, 0, 1)[None]
    logits = sessao.run(None, {"input": entrada})[0]
    deslocamento = logits.max(axis=1, keepdims=True)
    exp = np.exp(logits - deslocamento)
    probabilidades = exp / exp.sum(axis=1, keepdims=True)
    return float(probabilidades[0, _CLASSE_REAL])
