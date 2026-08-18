#!/usr/bin/env python3
# validar_whatsapp.py — valida se os telefones dos leads têm WhatsApp ativo e qual o nome do perfil
# Uso: validar_whatsapp.py leads.csv [saida_prefixo] [opcoes]
#   --limite N      valida no máximo N números (ordem do CSV)
#   --amostra N     valida N números aleatórios (amostragem para lotes grandes)
#   --intervalo S   pausa entre validações em segundos (default 4; anti-bot)
#   --seed X        semente da amostragem para resultados reprodutíveis
#   --perfil NAME   perfil do Chrome a reusar (ex.: "Profile 2"). Sem isso, o agent-browser
#                   usa a sessão headless própria (sem login).
#
# Requer: agent-browser instalado e WhatsApp Web logado. Se --perfil for passado, o
# WhatsApp já deve estar logado naquele perfil do Chrome (abra web.whatsapp.com nele e
# escaneie o QR uma vez). O profile do Chrome precisa estar com o Chrome fechado.
#
# Para cada telefone: abre web.whatsapp.com/send?phone=<internacional> e classifica.
# Este script é somente leitura: não clica em enviar, não preenche mensagens e não dispara contatos.
#
# Classificação:
#   ativo   — chat abre com nome do perfil no cabeçalho (nome também valida pertencimento)
#   inativo — dialog "o número X não está no WhatsApp"
#   sem_numero — linha sem telefone no CSV
#   errado  — formato de número inválido no CSV
#   nao_logado — WhatsApp Web sem sessão (pede QR code)
#
# Saída: leads_validados.{csv,xlsx,pdf} com as colunas extras "status_whatsapp", "nome_whatsapp", "validacao"
# Por padrão gera os 3 formatos; com --formato, gera só o(s) escolhido(s).
import argparse
import csv
import random
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path

from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# padrões de texto da UI do WhatsApp Web (pt-BR e en) — detectados via snapshot
PADROES_NAO_REGISTRADO = [
    "não está no whatsapp", "nao esta no whatsapp", "não está no whatsapp",
    "not on whatsapp", "isn't on whatsapp", "is not on whatsapp",
    "phone number shared via url is invalid", "número de telefone compartilhado via url é inválido",
]
PADROES_NAO_LOGADO = [
    "conectar com número de telefone", "entrar com número de telefone",
    "escaneie para entrar", "escaneie o qr code", "qr code", "scan the qr",
]
# quando há sessão, a tela principal do WhatsApp Web mostra esses marcadores
PADROES_LOGADO = ["novo chat", "pesquisar ou começar uma nova conversa", "conversas"]
# o chat aberto mostra um input "Digite uma mensagem para +55 ..." no rodapé
CHAT_ABERTO = re.compile(r'digite uma mensagem para')
# o nome do perfil fica no header do chat: button logo após "Dados do perfil",
# com o nome limpo no primeiro StaticText dentro do bloco do botão
HEADER_PERFIL = re.compile(
    r'- button "Dados do perfil"[\s\S]{0,200}?- button "[^"]+" \[[^\]]+\]\s*(?:- StaticText "([^"]+)")?',
    re.IGNORECASE,
)


def limpa_telefone(tel: str) -> str:
    return re.sub(r"\D", "", tel)


def para_internacional(tel: str) -> str:
    """(99) 98511-4073 -> 5599985114073; mantém DDI se já presente."""
    d = limpa_telefone(tel)
    if d.startswith("55") and len(d) >= 12:
        d = d[2:]
    if len(d) == 10:
        d = "9" + d  # 10 dígitos: assume celular para o link direto
    return "55" + d


def candidatos_whatsapp(tel: str) -> list[str]:
    """Gera números internacionais a tentar na validação, do mais provável ao menos.

    Regras:
    - 11 dígitos nacionais (DDD + 9 + 8): só um candidato (celular).
    - 10 dígitos nacionais (DDD + 8): ambíguo — sem o 9 (fixo) primeiro,
      depois com o 9 (celular pré-2017). A validação decide qual existe.
    - Já com DDI 55: normaliza e reavalia.
    - Sem telefone: lista vazia.
    """
    d = limpa_telefone(tel)
    if not d:
        return []
    if d.startswith("55") and len(d) >= 12:
        d = d[2:]
    if len(d) == 10:
        return ["55" + d, "55" + "9" + d]
    return ["55" + d]


def link_whatsapp(numero: str) -> str:
    """Link clicável do WhatsApp, sem mensagem pré-definida."""
    return f"https://wa.me/{numero}"


def executa(cmd: list[str]) -> str:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    return r.stdout + r.stderr


class Wa:
    """Wrapper do agent-browser. Passa --profile em todos os comandos quando definido."""

    def __init__(self, perfil: str | None):
        self.prefixo = ["--profile", perfil] if perfil else []

    def run(self, *args: str) -> str:
        return executa(["agent-browser", *self.prefixo, *args])

    def snapshot(self) -> str:
        return self.run("snapshot")

    def snapshot_baixo(self) -> str:
        return self.snapshot().lower()

    def titulo(self) -> str:
        return self.run("get", "title").strip()


