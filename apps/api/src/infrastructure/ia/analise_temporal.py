"""Análise temporal da sequência de frames (prova de vida).

Métricas objetivas do backend: variância de luminosidade (mudança de luz),
movimento médio entre quadros consecutivos e frames úteis (com rosto de
tamanho aceitável). Os sinais de desafio daqui são **heurísticas de
fallback** para clientes que não enviam ``evidencias``: o navegador mede
piscadas/boca/cabeça com 478 landmarks e blendshapes, muito melhores — por
isso as evidências têm precedência na decisão (ver ``domain.laboratorio``).
"""

from __future__ import annotations

import cv2
import numpy as np

from domain.laboratorio import SinaisServidor
from infrastructure.ia.qualidade import tamanho_minimo_rosto

# Largura padrão das miniaturas usadas nas métricas de luz e movimento.
_LARGURA_MINIATURA = 160
# Limiar de escuridão (0..255) para considerar pixel "escuro" (íris, cavidade
# oral, linha de pestanas) nas heurísticas de olho e boca.
_LIMIAR_ESCURO = 60
# Olho considerado fechado quando a proporção de pixels escuros cai para
# <= 55% do máximo observado na própria sequência (referência "olho aberto").
_RATIO_FECHADO = 0.55


def _miniaturas_cinzas(frames: list[np.ndarray]) -> list[np.ndarray]:
    miniaturas = []
    for frame in frames:
        altura, largura = frame.shape[:2]
        escala = _LARGURA_MINIATURA / largura
        mini = cv2.resize(
            frame,
            (_LARGURA_MINIATURA, max(1, round(altura * escala))),
            interpolation=cv2.INTER_AREA,
        )
        miniaturas.append(cv2.cvtColor(mini, cv2.COLOR_BGR2GRAY))
    return miniaturas


def _proporcao_escura(patch_cinza: np.ndarray) -> float:
    if patch_cinza.size == 0:
        return 0.0
    return float((patch_cinza < _LIMIAR_ESCURO).mean())


def _contar_piscadas(
    frames: list[np.ndarray], rostos_por_frame: list, indices_uteis: list[int]
) -> int:
    """Heurística de fallback: conta execuções em que os dois olhos ficaram
    fechados (proporção de pixels escuros caiu para <= 55% do máximo da
    sequência). Imita uma piscada sem landmarks — aproximado, documentado."""
    if len(indices_uteis) < 3:
        return 0

    olhos_esq: dict[int, float] = {}
    olhos_dir: dict[int, float] = {}
    for indice in indices_uteis:
        rosto = rostos_por_frame[indice][0]
        if len(rosto.landmarks) < 2:
            continue
        (ex, ey), (dx, dy) = rosto.landmarks[0], rosto.landmarks[1]
        iod = max(8.0, float(np.hypot(dx - ex, dy - ey)))
        lado = max(6, int(iod * 0.45))
        cinza = cv2.cvtColor(frames[indice], cv2.COLOR_BGR2GRAY)
        altura, largura = cinza.shape[:2]
        for destino, (cx, cy) in ((olhos_esq, (ex, ey)), (olhos_dir, (dx, dy))):
            x0 = max(0, int(cx - lado / 2))
            y0 = max(0, int(cy - lado / 2))
            x1 = min(largura, int(cx + lado / 2))
            y1 = min(altura, int(cy + lado / 2))
            if x1 > x0 and y1 > y0:
                destino[indice] = _proporcao_escura(cinza[y0:y1, x0:x1])

    if not olhos_esq or not olhos_dir:
        return 0

    def sequencia(razoes: dict[int, float]) -> list[bool]:
        referencia = max(razoes.values())
        if referencia <= 0:
            return [False] * len(razoes)
        return [valor <= _RATIO_FECHADO * referencia for _, valor in sorted(razoes.items())]

    # Piscada = transição aberto -> fechado -> aberto (ou terminar fechada).
    seq_esq = sequencia(olhos_esq)
    seq_dir = sequencia(olhos_dir)
    fechado = [e and d for e, d in zip(seq_esq, seq_dir, strict=False)]
    piscadas = 0
    dentro = False
    for estado in fechado:
        if estado and not dentro:
            dentro = True
            piscadas += 1
        elif not estado:
            dentro = False
    return piscadas


