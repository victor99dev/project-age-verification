from __future__ import annotations

import hmac
import os
import secrets
import time
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

import jwt
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from application.decisao import decidir
from application.documento import leitura_documental as verificar_documento
from application.laboratorio import estimativa_facial, prova_de_vida
from domain.laboratorio import ModeloIndisponivel
from domain.verificacao import MetodoVerificacao as Metodo
from domain.verificacao import StatusVerificacao as Status
from infrastructure import comprovantes
from infrastructure.config import get_settings
from infrastructure.database import get_db
from infrastructure.models import Aplicacao
from infrastructure.sessoes import Verificacao
from presentation.api.v1.laboratorio import _ler_upload

router = APIRouter(tags=["verificações"])
Db = Annotated[Session, Depends(get_db)]
Ativos = {Status.PENDENTE, Status.PROCESSANDO}
DESAFIO = "vire_cabeca"
DEMO_ID = "app_demo_local"
DEMO_ORIGIN = "http://localhost:3001"


class DadosAplicacao(BaseModel):
    nome: str = Field(min_length=1, max_length=120, pattern=r"\S")
    dominios_autorizados: list[str] = Field(min_length=1, max_length=20)
    idade_minima: int = Field(default=18, ge=18, le=120)
    metodos_permitidos: list[Metodo] = Field(min_length=1, max_length=3,
                                           default_factory=lambda: list(Metodo))
    expiracao_sessao_minutos: int = Field(default=15, ge=1, le=1440)


class CriacaoSessao(BaseModel):
    origin: str = Field(max_length=255)


class Token(BaseModel):
    token: str = Field(min_length=1, max_length=4096)


class ValidacaoDemo(Token):
    sessionToken: str = Field(min_length=1, max_length=150)


class CenárioDemo(BaseModel):
    scenario: Literal["real", "approved", "rejected", "inconclusive", "expired"] = "real"


def agora():
    return datetime.now(UTC)


def hash_segredo(value: str) -> str:
    return sha256(value.encode()).hexdigest()


def origem(value):
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError:
        raise HTTPException(422, "Origem inválida.") from None
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if (not parsed.hostname or parsed.username is not None or
        (parsed.scheme != "https" and not (local and parsed.scheme == "http")) or
        (parsed.path or parsed.query or parsed.fragment) or len(value) > 255 or
        any(c.isspace() for c in value) or (port is not None and port < 1)):
        raise HTTPException(422, "Use a origem completa, sem caminho.")
    return f"{parsed.scheme}://{parsed.netloc.lower()}"


def admin(request: Request):
    key = os.getenv("DASHBOARD_ADMIN_KEY", "")
    candidate = request.headers.get("X-Admin-Key", "")
    if get_settings().em_producao and key == "local-dashboard-key":
        raise HTTPException(503, "Configure uma chave administrativa privada.")
    if not key or not hmac.compare_digest(hash_segredo(key), hash_segredo(candidate)):
        raise HTTPException(401, "Chave administrativa necessária.")


def aplicacao(request: Request, db: Session) -> Aplicacao:
    value = request.headers.get("X-API-Key", "")
    app = db.scalar(select(Aplicacao).where(Aplicacao.chave_api_hash == hash_segredo(value)))
    if not value or app is None:
        raise HTTPException(401, "Chave de aplicação inválida.")
    return app


def registro_app(app):
    return {"id": app.id, "nome": app.nome, "dominios_autorizados": app.dominios_autorizados,
            "idade_minima": app.idade_minima, "metodos_permitidos": app.metodos_permitidos,
            "expiracao_sessao_minutos": app.expiracao_sessao_minutos,
            "chave_api_prefixo": app.chave_api_prefixo}


def configurar(db, dados, app):
    values = dados.model_dump(mode="json")
    values["dominios_autorizados"] = list(dict.fromkeys(map(origem, dados.dominios_autorizados)))
    values["metodos_permitidos"] = list(dict.fromkeys(values["metodos_permitidos"]))
    for name, value in values.items():
        setattr(app, name, value)
    db.add(app)
    db.commit()


