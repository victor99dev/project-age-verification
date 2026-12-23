"""Testes do endpoint de saúde."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_retorna_ok(client: TestClient) -> None:
    resposta = client.get("/api/v1/health")
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["status"] == "ok"
    assert corpo["database"] == "ok"
    assert corpo["service"] == "age-verification-api"
    assert corpo["latency_ms"] >= 0


def test_raiz_expoe_documentacao(client: TestClient) -> None:
    resposta = client.get("/")
    assert resposta.status_code == 200
    assert resposta.json()["docs"] == "/docs"


def test_openapi_disponivel(client: TestClient) -> None:
    resposta = client.get("/openapi.json")
    assert resposta.status_code == 200
    assert "/api/v1/health" in resposta.json()["paths"]


def test_cors_restrito_por_padrao(client: TestClient) -> None:
    resposta = client.get("/api/v1/health", headers={"Origin": "http://localhost:3000"})
    assert resposta.headers.get("access-control-allow-origin") == "http://localhost:3000"

    resposta_estrana = client.get("/api/v1/health", headers={"Origin": "http://evil.test"})
    assert "access-control-allow-origin" not in resposta_estrana.headers
