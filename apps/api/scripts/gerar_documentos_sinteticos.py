"""Gera documentos sintéticos (RG, CIN, CNH) para testes e smoke E2E.

A spec (§9 e §19) exige documentos sintéticos/amostras autorizadas: nada aqui
contém dados reais — nomes, CPFs e datas são inventados.

Uso:
    python scripts/gerar_documentos_sinteticos.py

Saída: tests/fixtures/documento_{rg,cin,cnh}_sintetico.jpg
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAIDA = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

CABECALHOS = {
    "rg": [
        "REPUBLICA FEDERATIVA DO BRASIL",
        "CARTEIRA DE IDENTIDADE",
        "REGISTRO GERAL",
    ],
    "cin": [
        "REPUBLICA FEDERATIVA DO BRASIL",
        "CARTEIRA DE IDENTIDADE NACIONAL",
        "CIN",
    ],
    "cnh": [
        "REPUBLICA FEDERATIVA DO BRASIL",
        "CARTEIRA NACIONAL DE HABILITACAO",
        "DETRAN",
    ],
}

CORPOS = {
    "rg": [
        "NOME: JOAO DA SILVA",
        "DATA DE NASCIMENTO: 15/03/1990",
        "CPF: 123.456.789-00",
        "NATURALIDADE: SAO PAULO",
        "REGISTRO: 123456789",
        "VALIDADE: 15/03/2030",
    ],
    "cin": [
        "NOME: MARIA APARECIDA SOUZA",
        "DATA DE NASCIMENTO: 07/11/2005",
        "CPF: 987.654.321-00",
        "NACIONALIDADE: BRASILEIRA",
        "Nº: 987654321",
        "VALIDADE: 07/11/2035",
    ],
    "cnh": [
        "NOME: CARLOS EDUARDO LIMA",
        "DATA DE NASCIMENTO: 22/01/1985",
        "CPF: 456.789.123-00",
        "CAT: B",
        "Nº: 987654321",
        "VALIDADE: 22/01/2030",
    ],
}


def gerar(tipo: str, caminho: Path) -> None:
    imagem = Image.new("RGB", (1000, 640), (245, 242, 230))
    desenho = ImageDraw.Draw(imagem)
    try:
        fonte_titulo = ImageFont.truetype("arialbd.ttf", 32)
        fonte = ImageFont.truetype("arial.ttf", 27)
    except OSError:
        fonte_titulo = ImageFont.load_default()
        fonte = fonte_titulo

    # Borda forte (facilita a detecção do quadrilátero).
    desenho.rectangle([6, 6, 993, 633], outline=(15, 15, 40), width=6)
    y = 30
    for linha in CABECALHOS[tipo]:
        desenho.text((40, y), linha, fill=(20, 20, 60), font=fonte_titulo)
        y += 50
    y += 14
    for linha in CORPOS[tipo]:
        desenho.text((40, y), linha, fill=(10, 10, 10), font=fonte)
        y += 52
    # Retângulo "foto" fictícia.
    desenho.rectangle([700, 170, 940, 470], fill=(170, 175, 180), outline=(60, 60, 60), width=2)

    imagem.save(caminho, quality=95)
    print(f"[ok] {caminho.name}")


if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    for tipo in CABECALHOS:
        gerar(tipo, SAIDA / f"documento_{tipo}_sintetico.jpg")