@router.post("/aplicacoes", status_code=201, dependencies=[Depends(admin)])
def criar_aplicacao(dados: DadosAplicacao, db: Db):
    key = "ak_" + secrets.token_urlsafe(32)
    app = Aplicacao(chave_api_hash=hash_segredo(key), chave_api_prefixo=key[:12])
    configurar(db, dados, app)
    return registro_app(app) | {"apiKey": key}


@router.get("/aplicacoes", dependencies=[Depends(admin)])
def listar_aplicacoes(db: Db):
    return [registro_app(app) for app in db.scalars(select(Aplicacao).where(
        Aplicacao.id != DEMO_ID).order_by(Aplicacao.criado_em.desc()).limit(200))]


@router.put("/aplicacoes/{app_id}", dependencies=[Depends(admin)])
def editar_aplicacao(app_id: str, dados: DadosAplicacao, db: Db):
    app = db.get(Aplicacao, app_id)
    if app is None or app_id == DEMO_ID:
        raise HTTPException(404, "Aplicação não encontrada.")
    if not app.chave_api_prefixo:
        raise HTTPException(409, "Aplicação revogada.")
    configurar(db, dados, app)
    return registro_app(app)


@router.delete("/aplicacoes/{app_id}", status_code=204, dependencies=[Depends(admin)])
def revogar_aplicacao(app_id: str, db: Db):
    app = db.get(Aplicacao, app_id)
    if app is None or app_id == DEMO_ID:
        raise HTTPException(404, "Aplicação não encontrada.")
    # Preserve the technical history and revoke all access to the application.
    app.chave_api_hash = hash_segredo(secrets.token_urlsafe(32))
    app.dominios_autorizados = []
    app.chave_api_prefixo = ""
    db.commit()


def estado(item):
    expires = item.expira_em.replace(tzinfo=UTC)
    return Status.EXPIRADO if item.status in Ativos and expires <= agora() else item.status


def resultado(item):
    status = estado(item)
    face = "facial" in item.evidencias
    doc = "documento" in item.evidencias
    method = "mixed" if face and doc else "document_ocr" if doc else "facial_age_estimation"
    return {"verificationId": item.id, "status": status, "ageThreshold": item.idade_minima,
            "thresholdMet": status == Status.APROVADO_EXPERIMENTAL, "method": method,
            "environment": "sandbox", "certified": False}


def sessao(item):
    return resultado(item) | {"allowedMethods": item.metodos, "challenge": DESAFIO,
                              "expiresAt": item.expira_em.replace(tzinfo=UTC)}


def criar_sessao(db, app, origin, *, expired=False):
    locked_app = db.scalar(select(Aplicacao).where(Aplicacao.id == app.id).with_for_update())
    if origin not in locked_app.dominios_autorizados:
        raise HTTPException(403, "Origem não autorizada.")
    now = agora()
    count = db.scalar(select(func.count()).select_from(Verificacao).where(
        Verificacao.aplicacao_id == app.id, Verificacao.criada_em >= now - timedelta(minutes=1)
    ))
    if count >= get_settings().rate_limit_verificacoes_por_minuto:
        raise HTTPException(429, "Limite de sessões atingido.")
    identifier = "vrf_" + secrets.token_hex(16)
    token = f"{identifier}.{secrets.token_urlsafe(32)}"
    item = Verificacao(id=identifier, aplicacao_id=app.id, token_hash=hash_segredo(token),
                       origin=origin, status=Status.PENDENTE, idade_minima=app.idade_minima,
                       metodos=app.metodos_permitidos, evidencias={}, criada_em=now,
                       expira_em=now + timedelta(minutes=-1 if expired else
                                                  app.expiracao_sessao_minutos),
                       processamento_ms=0.0, consumido=False)
    db.add(item)
    db.commit()
    return item, sessao(item) | {"sessionToken": token}


@router.post("/verificacoes", status_code=201)
def iniciar(dados: CriacaoSessao, request: Request, db: Db):
    return criar_sessao(db, aplicacao(request, db), origem(dados.origin))[1]


@router.get("/verificacoes", dependencies=[Depends(admin)])
def listar_verificacoes(db: Db):
    rows = db.scalars(select(Verificacao).order_by(Verificacao.criada_em.desc()).limit(200))
    return [resultado(row) | {"applicationId": row.aplicacao_id,
                              "createdAt": row.criada_em.replace(tzinfo=UTC),
                              "processingMs": row.processamento_ms} for row in rows]


