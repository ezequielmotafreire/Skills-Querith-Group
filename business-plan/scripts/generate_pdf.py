#!/usr/bin/env python3
"""Generate a professional PDF business plan from structured JSON data.

Usage:
    python generate_pdf.py --data '<json-string>'
    python generate_pdf.py --file <path-to-json-file>

The PDF follows the 13-section Growth Plan template with professional styling.
"""

import argparse
import json
import os
import sys
from datetime import datetime

# --- Color palette ---
PRIMARY = "#1a365d"
TEXT_COLOR = "#333333"
ACCENT_LIGHT = "#e8edf3"
TABLE_HEADER_BG = "#1a365d"
TABLE_ROW_ALT = "#f5f7fa"
WHITE = "#ffffff"

MARGIN_CM = 2.5

# Try reportlab first, fallback to fpdf2
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import cm
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
        PageBreak
    )
    from reportlab.platypus.flowables import HRFlowable
    USES_REPORTLAB = True
except ImportError:
    try:
        from fpdf import FPDF
        USES_REPORTLAB = False
    except ImportError:
        print("Erro: Instale reportlab ou fpdf2: pip install reportlab", file=sys.stderr)
        sys.exit(1)


MARGIN = MARGIN_CM * cm

if USES_REPORTLAB:
    TITLE_COLOR = HexColor(PRIMARY)
    TEXT_C = HexColor(TEXT_COLOR)
    ACCENT_BG = HexColor(ACCENT_LIGHT)
    TH_BG = HexColor(TABLE_HEADER_BG)
    TR_ALT = HexColor(TABLE_ROW_ALT)
    WHITE_C = HexColor(WHITE)
else:
    def hex_to_rgb(h):
        h = h.lstrip("#")
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def parse_input():
    parser = argparse.ArgumentParser(description="Gerar PDF de plano de crescimento")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--data", type=str, help="JSON string com os dados do plano")
    group.add_argument("--file", type=str, help="Caminho para arquivo JSON com os dados")
    parser.add_argument("--output", type=str, default=None, help="Caminho de saída (padrão: plano_<empresa>.pdf)")
    args = parser.parse_args()

    if args.data:
        data = json.loads(args.data)
    else:
        with open(args.file, "r", encoding="utf-8") as f:
            data = json.load(f)

    company = data.get("company_name", "Empresa")
    if args.output is None:
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in company)
        args.output = f"plano_{safe_name}.pdf"

    return data, args.output


# ============================================================
# ReportLab implementation
# ============================================================

def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(
        "CoverTitle", parent=styles["Title"],
        fontName="Helvetica-Bold", fontSize=28, textColor=TITLE_COLOR,
        alignment=TA_CENTER, spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        "CoverSubtitle", parent=styles["Normal"],
        fontName="Helvetica", fontSize=16, textColor=TEXT_C,
        alignment=TA_CENTER, spaceAfter=6,
    ))
    styles.add(ParagraphStyle(
        "CoverDate", parent=styles["Normal"],
        fontName="Helvetica", fontSize=12, textColor=TEXT_C,
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        "SectionTitle", parent=styles["Heading1"],
        fontName="Helvetica-Bold", fontSize=18, textColor=TITLE_COLOR,
        spaceBefore=24, spaceAfter=12,
    ))
    styles.add(ParagraphStyle(
        "SubSectionTitle", parent=styles["Heading2"],
        fontName="Helvetica-Bold", fontSize=14, textColor=TITLE_COLOR,
        spaceBefore=16, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "BodyText2", parent=styles["Normal"],
        fontName="Helvetica", fontSize=11, textColor=TEXT_C,
        leading=16, alignment=TA_JUSTIFY, spaceAfter=8,
    ))
    styles.add(ParagraphStyle(
        "BulletText", parent=styles["Normal"],
        fontName="Helvetica", fontSize=11, textColor=TEXT_C,
        leading=16, leftIndent=20, bulletIndent=10, spaceAfter=4,
    ))
    styles.add(ParagraphStyle(
        "Footer", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8, textColor=HexColor("#999999"),
        alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        "TableCell", parent=styles["Normal"],
        fontName="Helvetica", fontSize=10, textColor=TEXT_C, leading=14,
    ))
    styles.add(ParagraphStyle(
        "TableHeader", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=10, textColor=WHITE_C, leading=14,
    ))
    return styles


