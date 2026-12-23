"""Domínio do Laboratório experimental (Fases 2, 3 e 4): tipos e regras puras.

Este módulo não depende de infraestrutura nem de framework: contém apenas
estruturas de dados, constantes de negócio e funções de decisão. A inferência
de IA vive em ``infrastructure.ia`` e a orquestração em ``application``.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date


# ---------------------------------------------------------------------------
# Erros de negócio
# ---------------------------------------------------------------------------


class ModeloIndisponivel(Exception):
    """Modelo de IA ausente ou falho no servidor (HTTP 503 na apresentação)."""


class ImagemInvalida(Exception):
    """Entrada de imagem/frame rejeitada (HTTP 422 na apresentação).

    ``codigo`` segue o contrato da API: ``imagem_invalida``, ``frame_invalido``,
    ``frames_insuficientes``, ``frames_excedentes`` ou ``desafio_invalido``.
    """

    def __init__(self, codigo: str, detalhe: str) -> None:
        super().__init__(detalhe)
        self.codigo = codigo
        self.detalhe = detalhe


# ---------------------------------------------------------------------------
# Tipos
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RostoDetecado:
    """Rosto detectado no servidor (YuNet): caixa em pixels + 5 landmarks.

    Ordem dos landmarks conforme o YuNet: olho esquerdo, olho direito, nariz,
    canto esquerdo da boca, canto direito da boca.
    """

    esquerda: int
    topo: int
    largura: int
    altura: int
    landmarks: tuple[tuple[float, float], ...]
    pontuacao: float

    @property
    def centro(self) -> tuple[float, float]:
        return (self.esquerda + self.largura / 2, self.topo + self.altura / 2)

    @property
    def tamanho(self) -> int:
        """Lado menor da caixa — métrica de qualidade espelhada do frontend."""
        return min(self.largura, self.altura)


@dataclass(frozen=True, slots=True)
class EvidenciasNavegador:
    """Sinais de landmarks (478 pontos) medidos no navegador e enviados na prova
    de vida. Atributos ausentes/inválidos ficam ``None`` e o backend cai para
    a própria heurística de baixa precisão."""

    piscadas: int | None = None
    boca_aberta: bool | None = None
    desvio_horizontal: float | None = None

    @property
    def possui_alguna(self) -> bool:
        return any(v is not None for v in (self.piscadas, self.boca_aberta, self.desvio_horizontal))


@dataclass(frozen=True, slots=True)
class SinaisServidor:
    """Sinais temporais medidos pelo backend a partir dos frames recebidos."""

    piscadas: int = 0
    desvio_horizontal: float = 0.0
    variacao_boca: float = 0.0


# ---------------------------------------------------------------------------
# Constantes de negócio
# ---------------------------------------------------------------------------

DESAFIOS_VALIDOS: frozenset[str] = frozenset({"pisque", "vire_cabeca", "abra_boca"})

# Faixas etárias exibidas no Laboratório (mesma convenção do contrato: "25-34").
FAIXAS_ETARIAS: tuple[tuple[int, int], ...] = (
    (0, 17),
    (18, 24),
    (25, 34),
    (35, 44),
    (45, 54),
    (55, 64),
    (65, 74),
    (75, 120),
)

# Limiares de conclusão de desafio. Os valores vêm da medição no navegador
# (blendshapes/landmarks) quando há evidências; os de servidor são mais
# permissivos porque a heurística de fallback é grosseira (10 frames em ~3 s
# dificilmente captam 3 piscadas completas).
LIMIAR_PISCADAS_EVIDENCIA = 2
LIMIAR_PISCADAS_SERVIDOR = 1
LIMIAR_DESVIO_CABECA_EVIDENCIA = 0.15
LIMIAR_DESVIO_CABECA_SERVIDOR = 0.12
LIMIAR_VARIACAO_BOCA = 0.05

LIMITACOES_PROVA_DE_VIDA: tuple[str, ...] = (
    "Não detecta máscara 3D, deepfake em vídeo ou injeção de stream.",
    "Anti-spoofing experimental: classificação única (MiniFASNet V2) em CPU, "
    "com limiar configurável; não substitui prova de vida certificada.",
    "Sem evidências do navegador, a conclusão do desafio usa heurística de "
    "baixa precisão no servidor (regiões de olhos/boca estimadas).",
)

LIMITACAO_IDADE = "Idade aparente estimada por IA; não comprova idade cronológica."


# ---------------------------------------------------------------------------
# Regras puras
# ---------------------------------------------------------------------------


def faixa_etaria(idade: int) -> str:
    """Retorna o rótulo da faixa etária para uma idade em anos."""
    for inicio, fim in FAIXAS_ETARIAS:
        if inicio <= idade <= fim:
            return f"{inicio}-{fim}"
    return f"{FAIXAS_ETARIAS[-1][0]}-{FAIXAS_ETARIAS[-1][1]}"


def interpretar_evidencias(bruto: str | None) -> EvidenciasNavegador:
    """Converte o campo opcional ``evidencias`` (JSON) do navegador.

    Entrada ausente, malformada ou com tipos errados não derruba a requisição:
    cada atributo inválido vira ``None`` e o backend usa o sinal próprio.
    """
    if not bruto or not bruto.strip():
        return EvidenciasNavegador()
    try:
        dados = json.loads(bruto)
    except (json.JSONDecodeError, TypeError):
        return EvidenciasNavegador()
    if not isinstance(dados, dict):
        return EvidenciasNavegador()

    piscadas: int | None = None
    if isinstance(dados.get("piscadas"), (int, float)) and not isinstance(
        dados.get("piscadas"), bool
    ):
        piscadas = max(0, min(60, int(dados["piscadas"])))

    boca_aberta: bool | None = None
    if isinstance(dados.get("boca_aberta"), bool):
        boca_aberta = dados["boca_aberta"]

    desvio: float | None = None
    if isinstance(dados.get("desvio_horizontal"), (int, float)) and not isinstance(
        dados.get("desvio_horizontal"), bool
    ):
        desvio = max(0.0, min(2.0, float(dados["desvio_horizontal"])))

    return EvidenciasNavegador(
        piscadas=piscadas, boca_aberta=boca_aberta, desvio_horizontal=desvio
    )


def desafio_concluido(
    desafio: str,
    *,
    evidencias: EvidenciasNavegador,
    sinais: SinaisServidor,
) -> bool:
    """Avalia a conclusão do desafio ativo.

    As evidências do navegador (478 landmarks + blendshapes) têm precedência;
    sem elas, usam-se os sinais heurísticos do servidor, com limiares mais
    permissivos documentados nas constantes acima.
    """
    if desafio == "pisque":
        if evidencias.piscadas is not None:
            return evidencias.piscadas >= LIMIAR_PISCADAS_EVIDENCIA
        return sinais.piscadas >= LIMIAR_PISCADAS_SERVIDOR

    if desafio == "vire_cabeca":
        if evidencias.desvio_horizontal is not None:
            return evidencias.desvio_horizontal >= LIMIAR_DESVIO_CABECA_EVIDENCIA
        return sinais.desvio_horizontal >= LIMIAR_DESVIO_CABECA_SERVIDOR

    if desafio == "abra_boca":
        if evidencias.boca_aberta is not None:
            return evidencias.boca_aberta
        return sinais.variacao_boca >= LIMIAR_VARIACAO_BOCA

    return False


def decidir_prova_de_vida(
    *,
    score_live: float | None,
    limiar: float,
    frames_uteis: int,
    minimo_frames_uteis: int,
    total_frames: int,
    concluido: bool,
) -> tuple[str, str | None]:
    """Decisão do Laboratório para a prova de vida (espelha a lógica do motor
    de decisão da Fase 5: evidências insuficientes nunca aprovam).

    Retorna ``(resultado, motivo)`` com resultado em
    ``aprovado_experimental | reprovado | inconclusivo``.
    """
    if frames_uteis == 0:
        return "inconclusivo", "nenhum_rosto_detectado"
    if frames_uteis < minimo_frames_uteis:
        return "inconclusivo", "frames_com_rosto_insuficientes"
    if score_live is None:
        return "inconclusivo", "anti_spoofing_sem_dados"
    if score_live < limiar:
        return "reprovado", "anti_spoofing_reprovado"
    if not concluido:
        return "inconclusivo", "desafio_nao_concluido"
    if frames_uteis < total_frames:
        # Aprova, mas registra que parte da sequência não teve rosto utilizável.
        return "aprovado_experimental", "frames_sem_rosto_ignorados"
    return "aprovado_experimental", None


# ---------------------------------------------------------------------------
# Verificação documental (Fase 4) — regras puras
# ---------------------------------------------------------------------------


class DocumentoInvalido(Exception):
    """Entrada de documento rejeitada (HTTP 422 na apresentação).

    ``codigo`` segue o contrato: ``documento_sem_texto`` etc.
    """

    def __init__(self, codigo: str, detalhe: str) -> None:
        super().__init__(detalhe)
        self.codigo = codigo
        self.detalhe = detalhe


LIMITACAO_LEITURA_DOCUMENTAL = (
    "Leitura documental, não autenticação: extrair texto não prova "
    "a autenticidade do documento."
)

LIMITACOES_DOCUMENTO: tuple[str, ...] = (
    LIMITACAO_LEITURA_DOCUMENTAL,
    "OCR experimental em CPU (PP-OCRv6): texto distorcido, sombreado ou "
    "baixo contraste pode passar ilegível.",
    "Idade calculada a partir da data de nascimento lida; erro de leitura "
    "altera a idade. Não integra consultas governamentais.",
    "Comparação facial experimental não habilitada nesta build: os pesos "
    "do melhor candidato (SFace) têm licença de uso comercial não confirmada.",
)

# Rótulos de campos por documento (pt-BR, tolerantes a maiúsculas/acentos).
_ROTULOS_NOME = ("NOME", "NOME COMPLETO")
_ROTULOS_NASCIMENTO = ("NASCIMENTO", "DATA DE NASCIMENTO", "DT. NASCIMENTO")
_ROTULOS_NUMERO = ("REGISTRO", "Nº", "N°", "NUMERO", "NÚMERO", "IDENTIDADE", "CTPS")
_ROTULOS_CPF = ("CPF",)

# Padrões de extração.
_RE_DATA_BR = re.compile(r"\b(\d{2})[/-](\d{2})[/-](\d{4})\b")
_RE_CPF = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b\d{11}\b")
_RE_NUMERO_DOC = re.compile(r"\b\d{6,12}\b")

# Faixa de anos plausível para data de nascimento (evita pegar "validade").
_ANO_MIN, _ANO_MAX = 1900, date.today().year


def _limpar(texto: str) -> str:
    """Maiúsculas sem acento para comparação tolerante de rótulos."""
    mapa = str.maketrans("ÁÀÂÃÄÉÈÊËÍÌÎÏÓÒÔÕÖÚÙÛÜÇ", "AAAAAEEEEIIIIOOOOOUUUUC")
    return texto.upper().translate(mapa)


def detectar_tipo_documento(textos: list[str]) -> str | None:
    """Classifica o documento por palavras-chave (rg | cin | cnh | None)."""
    unido = _limpar(" ".join(textos))
    if "CARTEIRA NACIONAL DE HABILITACAO" in unido or re.search(r"\bCNH\b", unido):
        return "cnh"
    if "CARTEIRA DE IDENTIDADE NACIONAL" in unido or re.search(r"\bCIN\b", unido):
        return "cin"
    if (
        "CARTEIRA DE IDENTIDADE" in unido
        or "REGISTRO GERAL" in unido
        or re.search(r"\bRG\b", unido)
    ):
        return "rg"
    return None


def _data_valida(dia: int, mes: int, ano: int) -> bool:
    if not (_ANO_MIN <= ano <= _ANO_MAX and 1 <= mes <= 12 and 1 <= dia <= 31):
        return False
    try:
        date(ano, mes, dia)
    except ValueError:
        return False
    return True


def extrair_data_nascimento(textos: list[str]) -> date | None:
    """Exige uma data válida associada ao campo Nascimento."""
    datas = set()
    for index, linha in enumerate(textos):
        _, rotulo, apos = _limpar(linha).partition("NASCIMENTO")
        if not rotulo:
            continue
        match = _RE_DATA_BR.match(apos.lstrip(" :.-"))
        if not match and not apos.strip(" :.-") and index + 1 < len(textos):
            match = _RE_DATA_BR.match(textos[index + 1].strip())
        if not match:
            continue
        dia, mes, ano = (int(value) for value in match.groups())
        if not _data_valida(dia, mes, ano):
            return None
        data = date(ano, mes, dia)
        if data > date.today():
            return None
        datas.add(data)
    return datas.pop() if len(datas) == 1 else None


def calcular_idade(data_nascimento: date, hoje: date | None = None) -> int:
    """Idade cronológica em anos completos."""
    hoje = hoje or date.today()
    idade = hoje.year - data_nascimento.year
    if (hoje.month, hoje.day) < (data_nascimento.month, data_nascimento.day):
        idade -= 1
    return max(0, idade)


def campos_encontrados(textos: list[str]) -> dict[str, bool]:
    """Presenças de campos (sem expor valores — minimização de dados)."""
    unido = _limpar(" ".join(textos))
    return {
        "nome": any(r in unido for r in _ROTULOS_NOME),
        "data_nascimento": any(r in unido for r in _ROTULOS_NASCIMENTO)
        or extrair_data_nascimento(textos) is not None,
        "numero_documento": any(r in unido for r in _ROTULOS_NUMERO)
        or any(_RE_NUMERO_DOC.search(l) for l in textos),
        "cpf": any(r in unido for r in _ROTULOS_CPF)
        or any(_RE_CPF.search(l) for l in textos),
    }


def avaliar_legibilidade(
    confianca_media: float, campos: dict[str, bool], texto_detectado: bool
) -> tuple[bool, str | None]:
    """Retorna ``(ilegivel, motivo)`` conforme o contrato."""
    if not texto_detectado:
        return True, "nenhum_texto_detectado"
    if confianca_media < 0.60:
        return True, "texto_com_confianca_baixa"
    if not any(campos.values()):
        return True, "campos_obrigatorios_ausentes"
    return False, None


def decidir_leitura_documental(
    *,
    data_nascimento: date | None,
    ilegivel: bool,
    motivo_ilegibilidade: str | None,
) -> tuple[str, str | None]:
    """Retorna ``(resultado, motivo)``: leitura_realizada | inconclusivo."""
    if ilegivel:
        return "inconclusivo", motivo_ilegibilidade or "texto_ilegivel"
    if data_nascimento is None:
        return "inconclusivo", "data_nascimento_nao_encontrada"
    return "leitura_realizada", None
