"""Testes dos endpoints do Laboratório (Fases 2 e 3) com inferência real.

Usa as amostras oficiais do autor do MiniFASNet V2 como fixtures
(``image_T1`` real; ``image_F1`` impresso; ``image_F2`` tela — ver
``docs/MODEL_SELECTION.md``). Nenhum mock de IA: os modelos ONNX são
executados de verdade.
"""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

FIXTURES = Path(__file__).parent / "fixtures"

DESAFIO = "pisque"


def _bytes_fixture(nome: str) -> bytes:
    return (FIXTURES / nome).read_bytes()


def _sequencia_frames(nome: str, quantidade: int) -> list[tuple]:
    """Lista no formato httpx: (campo, (arquivo, bytes, content_type))."""
    conteudo = _bytes_fixture(nome)
    return [
        ("frames", (f"frame_{i + 1}.jpg", conteudo, "image/jpeg"))
        for i in range(quantidade)
    ]


# ---------------------------------------------------------------------------
# Fase 2 — estimativa facial
# ---------------------------------------------------------------------------


def test_face_estima_idade_em_rosto_real(client: TestClient) -> None:
    """Rosto real (T1) produz idade na faixa adulta e qualidade apta."""
    resposta = client.post(
        "/api/v1/laboratorio/face",
        files={"file": ("captura.jpg", _bytes_fixture("image_T1.jpg"), "image/jpeg")},
    )
    assert resposta.status_code == 200
    corpo = resposta.json()

    assert corpo["resultado"] == "experimental"
    assert isinstance(corpo["idade_estimada"], (int, float))
    # Amostra do autor: adulto jovem — a estimativa cai fora da infância.
    assert corpo["idade_estimada"] >= 18
    assert corpo["faixa_etaria"] is not None
    assert corpo["limiar"] == 18
    assert corpo["qualidade"]["apto"] is True
    assert corpo["qualidade"]["tamanho_rosto_px"] > 0
    assert corpo["qualidade"]["motivo"] is None
    assert corpo["modelo"] == "age-v1.onnx"
    assert corpo["tempo_processamento_ms"] > 0
    assert corpo["motivo"] is None
    assert "não comprova idade cronológica" in corpo["limitacao"]


def test_face_sem_rosto_retorna_inconclusivo(client: TestClient) -> None:
    """Imagem válida sem rosto: 200 com resultado inconclusivo e motivo."""
    # PNG preto 320x240 gerado em memória (bytes válidos, sem rosto).
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (320, 240), (10, 10, 10)).save(buffer, format="PNG")

    resposta = client.post(
        "/api/v1/laboratorio/face",
        files={"file": ("vazio.png", buffer.getvalue(), "image/png")},
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["resultado"] == "inconclusivo"
    assert corpo["idade_estimada"] is None
    assert corpo["faixa_etaria"] is None
    assert corpo["qualidade"]["apto"] is False
    assert "rosto" in corpo["motivo"].lower()


def test_face_rejeita_arquivo_nao_imagem(client: TestClient) -> None:
    """Bytes que não decodificam como imagem → 422 no formato do contrato."""
    resposta = client.post(
        "/api/v1/laboratorio/face",
        files={"file": ("lixo.jpg", b"isto nao e uma imagem", "image/jpeg")},
    )
    assert resposta.status_code == 422
    corpo = resposta.json()
    assert corpo["erro"] == "imagem_invalida"
    assert corpo["detalhe"]


def test_face_rejeita_formato_nao_suportado(client: TestClient) -> None:
    """GIF não é aceito (contrato: JPEG, PNG ou WebP) → 422."""
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), (128, 128, 128)).save(buffer, format="GIF")

    resposta = client.post(
        "/api/v1/laboratorio/face",
        files={"file": ("animado.gif", buffer.getvalue(), "image/gif")},
    )
    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "imagem_invalida"


def test_face_rejeita_arquivo_vazio(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/laboratorio/face",
        files={"file": ("vazio.jpg", b"", "image/jpeg")},
    )
    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "imagem_invalida"


# ---------------------------------------------------------------------------
# Fase 3 — prova de vida
# ---------------------------------------------------------------------------


