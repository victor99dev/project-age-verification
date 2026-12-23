"""Casos de uso do Laboratório: estimativa facial (Fase 2) e prova de vida
(Fase 3).

Orquestração pura de entrada -> inferência -> decisão, sem persistência:
as imagens são processadas em memória e descartadas (spec: não armazenar
imagens, documentos nem embeddings). Qualquer falha de modelo levanta
``ModeloIndisponivel`` (503) e qualquer entrada ruim ``ImagemInvalida`` (422).
"""

from __future__ import annotations

import io
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from domain.laboratorio import (
    DESAFIOS_VALIDOS,
    LIMITACAO_IDADE,
    LIMITACOES_PROVA_DE_VIDA,
    ImagemInvalida,
    decidir_prova_de_vida,
    desafio_concluido,
    faixa_etaria,
    interpretar_evidencias,
)
from infrastructure.config import Settings, get_settings
from infrastructure.ia import analise_temporal, anti_spoofing, estimador_idade, qualidade
from infrastructure.ia.detector_facial import obter_detector

_ARQUIVO_DETECTOR = "face_detection_yunet_2023mar.onnx"
_ARQUIVO_ANTI_SPOOFING = "minifasnet_v2.onnx"

_FORMATOSACEITOS = {"JPEG", "PNG", "WEBP"}
_MAX_PIXELS = 40_000_000  # trava de decompression bomb além do limite do PIL
_MIN_LADO = 32

# Textos de motivo exibidos no Laboratório (pt-BR, legíveis para humanos).
_MOTIVO_SEM_ROSTO = "Nenhum rosto detectado na imagem enviada."
_MOTIVO_MULTIOS = "Múltiplos rostos detectados; envie apenas um rosto."
_MOTIVO_SEM_ROSTO_FRAMES = "Nenhum rosto detectado nos frames enviados."
_MOTIVO_DESAFIO = "Desafio não concluído na sequência enviada."


def _caminho_modelo(settings: Settings, arquivo: str) -> Path:
    return Path(settings.modelos_dir) / arquivo


def decodificar_imagem(conteudo: bytes, codigo_erro: str) -> np.ndarray:
    """Decodifica bytes (JPEG/PNG/WebP) em array BGR uint8.

    Levanta ``ImagemInvalida`` com o ``codigo_erro`` informado para qualquer
    entrada que não seja uma imagem utilizável.
    """
    if not conteudo:
        raise ImagemInvalida(codigo_erro, "Arquivo vazio.")
    try:
        with Image.open(io.BytesIO(conteudo)) as imagem:
            formato = (imagem.format or "").upper()
            if formato not in _FORMATOSACEITOS:
                raise ImagemInvalida(
                    codigo_erro,
                    f"Formato não suportado ({formato or 'desconhecido'}). "
                    "Use JPEG, PNG ou WebP.",
                )
            if imagem.width * imagem.height > _MAX_PIXELS:
                raise ImagemInvalida(codigo_erro, "Imagem excede o limite de pixels.")
            imagem.load()
            # O PIL não aplica o EXIF de orientação (o cv2.imread aplica);
            # sem este passo fotos de celular entram rotacionadas e o
            # detector de rosto não encontra a face de pé.
            imagem = ImageOps.exif_transpose(imagem)
            rgb = np.asarray(imagem.convert("RGB"))
    except ImagemInvalida:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, ValueError) as erro:
        raise ImagemInvalida(codigo_erro, f"Não foi possível decodificar a imagem: {erro}")

    if rgb.ndim != 3 or rgb.shape[0] < _MIN_LADO or rgb.shape[1] < _MIN_LADO:
        raise ImagemInvalida(
            codigo_erro, f"Imagem muito pequena; mínimo de {_MIN_LADO}x{_MIN_LADO} pixels."
        )
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def estimativa_facial(conteudo: bytes) -> dict:
    """Caso de uso da Fase 2: qualidade + idade aparente de uma única foto."""
    inicio = time.perf_counter()
    settings = get_settings()

    imagem = decodificar_imagem(conteudo, "imagem_invalida")
    detector = obter_detector(_caminho_modelo(settings, _ARQUIVO_DETECTOR))
    rostos = detector.detectar(imagem)

    qualidade_padrao = {
        "apto": False,
        "nitidez": 0.0,
        "iluminacao": 0.0,
        "tamanho_rosto_px": 0,
        "motivo": _MOTIVO_SEM_ROSTO,
    }

    if not rostos:
        return _resposta_face_inconclusivo(
            qualidade_padrao, _MOTIVO_SEM_ROSTO, settings, inicio
        )
    if len(rostos) > 1:
        return _resposta_face_inconclusivo(
            qualidade_padrao | {"motivo": _MOTIVO_MULTIOS},
            _MOTIVO_MULTIOS,
            settings,
            inicio,
        )

    avaliada = qualidade.avaliar_qualidade(
        imagem,
        rostos[0],
        base_tamanho_px=settings.qualidade_tamanho_rosto_min_px,
        nitidez_min=settings.qualidade_nitidez_min,
        iluminacao_min=settings.qualidade_iluminacao_min,
        iluminacao_max=settings.qualidade_iluminacao_max,
    )
    if not avaliada["apto"]:
        return _resposta_face_inconclusivo(
            avaliada, avaliada["motivo"] or "Qualidade insuficiente da captura.", settings, inicio
        )

    idade, _confianca = estimador_idade.estimar_idade(imagem, rostos[0])

    return {
        "resultado": "experimental",
        "idade_estimada": idade,
        "faixa_etaria": faixa_etaria(int(idade)),
        "limiar": settings.idade_minima_padrao,
        "qualidade": avaliada,
        "modelo": estimador_idade.nome_modelo(),
        "tempo_processamento_ms": round((time.perf_counter() - inicio) * 1000, 2),
        "motivo": None,
        "limitacao": LIMITACAO_IDADE,
    }


