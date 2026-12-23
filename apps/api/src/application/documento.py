"""Caso de uso da Fase 4: leitura documental experimental (RG, CIN, CNH).

Pipeline em memória (nenhuma imagem é persistida — spec §privacidade):

1. decodifica a imagem (JPEG/PNG/WebP);
2. detecta o documento e endireita a perspectiva quando há quadrilátero;
3. roda o OCR (RapidOCR PP-OCRv6, CPU);
4. extrai tipo, data de nascimento e campos (presenças);
5. calcula a idade cronológica e avalia legibilidade;
6. decide ``leitura_realizada`` vs ``inconclusivo``.

A leitura NÃO é autenticação: o contrato expõe ``limitacao`` explícita.
"""

from __future__ import annotations

import time

from domain.laboratorio import (
    LIMITACOES_DOCUMENTO,
    LIMITACAO_LEITURA_DOCUMENTAL,
    avaliar_legibilidade,
    calcular_idade,
    campos_encontrados,
    decidir_leitura_documental,
    detectar_tipo_documento,
    extrair_data_nascimento,
)
from application.laboratorio import decodificar_imagem
from infrastructure.ia import comparacao_facial, ocr
from infrastructure.ia.deteccao_documento import detectar_e_endireizar


def leitura_documental(conteudo: bytes, selfie: bytes | None = None) -> dict:
    """Caso de uso da Fase 4: OCR + extração de data de nascimento."""
    inicio = time.perf_counter()

    imagem = decodificar_imagem(conteudo, "imagem_invalida")
    imagem, documento_detectado, perspectiva_corrigida = detectar_e_endireizar(imagem)

    linhas, confiancas = ocr.ler_texto(imagem)
    confianca_media = round(sum(confiancas) / len(confiancas), 4) if confiancas else 0.0

    tipo = detectar_tipo_documento(linhas)
    data_nascimento = extrair_data_nascimento(linhas)
    campos = campos_encontrados(linhas)
    ilegivel, motivo_ilegibilidade = avaliar_legibilidade(
        confianca_media, campos, bool(linhas)
    )
    resultado, motivo = decidir_leitura_documental(
        data_nascimento=data_nascimento,
        ilegivel=ilegivel,
        motivo_ilegibilidade=motivo_ilegibilidade,
    )

    if tipo is None:
        resultado, motivo = "inconclusivo", "tipo_documental_indeterminado"
    idade = calcular_idade(data_nascimento) if resultado == "leitura_realizada" and data_nascimento else None
    score = None
    if selfie is not None and idade is not None:
        score = comparacao_facial.comparar(imagem, decodificar_imagem(selfie, "selfie_invalida"))
    return {
        "tipo": tipo.upper() if tipo else None,
        "idade": idade,
        "perspectiva_corrigida": perspectiva_corrigida,
        "similaridade": score,
        "limiar_similaridade": comparacao_facial.LIMIAR,
        "resultado": resultado,
        "tipo_documento": tipo,
        "documento": {
            "data_nascimento": data_nascimento.isoformat() if data_nascimento else None,
            "idade_calculada": calcular_idade(data_nascimento) if data_nascimento else None,
            "campos_encontrados": campos,
            "confianca_media": confianca_media,
            "texto_ilegivel": ilegivel,
            "motivo_ilegibilidade": motivo_ilegibilidade,
        },
        "deteccao": {
            "documento_detectado": documento_detectado,
            "perspectiva_corrigida": perspectiva_corrigida,
        },
        "modelo": ocr.nome_modelo(),
        "tempo_processamento_ms": round((time.perf_counter() - inicio) * 1000, 2),
        "motivo": motivo,
        "limitacao": LIMITACAO_LEITURA_DOCUMENTAL,
        "limitacoes": list(LIMITACOES_DOCUMENTO),
    }