def test_liveness_rejeita_poucos_frames(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 5),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "320"},
    )
    assert resposta.status_code == 422
    corpo = resposta.json()
    assert corpo["erro"] == "frames_insuficientes"
    assert "8" in corpo["detalhe"]


def test_liveness_rejeita_frames_excedentes(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 13),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "320"},
    )
    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "frames_excedentes"


def test_liveness_rejeita_desafio_desconhecido(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 8),
        data={"desafio": "danca", "frames_intervalo_ms": "320"},
    )
    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "desafio_invalido"


def test_liveness_rejeita_intervalo_invalido(client: TestClient) -> None:
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 8),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "5"},
    )
    assert resposta.status_code == 422
    assert resposta.json()["erro"] == "intervalo_invalido"


def test_liveness_sequencia_real_aprova_anti_spoofing(client: TestClient) -> None:
    """Sequência com a amostra real do autor passa no anti-spoofing."""
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 10),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "320"},
    )
    assert resposta.status_code == 200
    corpo = resposta.json()

    assert corpo["resultado"] in {"aprovado_experimental", "inconclusivo"}
    assert corpo["anti_spoofing"]["modelo"] == "minifasnet_v2.onnx"
    assert corpo["anti_spoofing"]["score_live"] is not None
    assert corpo["anti_spoofing"]["score_live"] >= 0.75
    assert corpo["anti_spoofing"]["frames_analisados"] == 10
    assert corpo["anti_spoofing"]["apto"] is True
    assert corpo["analise_temporal"]["frames_uteis"] == 10
    assert corpo["analise_temporal"]["variancia_luminosidade"] >= 0
    assert corpo["analise_temporal"]["movimento_medio"] >= 0
    assert corpo["desafio"] == DESAFIO
    assert isinstance(corpo["desafio_concluido"], bool)
    assert corpo["tempo_processamento_ms"] > 0
    assert isinstance(corpo["limitacoes"], list)
    assert len(corpo["limitacoes"]) >= 2


def test_liveness_sequencia_impressa_reprova_anti_spoofing(client: TestClient) -> None:
    """Ataque impresso (F1) reprova: score ao vivo abaixo do limiar."""
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_F1.jpg", 8),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "320"},
    )
    assert resposta.status_code == 200
    corpo = resposta.json()

    assert corpo["anti_spoofing"]["score_live"] < 0.75
    assert corpo["anti_spoofing"]["apto"] is False
    assert corpo["resultado"] == "reprovado"
    assert corpo["motivo"] is not None
    assert "anti-spoofing" in corpo["motivo"].lower()


def test_liveness_evidencias_malformadas_nao_derruba(client: TestClient) -> None:
    """JSON inválido em evidencias cai para os sinais do servidor."""
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 8),
        data={"desafio": DESAFIO, "frames_intervalo_ms": "320", "evidencias": "{nao-json"},
    )
    assert resposta.status_code == 200
    assert isinstance(resposta.json()["desafio_concluido"], bool)


def test_liveness_evidencias_do_navegador_contam(client: TestClient) -> None:
    """Evidências válidas do navegador têm precedência na decisão."""
    resposta = client.post(
        "/api/v1/laboratorio/liveness",
        files=_sequencia_frames("image_T1.jpg", 8),
        data={
            "desafio": DESAFIO,
            "frames_intervalo_ms": "320",
            "evidencias": '{"piscadas": 3, "boca_aberta": false, "desvio_horizontal": 0.02}',
        },
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["desafio_concluido"] is True
    assert corpo["analise_temporal"]["piscadas"] == 3
    # anti-spoofing aprovado + desafio concluído + todos os frames úteis
    assert corpo["resultado"] == "aprovado_experimental"


# ---------------------------------------------------------------------------
# Integração
# ---------------------------------------------------------------------------


def test_endpoints_expostos_no_openapi(client: TestClient) -> None:
    caminhos = client.get("/openapi.json").json()["paths"]
    assert "/api/v1/laboratorio/face" in caminhos
    assert "/api/v1/laboratorio/liveness" in caminhos
