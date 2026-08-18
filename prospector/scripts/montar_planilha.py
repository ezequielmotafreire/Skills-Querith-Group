#!/usr/bin/env python3
# montar_planilha.py — gera o documento de entrega de leads a partir do arquivo de leads brutos
# Uso: python3 montar_planilha.py leads_raw.txt [saida_prefixo] [--formato xlsx|csv|pdf]
#
# Por padrão gera todos os formatos (xlsx, csv e pdf). Com --formato, gera só o escolhido.
#
# O arquivo de entrada tem uma empresa por linha, separada por TAB:
#   nome\ttelefone\tendereco\tcategoria\tbusca
# (colunas opcionais são toleradas; deduplica por telefone, ou por nome se não houver telefone)
import argparse
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

COLUNAS = ["nome", "telefone", "endereco", "categoria", "busca", "status"]

TEL_RE = re.compile(r"\(?\d{2}\)?\s*\d{4,5}-?\d{4}")


def parse_linha(linha: str) -> dict:
    partes = [p.strip() for p in linha.split("\t")]
    registro = {"nome": "", "telefone": "", "endereco": "", "categoria": "", "busca": ""}
    if not partes:
        return registro
    registro["nome"] = partes[0]
    for valor in partes[1:]:
        if TEL_RE.search(valor) and not registro["telefone"]:
            registro["telefone"] = valor
        elif valor in ("", "sem_telefone"):
            continue
        elif not registro["endereco"] and re.search(r"[Rr]ua|Praça|Praca|Av\.?|Al\.?|R\.?|Tv\.|Travessa|Quadra|Rod\.|s/n", valor):
            registro["endereco"] = valor
        elif not registro["categoria"]:
            registro["categoria"] = valor
        elif not registro["busca"]:
            registro["busca"] = valor
    return registro


def normaliza_telefone(tel: str) -> str:
    return re.sub(r"[^0-9]", "", tel)


def escreve_xlsx(resultado: list[dict], caminho: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "leads"
    cabecalho = COLUNAS
    ws.append(cabecalho)
    for cel in ws[1]:
        cel.font = Font(bold=True)
        cel.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
    for reg in resultado:
        ws.append([reg.get(c, "") for c in COLUNAS])
    for i, col in enumerate(COLUNAS, start=1):
        largura = max([len(str(reg.get(col, ""))) for reg in resultado] + [len(col)]) + 2
        ws.column_dimensions[get_column_letter(i)].width = min(largura, 60)
    wb.save(caminho)


def escreve_csv(resultado: list[dict], caminho: Path) -> None:
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=COLUNAS, delimiter=";")
        writer.writeheader()
        writer.writerows(resultado)


def _escapa(texto: str) -> str:
    """Escapa caracteres especiais do markup do reportlab."""
    return (str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def escreve_pdf(resultado: list[dict], caminho: Path) -> None:
    """Escreve o relatório PDf de leads com cabeçalho e tabela."""
    doc = SimpleDocTemplate(
        str(caminho), pagesize=A4,
        rightMargin=15 * mm, leftMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle("titulo", parent=estilos["Title"], spaceAfter=6 * mm, fontSize=18)
    categoria = ParagraphStyle("categoria", parent=estilos["Normal"], spaceAfter=6 * mm, fontSize=11)
    normal = ParagraphStyle("normal", parent=estilos["Normal"], fontSize=8)

    partes = []
    partes.append(Paragraph("Leads coletados", titulo))
    partes.append(Paragraph(
        f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')} · Total de leads: {len(resultado)}", categoria))
    partes.append(Spacer(1, 4 * mm))

    dados = [["Nome", "Telefone", "Endereço", "Categoria", "Status"]]
    for reg in resultado:
        dados.append([
            Paragraph(_escapa(reg.get("nome", "")), normal),
            Paragraph(_escapa(reg.get("telefone", "")), normal),
            Paragraph(_escapa(reg.get("endereco", "")), normal),
            Paragraph(_escapa(reg.get("categoria", "")), normal),
            Paragraph(_escapa(reg.get("status", "")), normal),
        ])

    tabela = Table(dados, repeatRows=1, colWidths=[40 * mm, 28 * mm, 55 * mm, 40 * mm, 25 * mm])
    tabela.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DDEBF7")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    partes.append(tabela)
    doc.build(partes)


def main() -> None:
    ap = argparse.ArgumentParser(description="Monta o documento de entrega de leads")
    ap.add_argument("entrada", help="leads_raw.txt")
    ap.add_argument("saida", nargs="?", default=None, help="prefixo de saída (default: leads)")
    ap.add_argument("--formato", nargs="+", choices=["xlsx", "csv", "pdf"], default=["xlsx", "csv"],
                    help="formato(s) a gerar (default: xlsx csv)")
    args = ap.parse_args()

    entrada = Path(args.entrada)
    prefixo = Path(args.saida) if args.saida else entrada.parent / "leads"

    registros = []
    for linha in entrada.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha:
            registros.append(parse_linha(linha))

    vistos_telefone = {}
    vistos_nome = {}
    resultado = []
    duplicados = descartados = 0
    for reg in registros:
        if reg["nome"].lower() == "descartados" or reg.get("status") == "descartado":
            descartados += 1
            continue
        tel = normaliza_telefone(reg["telefone"])
        nome = reg["nome"].lower()
        if tel and tel in vistos_telefone:
            duplicados += 1
            continue
        if tel:
            vistos_telefone[tel] = True
        if not tel and nome in vistos_nome:
            duplicados += 1
            continue
        vistos_nome[nome] = True
        if not tel:
            reg["status"] = "sem_telefone"
        resultado.append(reg)

    gerados = []
    for fmt in args.formato:
        caminho = prefixo.with_suffix(f".{fmt}")
        if fmt == "xlsx":
            escreve_xlsx(resultado, caminho)
        elif fmt == "csv":
            escreve_csv(resultado, caminho)
        elif fmt == "pdf":
            escreve_pdf(resultado, caminho)
        gerados.append(str(caminho))

    print(f"leads únicos: {len(resultado)}")
    print(f"duplicados removidos: {duplicados}")
    print(f"descartados: {descartados}")
    print("gerados:")
    for g in gerados:
        print(f"  {g}")


if __name__ == "__main__":
    main()