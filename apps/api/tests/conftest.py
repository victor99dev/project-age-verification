"""Fixtures compartilhadas: banco em memória e app de teste."""

from __future__ import annotations

import os
from pathlib import Path

# Definir ANTES de importar a aplicação (a config é cacheada no primeiro uso)
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["API_ENV"] = "test"
# Modelos de IA dos testes de inferência (relativos a este arquivo, não ao cwd)
os.environ.setdefault(
    "MODELOS_DIR", str(Path(__file__).resolve().parent.parent / "models")
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    from presentation.main import create_app

    with TestClient(create_app()) as teste:
        yield teste
