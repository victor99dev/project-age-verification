#!/usr/bin/env python
"""Baixa e verifica os modelos de IA usados pela API (CPU, sem GPU).

Uso:
    python scripts/download_models.py            # baixa o que falta e verifica hashes
    python scripts/download_models.py --check    # só verifica (exit 1 se faltar)

Fontes e licenças (detalhes em docs/MODEL_SELECTION.md):
- face_detection_yunet_2023mar.onnx : YuNet (opencv/opencv_zoo, MIT) — detecção facial no servidor.
- minifasnet_v2.onnx                : Silent-Face MiniFASNet V2 (Apache-2.0), conversão ONNX oficial
                                      de garciafido/minifasnet-v2-anti-spoofing-onnx no Hugging Face.
- age-v1.onnx NÃO é baixado aqui: o pacote PyPI `age-and-gender` (MIT, modelos CC0) embute
  exatamente esse arquivo junto com o alinhamento facial oficial — é ele quem o fornece.

Os pesos NÃO são versionados no Git (.gitignore). Este script é a forma suportada
de obtê-los; o Dockerfile o executa durante o build.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

MODELOS_DIR = Path(__file__).resolve().parents[1] / "models"
TIMEOUT_S = 120

# sha256 em branco = primeira execução ainda não fixou o hash (aviso, não falha)
ALVOS = [
    {
        "arquivo": "face_recognition_sface_2021dec.onnx",
        "fonte": "opencv/face_recognition_sface (Apache-2.0)",
        "url": "https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx",
        "sha256": "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    },
    {
        "arquivo": "face_detection_yunet_2023mar.onnx",
        "fonte": "opencv/opencv_zoo face_detection_yunet (MIT)",
        "url": (
            "https://github.com/opencv/opencv_zoo/raw/main/models/"
            "face_detection_yunet/face_detection_yunet_2023mar.onnx"
        ),
        "sha256": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    },
    {
        "arquivo": "minifasnet_v2.onnx",
        "fonte": "garciafido/minifasnet-v2-anti-spoofing-onnx (Apache-2.0)",
        "url": "https://huggingface.co/garciafido/minifasnet-v2-anti-spoofing-onnx/resolve/main/minifasnet_v2.onnx",
        "sha256": "d7b3cd9ba8a7ceb13baa8c4720902e27ca3112eff52f926c08804af6b6eecc7b",
    },
]


def _baixar(url: str) -> bytes:
    requisicao = urllib.request.Request(url, headers={"User-Agent": "age-verification-poc/0.1"})
    with urllib.request.urlopen(requisicao, timeout=TIMEOUT_S) as resposta:
        return resposta.read()


def _sha256(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def processar(alvo: dict, somente_check: bool) -> bool:
    destino = MODELOS_DIR / alvo["arquivo"]
    if destino.exists():
        dados = destino.read_bytes()
        digesto = _sha256(dados)
        esperado = alvo["sha256"]
        if esperado and digesto != esperado:
            print(f"[ERRO] {destino.name}: hash difere (obtido {digesto})")
            return False
        print(f"[ok] {destino.name} ({len(dados)} bytes, sha256 {'confere' if esperado else 'não fixado'})")
        return True

    if somente_check:
        print(f"[falta] {destino.name} — rode: python scripts/download_models.py")
        return False

    print(f"[baixando] {alvo['arquivo']} <- {alvo['url']}")
    conteudo = _baixar(alvo["url"])

    digesto = _sha256(conteudo)
    esperado = alvo["sha256"]
    if esperado and digesto != esperado:
        print(f"[ERRO] {destino.name}: hash esperado {esperado}, obtido {digesto}")
        return False

    MODELOS_DIR.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(conteudo)
    print(f"[ok] {destino.name} salvo ({len(conteudo)} bytes, sha256 {digesto})")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="apenas verifica presença/hash")
    args = parser.parse_args()

    print(f"Diretório de modelos: {MODELOS_DIR}")
    resultados = [processar(alvo, args.check) for alvo in ALVOS]
    if not all(resultados):
        return 1
    print("Todos os modelos disponíveis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