def make_table(headers, rows, styles, col_widths=None):
    header_cells = [Paragraph(h, styles["TableHeader"]) for h in headers]
    data = [header_cells]
    for row in rows:
        data.append([Paragraph(str(c), styles["TableCell"]) for c in row])
    available_width = A4[0] - 2 * MARGIN
    if col_widths is None:
        col_widths = [available_width / len(headers)] * len(headers)
    table = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), TH_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE_C),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#cccccc")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("TOPPADDING", (0, 1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style_cmds.append(("BACKGROUND", (0, i), (-1, i), TR_ALT))
    table.setStyle(TableStyle(style_cmds))
    return table


def add_section_content(story, styles, section):
    title = section.get("title", "")
    story.append(Paragraph(title, styles["SectionTitle"]))
    for item in section.get("items", []):
        item_type = item.get("type", "text")
        if item_type == "subtitle":
            story.append(Paragraph(item["text"], styles["SubSectionTitle"]))
        elif item_type == "text":
            story.append(Paragraph(item["text"], styles["BodyText2"]))
        elif item_type == "bullet":
            story.append(Paragraph(f"\u2022 {item['text']}", styles["BulletText"]))
        elif item_type == "table":
            rows = [[str(c) for c in row] for row in item.get("rows", [])]
            t = make_table(item.get("headers", []), rows, styles, item.get("col_widths"))
            story.append(Spacer(1, 6))
            story.append(t)
            story.append(Spacer(1, 12))
        elif item_type == "spacer":
            story.append(Spacer(1, item.get("height", 12)))
        elif item_type == "hr":
            story.append(HRFlowable(width="100%", thickness=1, color=HexColor("#cccccc")))
            story.append(Spacer(1, 6))
    story.append(Spacer(1, 12))


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(HexColor("#999999"))
    canvas.drawCentredString(A4[0] / 2, 1.5 * cm, f"Growth Plan \u2014 Confidencial | P\u00e1gina {doc.page}")
    canvas.restoreState()


def generate_pdf_reportlab(data, output_path):
    styles = build_styles()
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=MARGIN, bottomMargin=MARGIN,
    )
    story = []

    # Cover
    story.append(Spacer(1, 6 * cm))
    story.append(Paragraph("Plano Estrat\u00e9gico de Crescimento", styles["CoverTitle"]))
    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph(data.get("company_name", "Empresa"), styles["CoverSubtitle"]))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph(data.get("date", datetime.now().strftime("%B de %Y")), styles["CoverDate"]))
    story.append(Spacer(1, 1 * cm))
    story.append(HRFlowable(width="40%", thickness=2, color=TITLE_COLOR))
    story.append(Spacer(1, 1 * cm))
    story.append(Paragraph("Growth Plan \u2014 Confidencial", styles["CoverDate"]))
    story.append(PageBreak())

    # Sections
    sections = data.get("sections", [])
    for i, section in enumerate(sections):
        add_section_content(story, styles, section)
        if i < len(sections) - 1:
            story.append(PageBreak())

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output_path


# ============================================================
# FPDF2 fallback (only available when reportlab is not)
# ============================================================

