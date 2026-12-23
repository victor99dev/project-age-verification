import asyncio
import tempfile
from datetime import date
from io import BytesIO

import cv2
import numpy as np
import pytest
from starlette.datastructures import UploadFile

from application.decisao import decidir
from domain.laboratorio import calcular_idade, detectar_tipo_documento, extrair_data_nascimento
from domain.laboratorio import ModeloIndisponivel
from infrastructure.database import Base, engine
from infrastructure.ia.deteccao_documento import detectar_e_endireizar
from presentation.api.v1 import verificacoes as routes

ORIGIN = "http://localhost:3001"
ADMIN = {"X-Admin-Key": "test-dashboard-key"}


@pytest.fixture
def api(client, monkeypatch):
    monkeypatch.setenv("DASHBOARD_ADMIN_KEY", ADMIN["X-Admin-Key"])
    Base.metadata.create_all(engine)
    try:
        yield client
    finally:
        Base.metadata.drop_all(engine)


def create_app(api, name):
    response = api.post("/api/v1/aplicacoes", headers=ADMIN, json={
        "nome": name, "dominios_autorizados": [ORIGIN], "idade_minima": 18,
        "metodos_permitidos": ["documento"],
    })
    assert response.status_code == 201, response.text
    return {"X-API-Key": response.json()["apiKey"]}


def start(api, key):
    response = api.post("/api/v1/verificacoes", headers=key, json={"origin": ORIGIN})
    assert response.status_code == 201, response.text
    session = response.json()
    return "/api/v1/verificacoes/" + session["verificationId"], {
        "Authorization": "Bearer " + session["sessionToken"], "Origin": ORIGIN,
    }


@pytest.mark.parametrize(("evidence", "status"), [
    ({}, "inconclusive"), ({"facial": "above"}, "inconclusive"),
    ({"facial": "above", "liveness": "above"}, "inconclusive"),
    ({"facial": "above", "liveness": "above", "idade_prova_de_vida": "above"}, "approved_experimental"),
    ({"facial": "below", "documento": "above"}, "inconclusive"),
    ({"documento": "mismatch"}, "rejected"),
    ({"documento": "below"}, "rejected"),
    ({"documento": "above", "liveness": "below"}, "rejected"),
    ({"documento": "unknown"}, "inconclusive"),
    ({"documento": "error"}, "error"),
])
def test_decisao(evidence, status):
    assert decidir(evidence) == status


@pytest.mark.parametrize("kind", ["RG", "CIN", "CNH"])
def test_nascimento(kind):
    assert detectar_tipo_documento([kind]) == kind.lower()
    born = extrair_data_nascimento([kind, "Nascimento: 23/12/2008"])
    assert born == date(2008, 12, 23)
    assert calcular_idade(born, date(2026, 12, 22)) == 17
    assert calcular_idade(born, date(2026, 12, 23)) == 18
    assert extrair_data_nascimento([kind, "Nascimento: 31/02/2008"]) is None
    assert extrair_data_nascimento([kind, "Emissão: 23/12/2008"]) is None


def test_workflow_and_receipt(api, monkeypatch):
    key = create_app(api, "First site")
    other = create_app(api, "Second site")
    path, client_headers = start(api, key)
    assert api.get(path, headers=other).status_code == 404
    assert api.get(path, headers={**client_headers, "Origin": "https://other.test"}).status_code == 403
    assert api.get(path, headers=client_headers).json()["status"] == "pending"
    monkeypatch.setattr(routes, "verificar_documento", lambda *_: {
        "idade": 30, "tipo": "CIN", "similaridade": None, "tempo_processamento_ms": 22.0,
        "perspectiva_corrigida": True, "limitacao": "experimental",
    })
    response = api.post(path + "/documento", headers=client_headers, files={"file": BytesIO(b"test")})
    assert response.json()["leitura_apta"]
    finalized = api.post(path + "/finalizar", headers=client_headers).json()
    assert finalized["status"] == "approved_experimental"
    assert set(finalized) == {
        "verificationId", "status", "ageThreshold", "thresholdMet", "method", "environment", "certified",
    }
    assert api.get(path + "/comprovante", headers=client_headers).status_code == 401
    token = api.get(path + "/comprovante", headers=key).json()
    assert api.get(path + "/comprovante", headers=key).json() == token
    validate = "/api/v1/comprovantes/validar"
    assert api.post(validate, headers=other, json=token).status_code == 422
    assert api.post(validate, headers=key, json=token).json() == {"valid": True}
    assert api.post(validate, headers=key, json=token).status_code == 409
    assert api.get("/api/v1/painel/indicadores", headers=ADMIN).json()["total"] == 1


def test_missing_model_and_cancellation(api, monkeypatch):
    key = create_app(api, "Site")
    path, headers = start(api, key)

    def unavailable(*_):
        raise ModeloIndisponivel("OCR indisponivel")

    monkeypatch.setattr(routes, "verificar_documento", unavailable)
    response = api.post(path + "/documento", headers=headers, files={"file": BytesIO(b"test")})
    assert response.status_code == 503
    assert api.post(path + "/finalizar", headers=headers).json()["status"] == "error"
    assert api.get(path + "/comprovante", headers=key).status_code == 409
    path, headers = start(api, key)
    assert api.post(path + "/cancelar", headers=headers).json()["status"] == "cancelled"


def test_perspective_uses_four_destination_coordinates():
    image = np.zeros((420, 640, 3), dtype=np.uint8)
    bounds = np.array([[60, 35], [575, 65], [550, 360], [75, 385]], dtype=np.int32)
    cv2.fillConvexPoly(image, bounds, (255, 255, 255))
    corrected, detected, changed = detectar_e_endireizar(image)
    assert detected and changed
    assert corrected.shape[:2] != image.shape[:2]
    assert corrected[100, 100, 0] == 255


def test_temporary_upload_is_closed():
    with tempfile.SpooledTemporaryFile(max_size=1) as spool:
        spool.write(b"sample")
        spool.seek(0)
        assert asyncio.run(routes.ler(UploadFile(spool))) == b"sample"
        assert spool.closed


def test_expired(api, monkeypatch):
    monkeypatch.setenv("API_ENV", "development")
    response = api.post("/api/v1/demo/sessoes", headers={"Origin": ORIGIN}, json={"scenario":"expired"})
    assert response.status_code == 201
    assert response.json()["status"] == "expired"