def _desvio_cabeca(
    rostos_por_frame: list, indices_uteis: list[int]
) -> float:
    """Deslocamento horizontal do centro do rosto em frações da largura média
    do rosto (fallback do desvio de cabeça)."""
    if len(indices_uteis) < 2:
        return 0.0
    centros = [rostos_por_frame[i][0].centro[0] for i in indices_uteis]
    larguras = [max(1, rostos_por_frame[i][0].largura) for i in indices_uteis]
    largura_media = float(np.mean(larguras))
    return float((max(centros) - min(centros)) / largura_media)


def _variacao_boca(
    frames: list[np.ndarray], rostos_por_frame: list, indices_uteis: list[int]
) -> float:
    """Variação da proporção de pixels escuros na região entre nariz e queixo,
    entre os cantos da boca: boca aberta cria cavidade escura (fallback)."""
    razoes: list[float] = []
    for indice in indices_uteis:
        rosto = rostos_por_frame[indice][0]
        if len(rosto.landmarks) < 5:
            continue
        nariz = rosto.landmarks[2]
        boca_esq, boca_dir = rosto.landmarks[3], rosto.landmarks[4]
        largura = max(1, rosto.largura)
        altura = max(1, rosto.altura)
        x0 = max(0, int(min(boca_esq[0], boca_dir[0])))
        x1 = min(frames[indice].shape[1], int(max(boca_esq[0], boca_dir[0])))
        y0 = max(0, int(nariz[1]))
        y1 = min(frames[indice].shape[0], rosto.topo + int(altura * 0.98))
        if x1 - x0 < 4 or y1 - y0 < 4:
            continue
        cinza = cv2.cvtColor(frames[indice], cv2.COLOR_BGR2GRAY)
        razoes.append(_proporcao_escura(cinza[y0:y1, x0:x1]))
    if len(razoes) < 2:
        return 0.0
    # Normaliza pela maior razão observada para reduzir efeito de iluminação.
    referencia = max(razoes)
    if referencia <= 0:
        return 0.0
    return float((max(razoes) - min(razoes)) / referencia)


def analisar_sequencia(
    frames: list[np.ndarray],
    rostos_por_frame: list[list],
    *,
    base_tamanho_px: int,
) -> tuple[SinaisServidor, dict]:
    """Computa sinais do servidor e as métricas de ``analise_temporal``.

    Retorna ``(sinais, metricas)``; ``metricas`` segue o contrato do endpoint:
    ``piscadas``, ``variancia_luminosidade``, ``movimento_medio``,
    ``frames_uteis``.
    """
    indices_uteis = [
        i
        for i, rostos in enumerate(rostos_por_frame)
        if rostos and rostos[0].tamanho >= tamanho_minimo_rosto(
            frames[i].shape[1], base_tamanho_px
        )
    ]

    miniaturas = _miniaturas_cinzas(frames)
    luminancias = [float(m.mean()) for m in miniaturas]
    variancia = float(np.var(luminancias)) if len(luminancias) > 1 else 0.0

    movimentos = [
        float(np.mean(np.abs(a.astype(np.float32) - b.astype(np.float32)))) / 255.0
        for a, b in zip(miniaturas, miniaturas[1:], strict=False)
    ]
    movimento = float(np.mean(movimentos)) if movimentos else 0.0

    sinais = SinaisServidor(
        piscadas=_contar_piscadas(frames, rostos_por_frame, indices_uteis),
        desvio_horizontal=_desvio_cabeca(rostos_por_frame, indices_uteis),
        variacao_boca=_variacao_boca(frames, rostos_por_frame, indices_uteis),
    )

    metricas = {
        "piscadas": sinais.piscadas,
        "variancia_luminosidade": round(variancia, 3),
        "movimento_medio": round(movimento, 5),
        "frames_uteis": len(indices_uteis),
    }
    return sinais, metricas