def carregar(db, request, identifier, *, lock=False, server=False):
    query = select(Verificacao).where(Verificacao.id == identifier)
    item = db.scalar(query.with_for_update() if lock else query)
    if item is None:
        raise HTTPException(404, "Sessão não encontrada.")
    app = db.get(Aplicacao, item.aplicacao_id)
    if item.origin not in app.dominios_autorizados:
        raise HTTPException(403, "Origem não autorizada.")
    if request.headers.get("X-API-Key"):
        if aplicacao(request, db).id != item.aplicacao_id:
            raise HTTPException(404, "Sessão não encontrada.")
    else:
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        if server or not hmac.compare_digest(hash_segredo(token), item.token_hash):
            raise HTTPException(401, "Credencial inválida.")
        if request.headers.get("Origin") not in (None, item.origin):
            raise HTTPException(403, "Origem não autorizada.")
    return item


@router.get("/verificacoes/{identifier}")
def consultar(identifier: str, request: Request, db: Db):
    return sessao(carregar(db, request, identifier))


@router.get("/verificacoes/{identifier}/resultado")
def consultar_resultado(identifier: str, request: Request, db: Db):
    return resultado(carregar(db, request, identifier))


def alterar(item, db, status):
    item.status = status
    db.commit()


def iniciar_captura(db, request, identifier, metodo):
    item = carregar(db, request, identifier, lock=True)
    if estado(item) != Status.PENDENTE:
        raise HTTPException(409, "Sessão indisponível para captura.")
    if metodo not in item.metodos:
        raise HTTPException(403, "Método não permitido.")
    alterar(item, db, Status.PROCESSANDO)
    return item


async def capturar(db, item, metodo, analisar, resumir):
    try:
        dados = await run_in_threadpool(analisar)
        item.evidencias = item.evidencias | {metodo: resumir(dados)}
        if metodo == Metodo.LIVENESS:
            item.evidencias["idade_prova_de_vida"] = dados.get("idade_prova_de_vida", "unknown")
        item.processamento_ms += dados.get("tempo_processamento_ms", 0)
        alterar(item, db, Status.EXPIRADO if estado(item) == Status.EXPIRADO else Status.PENDENTE)
        return dados
    except ModeloIndisponivel:
        alterar(item, db, Status.ERRO)
        raise
    except Exception:
        alterar(item, db, Status.PENDENTE)
        raise


async def ler(file):
    try:
        return await _ler_upload(file, "imagem_invalida")
    finally:
        await file.close()


def classificar_idade_facial(data, limiar):
    age = data.get("idade_estimada")
    if age is None or not data["qualidade"]["apto"]:
        return "unknown"
    margem = get_settings().margem_decisao_anos
    if age < limiar - margem:
        return "below"
    return "above" if age >= limiar + margem else "unknown"


@router.post("/verificacoes/{identifier}/face")
async def face(identifier: str, request: Request, db: Db, file: UploadFile = File(...)):
    item = iniciar_captura(db, request, identifier, Metodo.FACIAL)
    limiar = item.idade_minima

    try:
        payload = await ler(file)
    except Exception:
        alterar(item, db, Status.PENDENTE)
        raise
    data = await capturar(db, item, Metodo.FACIAL, lambda: estimativa_facial(payload),
                         lambda dados: classificar_idade_facial(dados, limiar))
    return {"resultado": data["resultado"], "qualidade_apta": data["qualidade"]["apto"],
            "tempo_processamento_ms": data["tempo_processamento_ms"]}


