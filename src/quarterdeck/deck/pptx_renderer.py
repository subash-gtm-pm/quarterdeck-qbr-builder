"""Executive PowerPoint deck. Coordinates stay inside a 13.333 by 7.5 inch slide."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

from quarterdeck.deck.charts import ChartSet, build_charts
from quarterdeck.deck.content import (
    EMPTY_OPPORTUNITY,
    EMPTY_RISK,
    adoption_cards,
    appendix_rows,
    cover_facts,
    executive_cards,
    support_cards,
    value_cards,
)
from quarterdeck.deck.theme import Theme
from quarterdeck.models import QbrPackage

EMU = 914400
SLIDE_W = 13.3333333333
SLIDE_H = 7.5
LEFT = 0.48
RIGHT = 0.48
CONTENT_W = SLIDE_W - LEFT - RIGHT
FOOTER_Y = 7.14


def emu(inches: float) -> Emu:
    return Emu(int(round(inches * EMU)))


@dataclass
class Line:
    text: str
    size: float
    color: str
    bold: bool = False
    italic: bool = False
    align: PP_ALIGN = PP_ALIGN.LEFT
    before: float = 0
    after: float = 0


def _rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value.removeprefix("#"))


def _anchor(text_frame, anchor: MSO_ANCHOR) -> None:
    token = {MSO_ANCHOR.TOP: "t", MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.BOTTOM: "b"}[anchor]
    text_frame._txBody.bodyPr.set("anchor", token)


def _write(text_frame, lines: list[Line], *, anchor: MSO_ANCHOR = MSO_ANCHOR.TOP) -> None:
    text_frame.clear()
    text_frame.word_wrap = True
    text_frame.auto_size = None
    text_frame.margin_left = emu(0.08)
    text_frame.margin_right = emu(0.08)
    text_frame.margin_top = emu(0.06)
    text_frame.margin_bottom = emu(0.04)
    _anchor(text_frame, anchor)
    for index, line in enumerate(lines):
        paragraph = text_frame.paragraphs[0] if index == 0 else text_frame.add_paragraph()
        paragraph.alignment = line.align
        paragraph.space_before = Pt(line.before)
        paragraph.space_after = Pt(line.after)
        paragraph.line_spacing = 1.0
        run = paragraph.add_run()
        run.text = line.text
        run.font.size = Pt(line.size)
        run.font.bold = line.bold
        run.font.italic = line.italic
        run.font.name = "Calibri"
        run.font.color.rgb = _rgb(line.color)


def _box(slide, name: str, x: float, y: float, w: float, h: float, fill: str, rounded: bool = False):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(kind, emu(x), emu(y), emu(w), emu(h))
    shape.name = name
    if rounded:
        shape.adjustments[0] = 0.1
    shape.fill.solid()
    shape.fill.fore_color.rgb = _rgb(fill)
    shape.line.fill.background()
    style = shape._element.find(qn("a:effectLst"))
    if style is not None:
        shape._element.remove(style)
    return shape


def _text(slide, name: str, x: float, y: float, w: float, h: float, lines: list[Line], anchor=MSO_ANCHOR.TOP):
    shape = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    shape.name = name
    _write(shape.text_frame, lines, anchor=anchor)
    return shape


def _card(slide, name, x, y, w, h, fill, lines, anchor=MSO_ANCHOR.MIDDLE):
    shape = _box(slide, name, x, y, w, h, fill, rounded=True)
    _write(shape.text_frame, lines, anchor=anchor)
    return shape


def _row(count: int, y: float, h: float, gap: float = 0.14) -> list[tuple[float, float, float, float]]:
    width = (CONTENT_W - gap * (count - 1)) / count
    boxes = []
    x = LEFT
    for _ in range(count):
        boxes.append((x, y, width, h))
        x += width + gap
    return boxes


def _blank(prs: Presentation):
    for layout in prs.slide_layouts:
        if layout.name == "Blank":
            return layout
    return prs.slide_layouts[-1]


def _new(package: QbrPackage) -> Presentation:
    presentation = Presentation()
    presentation.slide_width = emu(SLIDE_W)
    presentation.slide_height = emu(SLIDE_H)
    presentation.core_properties.title = f"QBR {package.account.name} {package.quarter_label} (synthetic)"
    presentation.core_properties.author = "Quarterdeck"
    presentation.core_properties.subject = "Synthetic quarterly business review"
    presentation.core_properties.category = "synthetic"
    presentation.core_properties.keywords = "synthetic,qbr,quarterdeck"
    return presentation


def _footer(slide, theme: Theme, package: QbrPackage) -> None:
    _text(
        slide,
        "footer_left",
        LEFT,
        FOOTER_Y,
        8.1,
        0.26,
        [Line(theme.footer, 11, theme.muted)],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _text(
        slide,
        "footer_right",
        8.85,
        FOOTER_Y,
        4.0,
        0.26,
        [
            Line(
                f"{package.account.name}  ·  {package.quarter_label}",
                11,
                theme.muted,
                align=PP_ALIGN.RIGHT,
            )
        ],
        anchor=MSO_ANCHOR.MIDDLE,
    )


def _header(slide, theme: Theme, kicker: str, title: str) -> None:
    _box(slide, "top_rule", 0, 0, SLIDE_W, 0.06, theme.copper)
    _text(
        slide,
        "kicker",
        LEFT,
        0.18,
        CONTENT_W,
        0.26,
        [Line(kicker.upper(), 12, theme.copper, bold=True)],
    )
    _text(
        slide,
        "title",
        LEFT,
        0.46,
        CONTENT_W,
        0.46,
        [Line(title, 28, theme.ink, bold=True)],
    )


def _kpi_row(slide, theme: Theme, cards, y: float = 1.02) -> None:
    for index, (box, card) in enumerate(zip(_row(len(cards), y, 1.16), cards, strict=True)):
        x, y_box, w, h = box
        _card(
            slide,
            f"kpi_{index}",
            x,
            y_box,
            w,
            h,
            theme.card,
            [
                Line(card.label.upper(), 11, theme.muted, bold=True),
                Line(card.value, 22, theme.ink, bold=True, before=2),
                Line(card.note, 11, theme.muted, before=1),
            ],
        )


def _notes(slide, theme: Theme, x, y, w, h, heading: str, lines: list[str]) -> None:
    body = [Line(heading, 14, theme.ink, bold=True, after=8)]
    for line in lines:
        body.append(Line(line, 13, theme.ink, after=8))
    _card(slide, "notes", x, y, w, h, theme.card, body, anchor=MSO_ANCHOR.TOP)


def _chart(slide, name: str, image: bytes, x: float, y: float, w: float, h: float) -> None:
    stream = BytesIO(image)
    picture = slide.shapes.add_picture(stream, emu(x), emu(y), emu(w), emu(h))
    picture.name = name


def _column_stack(slide, theme, name: str, x: float, y: float, w: float, heading: str, lines: list[str], empty: str):
    _text(
        slide,
        f"{name}_heading",
        x,
        y,
        w,
        0.32,
        [Line(heading.upper(), 13, theme.copper, bold=True)],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    content = lines or [empty]
    top = y + 0.38
    bottom = 6.95
    gap = 0.08
    height = min(0.86, (bottom - top - gap * (len(content) - 1)) / len(content))
    cursor = top
    for index, line in enumerate(content):
        _card(
            slide,
            f"{name}_{index}",
            x,
            cursor,
            w,
            height,
            theme.card,
            [Line(line, 13, theme.ink)],
            anchor=MSO_ANCHOR.MIDDLE,
        )
        cursor += height + gap


def _cover(prs, package: QbrPackage, theme: Theme) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _box(slide, "panel", 0, 0, 5.15, SLIDE_H, theme.ink)
    _box(slide, "rail", 5.15, 0, 0.06, SLIDE_H, theme.copper)
    _box(slide, "monogram_badge", 0.42, 1.42, 0.78, 0.78, theme.copper, rounded=True)
    _text(
        slide,
        "monogram",
        0.42,
        1.58,
        0.78,
        0.46,
        [Line(package.account.monogram, 18, theme.paper, bold=True, align=PP_ALIGN.CENTER)],
        anchor=MSO_ANCHOR.MIDDLE,
    )
    _text(
        slide,
        "cover_kicker",
        0.42,
        0.38,
        4.4,
        0.28,
        [Line("QUARTERLY BUSINESS REVIEW", 12, theme.copper, bold=True)],
    )
    _text(
        slide,
        "cover_brand",
        0.42,
        0.72,
        4.4,
        0.28,
        [Line(f"{theme.vendor_name.upper()}   ·   {theme.product_name.upper()}", 12, "D9CDB8")],
    )
    _text(
        slide,
        "cover_name",
        0.42,
        2.42,
        4.4,
        1.7,
        [Line(package.account.name, 32, theme.paper, bold=True)],
        anchor=MSO_ANCHOR.TOP,
    )
    _text(
        slide,
        "cover_quarter",
        0.42,
        4.22,
        4.4,
        0.4,
        [Line(package.quarter_label, 20, theme.paper, bold=True)],
    )
    _text(
        slide,
        "cover_health",
        0.42,
        4.70,
        4.4,
        0.36,
        [Line(package.health.replace("_", " ").upper(), 16, theme.copper, bold=True)],
    )
    _text(
        slide,
        "cover_synthetic",
        0.42,
        6.35,
        4.4,
        0.75,
        [
            Line(
                "Synthetic fixture. Fictional account. Every figure is a fixture or a formula.",
                13,
                "D9CDB8",
            )
        ],
    )
    fact_lines: list[Line] = [Line("Prepared for the quarterly review.", 16, theme.ink, italic=True, after=6)]
    for label, value in cover_facts(package):
        fact_lines.append(Line(label.upper(), 11, theme.muted, bold=True, before=8))
        fact_lines.append(Line(value, 18, theme.ink, bold=True))
    _text(slide, "cover_facts", 5.55, 0.42, 7.25, 6.55, fact_lines)


def _executive(prs, package: QbrPackage, theme: Theme) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, f"{package.account.name}  ·  {package.quarter_label}", "Executive summary")
    _footer(slide, theme, package)
    bullets = [Line(line, 15, theme.ink, after=10) for line in package.narrative.executive_bullets]
    _text(slide, "bullets", LEFT, 1.05, 8.05, 5.85, bullets)
    cards = executive_cards(package)
    x = LEFT + 8.05 + 0.16
    width = CONTENT_W - 8.05 - 0.16
    height = (5.85 - 3 * 0.12) / 4
    y = 1.05
    for index, card in enumerate(cards):
        _card(
            slide,
            f"exec_kpi_{index}",
            x,
            y,
            width,
            height,
            theme.card,
            [
                Line(card.label.upper(), 11, theme.muted, bold=True),
                Line(card.value, 22, theme.ink, bold=True, before=1),
            ],
        )
        y += height + 0.12


def _metric_slide(prs, package, theme, *, kicker, title, cards, chart, chart_name, notes_title, notes):
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, kicker, title)
    _footer(slide, theme, package)
    _kpi_row(slide, theme, cards)
    _chart(slide, chart_name, chart.png, LEFT, 2.36, chart.width_in, chart.height_in)
    notes_x = LEFT + chart.width_in + 0.16
    notes_w = CONTENT_W - chart.width_in - 0.16
    _notes(slide, theme, notes_x, 2.36, notes_w, chart.height_in, notes_title, notes)


def _benchmark(prs, package: QbrPackage, theme: Theme, charts: ChartSet) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, "Synthetic peer curve", "Peer benchmark")
    _footer(slide, theme, package)
    _text(
        slide,
        "benchmark_notes",
        LEFT,
        1.02,
        CONTENT_W,
        0.62,
        [Line(line, 14, theme.ink, after=2) for line in package.narrative.benchmark_notes],
    )
    chart = charts.benchmark
    _chart(slide, "chart_benchmark", chart.png, LEFT, 1.72, chart.width_in, chart.height_in)


def _diagnosis(prs, package: QbrPackage, theme: Theme) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, "Rules fired from the ledger", "Risks and opportunities")
    _footer(slide, theme, package)
    gap = 0.18
    width = (CONTENT_W - gap) / 2
    _column_stack(slide, theme, "risks", LEFT, 1.02, width, "Risks", package.narrative.risks, EMPTY_RISK)
    _column_stack(
        slide,
        theme,
        "opportunities",
        LEFT + width + gap,
        1.02,
        width,
        "Opportunities",
        package.narrative.opportunities,
        EMPTY_OPPORTUNITY,
    )


def _recommendations(prs, package: QbrPackage, theme: Theme) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, "What the CSM does next", "Recommendations")
    _footer(slide, theme, package)
    lines = package.narrative.recommendations
    top = 1.15
    bottom = 6.95
    gap = 0.12
    height = min(1.15, (bottom - top - gap * (len(lines) - 1)) / max(len(lines), 1))
    y = top
    for index, line in enumerate(lines):
        _card(
            slide,
            f"recommendation_{index}",
            LEFT,
            y,
            CONTENT_W,
            height,
            theme.card,
            [Line(line, 16, theme.ink)],
            anchor=MSO_ANCHOR.MIDDLE,
        )
        y += height + gap


def _appendix(prs, package: QbrPackage, theme: Theme) -> None:
    slide = prs.slides.add_slide(_blank(prs))
    _box(slide, "background", 0, 0, SLIDE_W, SLIDE_H, theme.paper)
    _header(slide, theme, "Trace every figure", "Metric trace")
    _footer(slide, theme, package)
    _text(
        slide,
        "appendix_note",
        LEFT,
        0.98,
        CONTENT_W,
        0.40,
        [
            Line(
                "Headline metrics for this review. The JSON ledger beside the deck holds every record.",
                14,
                theme.muted,
            )
        ],
    )
    rows = appendix_rows(package)
    table_shape = slide.shapes.add_table(len(rows) + 1, 4, emu(LEFT), emu(1.48), emu(CONTENT_W), emu(5.45))
    table_shape.name = "metric_table"
    table = table_shape.table
    widths = (2.45, 1.85, 1.85, CONTENT_W - 6.15)
    for index, width in enumerate(widths):
        table.columns[index].width = emu(width)
    headers = ("Metric", "Value", "Source", "Formula")
    for col, header in enumerate(headers):
        _cell(table.cell(0, col), header, 11, theme.paper, theme.ink, bold=True)
    for row_index, row in enumerate(rows, start=1):
        fill = theme.card if row_index % 2 else theme.paper
        for col, value in enumerate(row):
            _cell(table.cell(row_index, col), value, 10, theme.ink, fill, bold=col == 1)


def _cell(cell, text: str, size: int, color: str, fill: str, bold: bool = False) -> None:
    cell.text = text
    cell.fill.solid()
    cell.fill.fore_color.rgb = _rgb(fill)
    cell.margin_left = emu(0.06)
    cell.margin_right = emu(0.04)
    cell.margin_top = emu(0.03)
    cell.margin_bottom = emu(0.03)
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    paragraph = cell.text_frame.paragraphs[0]
    paragraph.alignment = PP_ALIGN.LEFT
    run = paragraph.runs[0]
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Calibri"
    run.font.color.rgb = _rgb(color)
    # Drop the table's default borders by painting them in the row color.
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        element = tc_pr.find(qn(f"a:{edge}"))
        if element is not None:
            tc_pr.remove(element)


def render_pptx(package: QbrPackage, theme: Theme, charts: ChartSet | None = None) -> bytes:
    charts = charts or build_charts(package, theme)
    presentation = _new(package)
    kicker = f"{package.account.name}  ·  {package.quarter_label}"
    _cover(presentation, package, theme)
    _executive(presentation, package, theme)
    _metric_slide(
        presentation,
        package,
        theme,
        kicker=kicker,
        title="Adoption and usage",
        cards=adoption_cards(package),
        chart=charts.adoption,
        chart_name="chart_adoption",
        notes_title="This quarter",
        notes=package.narrative.adoption_notes,
    )
    _metric_slide(
        presentation,
        package,
        theme,
        kicker=kicker,
        title="Value and ROI",
        cards=value_cards(package),
        chart=charts.value,
        chart_name="chart_value",
        notes_title="How the dollars are built",
        notes=package.narrative.value_notes,
    )
    _metric_slide(
        presentation,
        package,
        theme,
        kicker=kicker,
        title="Support and SLA",
        cards=support_cards(package),
        chart=charts.support,
        chart_name="chart_support",
        notes_title="Ticket record",
        notes=package.narrative.support_notes,
    )
    _benchmark(presentation, package, theme, charts)
    _diagnosis(presentation, package, theme)
    _recommendations(presentation, package, theme)
    _appendix(presentation, package, theme)
    buffer = BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()