if not USES_REPORTLAB:

    class GrowthPDF(FPDF):
        def __init__(self):
            super().__init__("P", "mm", "A4")
            self.set_auto_page_break(True, 25)

        def header(self):
            if self.page_no() > 1:
                self.set_font("Helvetica", "", 8)
                self.set_text_color(153, 153, 153)
                self.cell(0, 10, "Growth Plan \u2014 Confidencial", align="R", new_x="LMARGIN", new_y="NEXT")
                self.ln(5)

        def footer(self):
            self.set_y(-20)
            self.set_font("Helvetica", "", 8)
            self.set_text_color(153, 153, 153)
            self.cell(0, 10, f"Growth Plan \u2014 Confidencial | P\u00e1gina {self.page_no()}", align="C")

        def chapter_title(self, title):
            self.set_font("Helvetica", "B", 18)
            r, g, b = hex_to_rgb(PRIMARY)
            self.set_text_color(r, g, b)
            self.cell(0, 12, title, new_x="LMARGIN", new_y="NEXT")
            self.ln(4)

        def sub_title(self, title):
            self.set_font("Helvetica", "B", 14)
            r, g, b = hex_to_rgb(PRIMARY)
            self.set_text_color(r, g, b)
            self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
            self.ln(2)

        def body_text(self, text):
            self.set_font("Helvetica", "", 11)
            self.set_text_color(51, 51, 51)
            self.multi_cell(0, 7, text, align="L")
            self.ln(2)

        def bullet(self, text):
            self.set_font("Helvetica", "", 11)
            self.set_text_color(51, 51, 51)
            self.cell(8, 7, "\u2022")
            self.multi_cell(0, 7, text, align="L")

        def draw_table(self, headers, rows, col_widths=None):
            available = self.w - 2 * self.l_margin
            if col_widths is None:
                col_widths = [available / len(headers)] * len(headers)
            self.set_fill_color(*hex_to_rgb(TABLE_HEADER_BG))
            self.set_text_color(255, 255, 255)
            self.set_font("Helvetica", "B", 10)
            for i, h in enumerate(headers):
                self.cell(col_widths[i], 10, h, border=1, fill=True, align="C")
            self.ln()
            self.set_font("Helvetica", "", 10)
            self.set_text_color(51, 51, 51)
            for row_idx, row in enumerate(rows):
                if row_idx % 2 == 0:
                    self.set_fill_color(*hex_to_rgb(TABLE_ROW_ALT))
                else:
                    self.set_fill_color(255, 255, 255)
                for i, cell in enumerate(row):
                    self.cell(col_widths[i], 8, str(cell), border=1, fill=True, align="L")
                self.ln()
            self.ln(4)


    def generate_pdf_fpdf(data, output_path):
        pdf = GrowthPDF()
        pdf.add_page()

        # Cover
        pdf.ln(80)
        r, g, b = hex_to_rgb(PRIMARY)
        pdf.set_text_color(r, g, b)
        pdf.set_font("Helvetica", "B", 28)
        pdf.cell(0, 14, "Plano Estrat\u00e9gico", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 14, "de Crescimento", align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(10)
        pdf.set_text_color(51, 51, 51)
        pdf.set_font("Helvetica", "", 16)
        pdf.cell(0, 10, data.get("company_name", "Empresa"), align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
        pdf.set_font("Helvetica", "", 12)
        pdf.cell(0, 8, data.get("date", datetime.now().strftime("%B de %Y")), align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(20)
        pdf.set_draw_color(r, g, b)
        pdf.set_line_width(0.5)
        mid = pdf.w / 2
        pdf.line(mid - 30, pdf.get_y(), mid + 30, pdf.get_y())
        pdf.ln(15)
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(153, 153, 153)
        pdf.cell(0, 8, "Growth Plan \u2014 Confidencial", align="C")

        for section in data.get("sections", []):
            pdf.add_page()
            pdf.chapter_title(section.get("title", ""))
            for item in section.get("items", []):
                item_type = item.get("type", "text")
                if item_type == "subtitle":
                    pdf.sub_title(item["text"])
                elif item_type == "text":
                    pdf.body_text(item["text"])
                elif item_type == "bullet":
                    pdf.bullet(item["text"])
                elif item_type == "table":
                    pdf.draw_table(item.get("headers", []), item.get("rows", []), item.get("col_widths"))
                elif item_type == "spacer":
                    pdf.ln(item.get("height", 12) / 7)

        pdf.output(output_path)
        return output_path


# ============================================================
# Main
# ============================================================

def main():
    try:
        data, output_path = parse_input()
    except (json.JSONDecodeError, KeyError) as e:
        print(f"Erro ao processar dados: {e}", file=sys.stderr)
        sys.exit(1)

    if USES_REPORTLAB:
        path = generate_pdf_reportlab(data, output_path)
    else:
        path = generate_pdf_fpdf(data, output_path)

    size_kb = os.path.getsize(path) / 1024
    print(f"PDF gerado com sucesso: {path} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
