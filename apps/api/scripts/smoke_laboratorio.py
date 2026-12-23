"""Smoke test E2E do Laboratório contra a API em execução (Docker).

Valida os dois endpoints das Fases 2 e 3 com inferência real:
- /api/v1/laboratorio/face      com a amostra real do autor (T1);
- /api/v1/laboratorio/liveness  com sequência real (aprovado) e
  sequência de ataque impresso (reprovado), com e sem evidências.

Uso (stack de pé: docker compose up -d):
    uv run --no-sync python scripts/smoke_laboratorio.py

Sai com código 1 se qualquer checagem falhar.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://localhost:8000"
FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

falhas: list[str] = []


def conferir(condicao: bool, descricao: str) -> None:
    marca = "ok " if condicao else "FALHA"
    print(f"  [{marca}] {descricao}")
    if not condicao:
        falhas.append(descricao)


def _requisição_multipart(
    caminho: str, campos: list[tuple[str, str]], arquivos: list[tuple[str, Path]]
) -> tuple[int, dict]:
    """POST multipart via urllib (sem dependências externas)."""
    limite = "----smoke7f3c9e"
    partes: list[bytes] = []
    for nome, valor in campos:
        partes.append(
            (
                f"--{limite}\r\nContent-Disposition: form-data; "
                f'name="{nome}"\r\n\r\n{valor}\r\n'
            ).encode()
        )
    for nome, arquivo in arquivos:
        conteudo = arquivo.read_bytes()
        partes.append(
            (
                f"--{limite}\r\nContent-Disposition: form-data; "
                f'name="{nome}"; filename="{arquivo.name}"\r\n'
                f"Content-Type: image/jpeg\r\n\r\n"
            ).encode()
            + conteudo
            + b"\r\n"
        )
    partes.append(f"--{limite}--\r\n".encode())
    corpo = b"".join(partes)

    requisicao = urllib.request.Request(
        f"{BASE}{caminho}",
        data=corpo,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={limite}"},
    )
    try:
        with urllib.request.urlopen(requisicao, timeout=120) as resposta:
            return resposta.status, json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as erro:
        return erro.code, json.loads(erro.read().decode("utf-8"))


def main() -> int:
    print(f"Alvo: {BASE}\n")

    # ------------------------------------------------------------------ face
    print("1) POST /api/v1/laboratorio/face (amostra real T1)")
    status, corpo = _requisição_multipart(
        "/api/v1/laboratorio/face", [], [("file", FIXTURES / "image_T1.jpg")]
    )
    conferir(status == 200, f"HTTP 200 (obtido {status})")
    conferir(corpo.get("resultado") == "experimental", "resultado experimental")
    idade = corpo.get("idade_estimada")
    conferir(isinstance(idade, (int, float)) and idade >= 18, f"idade estimada >= 18 ({idade})")
    conferir(corpo.get("faixa_etaria") is not None, f"faixa etária presente ({corpo.get('faixa_etaria')})")
    qualidade = corpo.get("qualidade", {})
    conferir(qualidade.get("apto") is True, "qualidade apta")
    conferir(
        qualidade.get("motivo") is None,
        f"sem motivo de reprovação ({qualidade.get('motivo')})",
    )
    conferir(corpo.get("modelo") == "age-v1.onnx", "modelo age-v1.onnx")

    print("\n2) POST /api/v1/laboratorio/face (arquivo inválido -> 422)")
    status, corpo = _requisição_multipart(
        "/api/v1/laboratorio/face",
        [],
        [("file", Path(__file__))],  # .py não é imagem
    )
    conferir(status == 422, f"HTTP 422 (obtido {status})")
    conferir(corpo.get("erro") == "imagem_invalida", "codigo imagem_invalida")

    # -------------------------------------------------------------- liveness
    print("\n3) POST /api/v1/laboratorio/liveness (10 frames reais + evidências)")
    status, corpo = _requisição_multipart(
        "/api/v1/laboratorio/liveness",
        [
            ("desafio", "pisque"),
            ("frames_intervalo_ms", "320"),
            ("evidencias", '{"piscadas": 3, "boca_aberta": false, "desvio_horizontal": 0.02}'),
        ],
        [("frames", FIXTURES / "image_T1.jpg") for _ in range(10)],
    )
    conferir(status == 200, f"HTTP 200 (obtido {status})")
    conferir(corpo.get("resultado") == "aprovado_experimental", f"aprovado ({corpo.get('resultado')})")
    anti = corpo.get("anti_spoofing", {})
    conferir(anti.get("apto") is True, "anti-spoofing apto")
    conferir(
        isinstance(anti.get("score_live"), float) and anti["score_live"] >= 0.75,
        f"score_live >= 0.75 ({anti.get('score_live')})",
    )
    conferir(anti.get("frames_analisados") == 10, "10 frames analisados")
    conferir(corpo.get("desafio_concluido") is True, "desafio concluído via evidências")
    conferir(corpo.get("analise_temporal", {}).get("piscadas") == 3, "evidência de 3 piscadas refletida")

    print("\n4) POST /api/v1/laboratorio/liveness (8 frames de ataque impresso F1)")
    status, corpo = _requisição_multipart(
        "/api/v1/laboratorio/liveness",
        [("desafio", "pisque"), ("frames_intervalo_ms", "320")],
        [("frames", FIXTURES / "image_F1.jpg") for _ in range(8)],
    )
    conferir(status == 200, f"HTTP 200 (obtido {status})")
    conferir(corpo.get("resultado") == "reprovado", f"reprovado ({corpo.get('resultado')})")
    conferir(corpo.get("anti_spoofing", {}).get("apto") is False, "anti-spoofing reprova o ataque")
    conferir(
        isinstance(corpo.get("anti_spoofing", {}).get("score_live"), float)
        and corpo["anti_spoofing"]["score_live"] < 0.75,
        f"score_live baixo ({corpo.get('anti_spoofing', {}).get('score_live')})",
    )

    print("\n5) POST /api/v1/laboratorio/liveness (5 frames -> 422)")
    status, corpo = _requisição_multipart(
        "/api/v1/laboratorio/liveness",
        [("desafio", "pisque"), ("frames_intervalo_ms", "320")],
        [("frames", FIXTURES / "image_T1.jpg") for _ in range(5)],
    )
    conferir(status == 422, f"HTTP 422 (obtido {status})")
    conferir(corpo.get("erro") == "frames_insuficientes", "codigo frames_insuficientes")

    print()
    if falhas:
        print(f"RESULTADO: {len(falhas)} checagem(ns) falharam:")
        for f in falhas:
            print(f"  - {f}")
        return 1
    print("RESULTADO: todas as checagens passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
