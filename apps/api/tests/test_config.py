"""Testes das configurações e do domínio."""

from __future__ import annotations

from infrastructure.config import Settings
from domain.verificacao import MetodoVerificacao, StatusVerificacao


def test_limiar_padrao_e_18() -> None:
    assert Settings().idade_minima_padrao == 18


def test_origens_cors_sao_parseadas() -> None:
    settings = Settings(api_cors_origins="http://localhost:3000, http://localhost:3001")
    assert settings.cors_origins_list == ["http://localhost:3000", "http://localhost:3001"]


def test_todos_os_estados_da_spec_estao_presentes() -> None:
    esperados = {
        "pending",
        "processing",
        "approved_experimental",
        "rejected",
        "inconclusive",
        "expired",
        "cancelled",
        "error",
    }
    assert {estado.value for estado in StatusVerificacao} == esperados


def test_metodos_de_verificacao() -> None:
    assert {metodo.value for metodo in MetodoVerificacao} == {"facial", "liveness", "documento"}