def confere_login(wa: Wa) -> bool:
    """Abre o WhatsApp Web e confere se há sessão. True se logado."""
    wa.run("open", "https://web.whatsapp.com")
    for _ in range(5):
        time.sleep(3)
        s = wa.snapshot_baixo()
        for p in PADROES_LOGADO:
            if p in s:
                return True
        for p in PADROES_NAO_LOGADO:
            if p in s:
                return False
    return False


def verifica_numero(wa: Wa, candidatos: list[str]) -> tuple[str, str, str]:
    """Tenta cada candidato até achar um chat aberto. Retorna (status, nome, numero_ativo).

    Para cada número: abre o chat e faz polling (máx 5x). Se o WhatsApp disser que o
    número não está registrado, passa ao próximo candidato. Se pedir login, encerra com
    nao_logado (não faz sentido tentar o resto). Se o chat abrir, extrai o nome do perfil.
    """
    for numero in candidatos:
        url = f"https://web.whatsapp.com/send?phone={numero}"
        wa.run("open", url)
        for _ in range(5):
            time.sleep(3)
            s = wa.snapshot()
            sb = s.lower()
            if any(p in sb for p in PADROES_NAO_LOGADO):
                return "nao_logado", "", ""
            if any(p in sb for p in PADROES_NAO_REGISTRADO):
                break  # número não existe — tenta o próximo candidato
            if CHAT_ABERTO.search(sb):
                m = HEADER_PERFIL.search(s)
                if m and m.group(1):
                    return "ativo", m.group(1).strip(), numero
                m2 = re.search(r'- button "Dados do perfil"[\s\S]{0,200}?- button "([^"]+)"', s)
                if m2:
                    nome = re.split(r"\s+visto|\s+online|\s+digitando", m2.group(1))[0].strip()
                    if nome:
                        return "ativo", nome, numero
                return "ativo", "", numero
    return "inativo", "", ""


def classifica_telefone(wa: Wa, tel: str) -> dict:
    """Classifica um telefone, preenchendo status_whatsapp, nome_whatsapp, link_whatsapp e validacao."""
    tel = tel.strip()
    if not tel:
        return {"status_whatsapp": "sem_numero", "nome_whatsapp": "", "link_whatsapp": "", "validacao": "sem telefone no CSV"}
    candidatos = [c for c in candidatos_whatsapp(tel) if 12 <= len(c) <= 15]
    if not candidatos:
        return {"status_whatsapp": "errado", "nome_whatsapp": "", "link_whatsapp": "", "validacao": f"formato inesperado: {limpa_telefone(tel)!r}"}
    status, nome, numero_ativo = verifica_numero(wa, candidatos)
    if status == "ativo":
        return {
            "status_whatsapp": status,
            "nome_whatsapp": nome,
            "link_whatsapp": link_whatsapp(numero_ativo),
            "validacao": f"WhatsApp ativo: {nome}",
        }
    return {"status_whatsapp": status, "nome_whatsapp": "", "link_whatsapp": "", "validacao": nome}


def escreve_xlsx(resultado: list[dict], caminho: Path) -> None:
    """Escreve leads_validados.xlsx com hiperlink real na coluna link_whatsapp."""
    if not resultado:
        return
    from openpyxl import Workbook

    campos = list(resultado[0].keys())
    wb = Workbook()
    ws = wb.active
    ws.title = "leads"
    ws.append(campos)
    for cel in ws[1]:
        cel.font = Font(bold=True)
        cel.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
    for reg in resultado:
        ws.append([reg.get(c, "") for c in campos])
    if "link_whatsapp" in campos:
        li = campos.index("link_whatsapp") + 1
        for i, reg in enumerate(resultado, start=2):
            link = reg.get("link_whatsapp", "")
            if link:
                cel = ws.cell(row=i, column=li)
                cel.hyperlink = link
                cel.style = "Hyperlink"
    for i, col in enumerate(campos, start=1):
        largura = max([len(str(reg.get(col, ""))) for reg in resultado] + [len(col)]) + 2
        ws.column_dimensions[get_column_letter(i)].width = min(largura, 60)
    wb.save(caminho)


