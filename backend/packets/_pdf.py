"""ReportLab building blocks shared across packet generators.

We use Platypus (high-level flowables) but layer on:
  - A page template with header band + footer band + page numbers
  - A consistent color/typography system
  - Helpers for common building blocks: section header, field grid, checklist, bordered box
"""
from __future__ import annotations

from io import BytesIO
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
)

NAVY = colors.HexColor("#152848")
NAVY_LIGHT = colors.HexColor("#dbe3ee")
ACCENT = colors.HexColor("#d99526")
ACCENT_BG = colors.HexColor("#fef7ec")
SLATE = colors.HexColor("#475569")
SLATE_LIGHT = colors.HexColor("#e2e8f0")


def base_styles():
    s = getSampleStyleSheet()
    s.add(ParagraphStyle(name="H1Custom", parent=s["Heading1"], textColor=NAVY,
                         fontName="Helvetica-Bold", fontSize=16, spaceAfter=4))
    s.add(ParagraphStyle(name="H2Custom", parent=s["Heading2"], textColor=NAVY,
                         fontName="Helvetica-Bold", fontSize=11, spaceBefore=12, spaceAfter=6,
                         borderPadding=0, leading=14))
    s.add(ParagraphStyle(name="Body", parent=s["BodyText"], fontName="Helvetica",
                         fontSize=9.5, leading=13, textColor=colors.black, spaceAfter=4))
    s.add(ParagraphStyle(name="Small", parent=s["BodyText"], fontName="Helvetica",
                         fontSize=8, leading=10, textColor=SLATE))
    s.add(ParagraphStyle(name="FieldLabel", parent=s["BodyText"], fontName="Helvetica-Bold",
                         fontSize=8.5, textColor=SLATE, spaceAfter=1))
    s.add(ParagraphStyle(name="FieldValue", parent=s["BodyText"], fontName="Helvetica",
                         fontSize=10.5, textColor=colors.black, spaceAfter=8))
    s.add(ParagraphStyle(name="Citation", parent=s["BodyText"], fontName="Helvetica-Oblique",
                         fontSize=7.5, textColor=SLATE))
    return s


def _draw_chrome(canvas, doc, *, title: str, subtitle: str):
    """Header band, footer with page numbers."""
    width, height = LETTER
    canvas.saveState()
    # Header band
    canvas.setFillColor(NAVY)
    canvas.rect(0, height - 0.55 * inch, width, 0.55 * inch, fill=1, stroke=0)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(0.6 * inch, height - 0.32 * inch, title)
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(0.6 * inch, height - 0.48 * inch, subtitle)
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.drawRightString(width - 0.6 * inch, height - 0.32 * inch, "Prepared by Safety Net")
    # Accent stripe under header
    canvas.setFillColor(ACCENT)
    canvas.rect(0, height - 0.58 * inch, width, 0.03 * inch, fill=1, stroke=0)
    # Footer
    canvas.setFillColor(SLATE)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(0.6 * inch, 0.4 * inch,
                      "Safety Net never files on your behalf. Review every field before submitting.")
    canvas.drawRightString(width - 0.6 * inch, 0.4 * inch, f"Page {doc.page}")
    # Footer hairline
    canvas.setStrokeColor(SLATE_LIGHT)
    canvas.setLineWidth(0.5)
    canvas.line(0.6 * inch, 0.55 * inch, width - 0.6 * inch, 0.55 * inch)
    canvas.restoreState()


def make_doc(buf: BytesIO, *, title: str, subtitle: str) -> BaseDocTemplate:
    doc = BaseDocTemplate(
        buf, pagesize=LETTER,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        topMargin=0.85 * inch, bottomMargin=0.7 * inch,
        title=title,
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin,
                  doc.width, doc.height, id="content")
    template = PageTemplate(
        id="main", frames=[frame],
        onPage=lambda c, d: _draw_chrome(c, d, title=title, subtitle=subtitle),
    )
    doc.addPageTemplates([template])
    return doc


# ---- Reusable flowables ----

def section_header(text: str, styles) -> Paragraph:
    """Numbered or labelled section header — colored bar via inline HTML."""
    return Paragraph(f'<font color="#152848">{text}</font>', styles["H2Custom"])


def callout_box(title: str, body_html: str, styles, *, color="accent") -> Table:
    """Highlighted box — used for the eligibility determination, the most important
    thing on the packet."""
    bg = ACCENT_BG if color == "accent" else NAVY_LIGHT
    border = ACCENT if color == "accent" else NAVY
    inner = [
        [Paragraph(f'<b>{title}</b>', styles["Body"])],
        [Paragraph(body_html, styles["Body"])],
    ]
    t = Table(inner, colWidths=[None])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 1.5, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def field_grid(rows: list[tuple[str, str]], styles, *, cols: int = 2) -> Table:
    """Grid of label/value pairs that looks like real form fields."""
    cell_pairs = []
    for label, value in rows:
        v = value if (value is not None and value != "") else "_______________________"
        cell_pairs.append([
            Paragraph(label.upper(), styles["FieldLabel"]),
            Paragraph(str(v), styles["FieldValue"]),
        ])
    # Reshape into `cols` columns of label/value stacks
    cells_per_row = []
    for i in range(0, len(cell_pairs), cols):
        row_pairs = cell_pairs[i:i + cols]
        # Each cell is a mini sub-table with label on top, value below
        row = []
        for pair in row_pairs:
            sub = Table([[pair[0]], [pair[1]]], colWidths=[None])
            sub.setStyle(TableStyle([
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                ("LINEBELOW", (0, 1), (0, 1), 0.4, SLATE_LIGHT),
            ]))
            row.append(sub)
        # Pad row if odd count
        while len(row) < cols:
            row.append("")
        cells_per_row.append(row)
    grid = Table(cells_per_row, colWidths=[None] * cols, hAlign="LEFT")
    grid.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
    ]))
    return grid


def checklist(items: Iterable[str], styles) -> Table:
    """Document checklist — empty boxes the user can tick off."""
    rows = []
    for it in items:
        rows.append(["☐", Paragraph(it, styles["Body"])])
    t = Table(rows, colWidths=[20, None])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (0, -1), 12),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def numbered_steps(items: list[tuple[str, str]], styles) -> Table:
    """Numbered submission instructions: (heading, detail)."""
    rows = []
    for i, (heading, detail) in enumerate(items, 1):
        rows.append([
            Paragraph(f'<b>{i}.</b>', styles["Body"]),
            [Paragraph(f"<b>{heading}</b>", styles["Body"]),
             Paragraph(detail, styles["Small"])],
        ])
    t = Table(rows, colWidths=[20, None])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def render(title: str, subtitle: str, story: list) -> bytes:
    """Convenience for simple docs that don't need on-page logic."""
    buf = BytesIO()
    doc = make_doc(buf, title=title, subtitle=subtitle)
    doc.build(story)
    return buf.getvalue()