def _resposta_face_inconclusivo(
    avaliada: dict, motivo: str, settings: Settings, inicio: float
) -> dict:
    return {
        "resultado": "inconclusivo",
        "idade_estimada": None,
        "faixa_etaria": None,
        "limiar": settings.idade_minima_padrao,
        "qualidade": avaliada,
        "modelo": estimador_idade.nome_modelo(),
        "tempo_processamento_ms": round((time.perf_counter() - inicio) * 1000, 2),
        "motivo": motivo,
        "limitacao": LIMITACAO_IDADE,
    }


def _motivo_liveness(interno: str, score_live: float | None, settings: Settings) -> str | None:
    if interno is None:
        return None
    if interno == "nenhum_rosto_detectado":
        return _MOTIVO_SEM_ROSTO_FRAMES
    if interno == "frames_com_rosto_insuficientes":
        return "Poucos frames com rosto utilizável para concluir a análise."
    if interno == "anti_spoofing_sem_dados":
        return "Não foi possível pontuar os frames contra o modelo anti-spoofing."
    if interno == "anti_spoofing_reprovado":
        score = score_live if score_live is not None else 0.0
        return (
            f"Anti-spoofing reprovado: score ao vivo {score:.3f} "
            f"abaixo do limiar {settings.liveness_limiar_padrao:.2f}."
        )
    if interno == "desafio_nao_concluido":
        return _MOTIVO_DESAFIO
    if interno == "frames_sem_rosto_ignorados":
        return "Aprovado experimentalmente; parte dos frames foi ignorada por não ter rosto."
    return interno


def prova_de_vida(
    conteudos_frames: list[bytes], desafio: str, evidencias_brutas: str | None
) -> dict:
    """Caso de uso da Fase 3: anti-spoofing + análise temporal + desafio."""
    inicio = time.perf_counter()
    settings = get_settings()

    if desafio not in DESAFIOS_VALIDOS:
        raise ImagemInvalida(
            "desafio_invalido",
            f"Desafio '{desafio}' não reconhecido. Use: {', '.join(sorted(DESAFIOS_VALIDOS))}.",
        )

    frames = [
        decodificar_imagem(conteudo, "frame_invalido") for conteudo in conteudos_frames
    ]

    detector = obter_detector(_caminho_modelo(settings, _ARQUIVO_DETECTOR))
    rostos_por_frame = [detector.detectar(frame) for frame in frames]

    sinais, metricas = analise_temporal.analisar_sequencia(
        frames, rostos_por_frame, base_tamanho_px=settings.qualidade_tamanho_rosto_min_px
    )

    evidencias = interpretar_evidencias(evidencias_brutas)
    concluido = desafio_concluido(desafio, evidencias=evidencias, sinais=sinais)
    if evidencias.piscadas is not None:
        metricas["piscadas"] = evidencias.piscadas

    # Anti-spoofing em todo frame com rosto detectado (o gate de tamanho fica
    # por conta de frames_uteis na decisão).
    caminho_anti = _caminho_modelo(settings, _ARQUIVO_ANTI_SPOOFING)
    scores = [
        anti_spoofing.pontuar_frame(frame, rostos[0], caminho_anti)
        for frame, rostos in zip(frames, rostos_por_frame, strict=True)
        if rostos
    ]
    score_live = round(float(np.mean(scores)), 4) if scores else None
    apto = score_live is not None and score_live >= settings.liveness_limiar_padrao

    resultado, interno = decidir_prova_de_vida(
        score_live=score_live,
        limiar=settings.liveness_limiar_padrao,
        frames_uteis=metricas["frames_uteis"],
        minimo_frames_uteis=settings.liveness_min_frames_uteis,
        total_frames=len(frames),
        concluido=concluido,
    )

    return {
        "resultado": resultado,
        "anti_spoofing": {
            "modelo": anti_spoofing.nome_modelo(),
            "score_live": score_live,
            "frames_analisados": len(scores),
            "apto": apto,
        },
        "analise_temporal": metricas,
        "desafio": desafio,
        "desafio_concluido": concluido,
        "tempo_processamento_ms": round((time.perf_counter() - inicio) * 1000, 2),
        "motivo": _motivo_liveness(interno, score_live, settings),
        "limitacoes": list(LIMITACOES_PROVA_DE_VIDA),
    }