def _escapa(texto: str) -> str:
    """Escapa caracteres especiais do markup do reportlab."""
    return (str(texto).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def escreve_pdf(resultado: list[dict], caminho: Path) -> None:
    """Escreve leads_validados.pdf com cabeçalho, resumo por status e tabela de leads."""
    doc = SimpleDocTemplate(
        str(caminho), pagesize=A4,
        rightMargin=15 * mm, leftMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
    )
    estilos = getSampleStyleSheet()
    titulo = ParagraphStyle("titulo", parent=estilos["Title"], spaceAfter=6 * mm, fontSize=18)
    normal = ParagraphStyle("normal", parent=estilos["Normal"], fontSize=9)
    link = ParagraphStyle("link", parent=normal, textColor=colors.blue)

    partes = []
    partes.append(Paragraph("Leads validados — WhatsApp", titulo))
    partes.append(Paragraph(
        f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M')} · Total de leads: {len(resultado)}", normal))
    partes.append(Spacer(1, 4 * mm))

    for st in ("ativo", "inativo", "sem_numero", "errado", "nao_logado"):
        qtd = sum(1 for r in resultado if r.get("status_whatsapp") == st)
        if qtd:
            partes.append(Paragraph(f"<b>{st}:</b> {qtd}", normal))
    partes.append(Spacer(1, 4 * mm))

    dados = [["Nome", "Telefone", "Status", "Perfil WhatsApp", "Link"]]
    for reg in resultado:
        link_val = reg.get("link_whatsapp", "")
        if link_val:
            link_par = Paragraph(f'<link href="{link_val}">{_escapa(link_val)}</link>', link)
        else:
            link_par = Paragraph("", normal)
        dados.append([
            Paragraph(_escapa(reg.get("nome", "")), normal),
            Paragraph(_escapa(reg.get("telefone", "")), normal),
            Paragraph(_escapa(reg.get("status_whatsapp", "")), normal),
            Paragraph(_escapa(reg.get("nome_whatsapp", "")), normal),
            link_par,
        ])

    tabela = Table(dados, repeatRows=1, colWidths=[45 * mm, 30 * mm, 22 * mm, 40 * mm, 53 * mm])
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
    ap = argparse.ArgumentParser(description="Valida telefones de leads no WhatsApp Web")
    ap.add_argument("entrada", help="leads.csv")
    ap.add_argument("saida", nargs="?", default=None, help="prefijo de saída (default: leads_validados)")
    ap.add_argument("--limite", type=int, default=0, help="valida no máximo N números")
    ap.add_argument("--amostra", type=int, default=0, help="valida N números aleatórios")
    ap.add_argument("--intervalo", type=float, default=4.0, help="pausa entre validações (s)")
    ap.add_argument("--seed", type=int, default=None, help="semente da amostragem")
    ap.add_argument("--perfil", default=None, help="perfil do Chrome a reusar (ex.: 'Profile 2')")
    ap.add_argument("--formato", nargs="+", choices=["csv", "xlsx", "pdf"], default=["csv", "xlsx", "pdf"],
                    help="formato(s) a gerar (default: csv xlsx pdf)")
    args = ap.parse_args()

    entrada = Path(args.entrada)
    prefixo = Path(args.saida) if args.saida else entrada.parent / "leads_validados"

    with entrada.open(newline="", encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))

    if args.limite:
        linhas = linhas[: args.limite]
    if args.amostra:
        rng = random.Random(args.seed)
        linhas = rng.sample(linhas, min(args.amostra, len(linhas)))

    wa = Wa(args.perfil)

    if not confere_login(wa):
        for reg in linhas:
            reg["status_whatsapp"] = "nao_logado"
            reg["nome_whatsapp"] = ""
            reg["validacao"] = "WhatsApp Web sem sessão — abra web.whatsapp.com e escaneie o QR code"
        for fmt in args.formato:
            caminho = prefixo.with_suffix(f".{fmt}")
            if fmt == "csv":
                campos = list(linhas[0].keys())
                with caminho.open("w", newline="", encoding="utf-8-sig") as f:
                    w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
                    w.writeheader()
                    w.writerows(linhas)
            elif fmt == "xlsx":
                escreve_xlsx(linhas, caminho)
            elif fmt == "pdf":
                escreve_pdf(linhas, caminho)
            print(f"marcados como nao_logado: {caminho}")
        print("SEM SESSÃO: WhatsApp Web pede QR code. Abra web.whatsapp.com e logue antes de rodar de novo.")
        return

    resultado = []
    total = len(linhas)
    for i, reg in enumerate(linhas, 1):
        reg.update(classifica_telefone(wa, reg.get("telefone", "")))
        resultado.append(reg)
        print(f"[{i}/{total}] {reg.get('nome', '')}: {reg.get('status_whatsapp')} {reg.get('validacao', '')}")
        if i < total:
            time.sleep(args.intervalo)

    saida = prefixo.with_suffix(".csv")
    campos = list(resultado[0].keys())
    if "csv" in args.formato:
        with saida.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
            w.writeheader()
            w.writerows(resultado)
    if "xlsx" in args.formato:
        escreve_xlsx(resultado, prefixo.with_suffix(".xlsx"))
    if "pdf" in args.formato:
        escreve_pdf(resultado, prefixo.with_suffix(".pdf"))
    print(f"validados: {saida}")
    ativos = sum(1 for r in resultado if r["status_whatsapp"] == "ativo")
    inativos = sum(1 for r in resultado if r["status_whatsapp"] == "inativo")
    print(f"resumo: {ativos} ativos, {inativos} inativos, {len(resultado) - ativos - inativos} outros")
    for fmt in args.formato:
        print(f"gerado: {prefixo.with_suffix(f'.{fmt}')}")


if __name__ == "__main__":
    main()