@router.post("/verificacoes/{identifier}/liveness")
async def liveness(identifier: str, request: Request, db: Db,
                   frames: list[UploadFile] = File(...), desafio: str = Form(...)):
    if not 8 <= len(frames) <= 12 or desafio != DESAFIO:
        raise HTTPException(422, "Envie de 8 a 12 quadros para o desafio da sessão.")
    item = iniciar_captura(db, request, identifier, Metodo.LIVENESS)
    try:
        payload = [await ler(frame) for frame in frames]
    except Exception:
        alterar(item, db, Status.PENDENTE)
        raise
    limiar = item.idade_minima
    comparar_idade = Metodo.FACIAL in item.metodos

    def analisar():
        dados = prova_de_vida(payload, DESAFIO, None)
        if comparar_idade and dados["resultado"] == "aprovado_experimental":
            inicio = time.perf_counter()
            central = estimativa_facial(payload[len(payload) // 2])
            dados["idade_prova_de_vida"] = classificar_idade_facial(central, limiar)
            dados["tempo_processamento_ms"] += (time.perf_counter() - inicio) * 1000
        return dados

    data = await capturar(db, item, Metodo.LIVENESS, analisar,
                         lambda d: {"aprovado_experimental": "above", "reprovado": "below",
                                    "erro": "error"}.get(d["resultado"], "unknown"))
    return {"resultado": data["resultado"], "tempo_processamento_ms": data["tempo_processamento_ms"]}


@router.post("/verificacoes/{identifier}/documento")
async def documento(identifier: str, request: Request, db: Db, file: UploadFile = File(...),
                    selfie: UploadFile | None = File(None)):
    item = iniciar_captura(db, request, identifier, Metodo.DOCUMENTO)
    try:
        payload = await ler(file)
        portrait = await ler(selfie) if selfie else None
    except Exception:
        alterar(item, db, Status.PENDENTE)
        raise

    def resumir(data):
        age, score = data["idade"], data["similaridade"]
        if age is None or (portrait is not None and score is None):
            return "unknown"
        if score is not None and score < data["limiar_similaridade"]:
            return "mismatch"
        return "above" if age >= item.idade_minima else "below"

    data = await capturar(db, item, Metodo.DOCUMENTO,
                         lambda: verificar_documento(payload, portrait), resumir)
    return {"tipo": data["tipo"], "leitura_apta": data["idade"] is not None,
            "perspectiva_corrigida": data["perspectiva_corrigida"],
            "comparacao": "nao_realizada" if portrait is None else item.evidencias["documento"]
            if item.evidencias["documento"] in {"unknown", "mismatch"} else "compativel",
            "tempo_processamento_ms": data["tempo_processamento_ms"], "limitacao": data["limitacao"]}


@router.post("/verificacoes/{identifier}/finalizar")
def finalizar(identifier: str, request: Request, db: Db):
    item = carregar(db, request, identifier, lock=True)
    status = estado(item)
    if status == Status.PROCESSANDO:
        raise HTTPException(409, "Captura em processamento.")
    if status == Status.PENDENTE:
        alterar(item, db, decidir(item.evidencias))
    return resultado(item)


@router.post("/verificacoes/{identifier}/cancelar")
def cancelar(identifier: str, request: Request, db: Db):
    item = carregar(db, request, identifier, lock=True)
    if estado(item) == Status.PENDENTE:
        alterar(item, db, Status.CANCELADO)
    return resultado(item)


def gerar_comprovante(item, db):
    if estado(item) != Status.APROVADO_EXPERIMENTAL or item.consumido:
        raise HTTPException(409, "Comprovante indisponível.")
    if not item.jti:
        item.jti = secrets.token_hex(24)
        item.emitido_em = int(agora().timestamp())
        db.commit()
    expires = item.emitido_em + get_settings().jwt_expiracao_minutos * 60
    if expires <= int(agora().timestamp()):
        raise HTTPException(410, "Comprovante expirado.")
    claims = resultado(item) | {"iss": comprovantes.ISSUER, "aud": item.aplicacao_id,
                                 "jti": item.jti, "iat": item.emitido_em, "exp": expires}
    return comprovantes.emitir(claims)


@router.get("/verificacoes/{identifier}/comprovante")
def comprovante(identifier: str, request: Request, db: Db):
    return {"token": gerar_comprovante(carregar(db, request, identifier, lock=True, server=True), db)}


@router.get("/comprovantes/chave-publica")
def chave_publica():
    return {"algorithm": "RS256", "pem": comprovantes.chave().public_key().public_bytes(
        Encoding.PEM, PublicFormat.SubjectPublicKeyInfo).decode()}


def consumir(db, app_id, token, identifier=None):
    try:
        claims = comprovantes.validar(token, app_id)
    except jwt.InvalidTokenError:
        raise HTTPException(422, "Comprovante inválido ou expirado.") from None
    if (claims.get("status") != Status.APROVADO_EXPERIMENTAL or
        claims.get("environment") != "sandbox" or
        (identifier and claims["verificationId"] != identifier)):
        raise HTTPException(422, "Comprovante fora do escopo.")
    used = db.execute(update(Verificacao).where(
        Verificacao.id == claims["verificationId"], Verificacao.aplicacao_id == app_id,
        Verificacao.jti == claims["jti"], Verificacao.consumido.is_(False),
        Verificacao.status == Status.APROVADO_EXPERIMENTAL,
    ).values(consumido=True))
    if used.rowcount != 1:
        raise HTTPException(409, "Comprovante já usado ou desconhecido.")
    db.commit()


@router.post("/comprovantes/validar")
def validar(dados: Token, request: Request, db: Db):
    consumir(db, aplicacao(request, db).id, dados.token)
    return {"valid": True}


@router.get("/painel/indicadores", dependencies=[Depends(admin)])
def indicadores(db: Db):
    effective_status = case(
        (Verificacao.status.in_(Ativos) & (Verificacao.expira_em <= agora()), "expired"),
        else_=Verificacao.status,
    )
    rows = db.execute(select(effective_status, func.count()).group_by(effective_status))
    statuses = {status: total for status, total in rows}
    average = db.scalar(select(func.avg(Verificacao.processamento_ms)).where(
        Verificacao.processamento_ms > 0)) or 0
    return {"total": sum(statuses.values()), "statuses": statuses, "averageMs": average}


@router.get("/painel/configuracoes", dependencies=[Depends(admin)])
def configuracoes():
    settings = get_settings()
    models = Path(settings.modelos_dir)
    return {"idadeMinima": settings.idade_minima_padrao, "margem": settings.margem_decisao_anos,
            "liveness": settings.liveness_limiar_padrao, "uploadMaxMb": settings.upload_tamanho_max_mb,
            "modelos": {"YuNet": (models / "face_detection_yunet_2023mar.onnx").is_file(),
                        "MiniFASNet": (models / "minifasnet_v2.onnx").is_file(),
                        "SFace": (models / "face_recognition_sface_2021dec.onnx").is_file(),
                        "RapidOCR": find_spec("rapidocr") is not None}}


def exigir_demo(request):
    if (os.getenv("API_ENV", "development") != "development" or
        request.headers.get("Origin") != DEMO_ORIGIN):
        raise HTTPException(404, "Demonstração indisponível.")


@router.post("/demo/sessoes", status_code=201)
def demo_sessao(dados: CenárioDemo, request: Request, db: Db):
    exigir_demo(request)
    app = db.get(Aplicacao, DEMO_ID)
    if not app:
        app = Aplicacao(id=DEMO_ID, nome="Demonstração local", idade_minima=18,
                        chave_api_hash=hash_segredo(secrets.token_urlsafe(32)),
                        chave_api_prefixo="", dominios_autorizados=[DEMO_ORIGIN])
        db.add(app)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            app = db.get(Aplicacao, DEMO_ID)
    item, info = criar_sessao(db, app, DEMO_ORIGIN, expired=dados.scenario == "expired")
    if dados.scenario in {"approved", "rejected", "inconclusive"}:
        item.evidencias = {"documento": {"approved": "above", "rejected": "below",
                                       "inconclusive": "unknown"}[dados.scenario]}
        alterar(item, db, decidir(item.evidencias))
        info = sessao(item) | {"sessionToken": info["sessionToken"]}
    return info


def demo_item(request, db, identifier):
    exigir_demo(request)
    item = carregar(db, request, identifier, lock=True)
    if item.aplicacao_id != DEMO_ID:
        raise HTTPException(404, "Sessão não encontrada.")
    return item


@router.post("/demo/{identifier}/comprovante")
def demo_comprovante(identifier: str, request: Request, db: Db):
    return {"token": gerar_comprovante(demo_item(request, db, identifier), db)}


@router.post("/demo/{identifier}/conteudo")
def demo_conteudo(identifier: str, dados: Token, request: Request, db: Db):
    demo_item(request, db, identifier)
    consumir(db, DEMO_ID, dados.token, identifier)
    return {"conteudo": "Conteúdo fictício liberado pelo servidor após validar o comprovante."}

