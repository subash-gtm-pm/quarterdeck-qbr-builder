"""Self-contained HTML deck. No external assets, no external fonts."""

from __future__ import annotations

import base64
import re
from html import escape, unescape

from quarterdeck.deck.charts import ChartSet, build_charts
from quarterdeck.deck.content import (
    EMPTY_OPPORTUNITY,
    EMPTY_RISK,
    Card,
    adoption_cards,
    appendix_rows,
    cover_facts,
    executive_cards,
    support_cards,
    value_cards,
)
from quarterdeck.deck.theme import Theme
from quarterdeck.models import QbrPackage

_CSS = """
:root {
  --ink: #__INK__;
  --paper: #__PAPER__;
  --card: #__CARD__;
  --copper: #__COPPER__;
  --green: #__GREEN__;
  --brick: #__BRICK__;
  --muted: #__MUTED__;
  --line: #__LINE__;
}
* { box-sizing: border-box; }
html, body { margin: 0; background: #e6dfd2; color: var(--ink); font-family: "Avenir Next", "Segoe UI", sans-serif; }
.banner {
  background: var(--ink); color: #f3eee4; text-align: center; font-size: 13px;
  letter-spacing: 0.04em; padding: 8px 16px;
}
.stage {
  min-height: calc(100vh - 92px); display: grid; place-items: center;
  padding: 18px 12px 8px; overflow-x: auto;
}
.slide {
  display: none; width: min(1120px, 100%); min-width: 920px; aspect-ratio: 16 / 9;
  background: var(--paper); position: relative; overflow: hidden;
  box-shadow: 0 16px 40px rgba(28, 36, 48, 0.14);
}
.slide.active { display: flex; flex-direction: column; padding: 22px 32px 18px; }
.toprule { position: absolute; left: 0; right: 0; top: 0; height: 6px; background: var(--copper); }
.kicker { margin: 8px 0 0; color: var(--copper); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; }
h2 { margin: 2px 0 10px; font-family: Georgia, Palatino, "Iowan Old Style", serif; font-size: 30px; font-weight: 600; letter-spacing: -0.02em; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
.kpi, .note, .item, .fact { background: var(--card); border-radius: 8px; }
.kpi { padding: 8px 12px 10px; }
.kpi .label, .fact .label { margin: 0; color: var(--muted); font-size: 11px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; }
.kpi .value { margin: 2px 0 0; font-family: Georgia, Palatino, serif; font-size: 26px; font-variant-numeric: tabular-nums; }
.kpi .note { margin: 2px 0 0; background: transparent; color: var(--muted); font-size: 12px; padding: 0; }
.split { display: grid; grid-template-columns: 1.85fr 1fr; gap: 12px; margin-top: 12px; min-height: 0; flex: 1; }
.split img { width: 100%; height: 100%; object-fit: contain; background: var(--paper); }
.note { padding: 12px 14px; }
.note h3 { margin: 0 0 8px; font-size: 14px; }
.note p { margin: 0 0 8px; font-size: 13px; line-height: 1.35; }
.foot { margin-top: auto; padding-top: 8px; display: flex; justify-content: space-between; color: var(--muted); font-size: 11px; }
.cover { padding: 0; }
.cover.active { display: grid; grid-template-columns: 38% 1fr; }
.panel { background: var(--ink); color: #f3eee4; padding: 20px 22px; display: flex; flex-direction: column; }
.panel .eyebrow { color: var(--copper); font-size: 12px; font-weight: 700; letter-spacing: 0.08em; }
.brand { color: #d9cdb8; font-size: 12px; margin-top: 6px; }
.badge { width: 52px; height: 52px; border-radius: 10px; background: var(--copper); color: #f3eee4; display: grid; place-items: center; font-weight: 700; margin-top: 28px; }
.panel h1 {
  font-family: Georgia, Palatino, serif; font-size: 32px; line-height: 1.05;
  margin: 14px 0 0; font-weight: 600;
}
.panel .quarter { font-size: 20px; margin-top: 18px; }
.panel .health { color: var(--copper); font-weight: 700; letter-spacing: 0.06em; margin-top: 6px; }
.panel .fine { margin-top: auto; color: #d9cdb8; font-size: 13px; line-height: 1.4; }
.facts { padding: 16px 22px 12px; display: flex; flex-direction: column; }
.facts .lead { font-family: Georgia, Palatino, serif; font-size: 18px; margin: 0 0 4px; }
.fact { padding: 3px 0 4px; background: transparent; border-top: 1px solid var(--line); }
.fact .value { margin: 0; font-size: 15px; font-weight: 650; }
.columns { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; min-height: 0; }
.col h3 { margin: 0 0 8px; color: var(--copper); font-size: 13px; letter-spacing: 0.06em; text-transform: uppercase; }
.item { padding: 8px 12px; margin-bottom: 8px; font-size: 13px; line-height: 1.35; }
.rec { padding: 12px 14px; margin-bottom: 10px; background: var(--card); border-radius: 8px; font-size: 15px; line-height: 1.35; }
table { width: 100%; border-collapse: collapse; font-size: 12px; }
th { text-align: left; background: var(--ink); color: var(--paper); padding: 6px 8px; font-weight: 600; }
td { padding: 5px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
.nav { display: flex; justify-content: center; align-items: center; gap: 16px; padding: 8px 12px 16px; }
button { background: var(--ink); color: #f3eee4; border: 0; border-radius: 999px; padding: 8px 16px; font: inherit; cursor: pointer; }
#current-title { min-width: 220px; text-align: center; font-size: 14px; }
.bench-note { margin: 0 0 8px; font-size: 14px; line-height: 1.35; }
.bench img { width: 100%; height: auto; }
@media (max-width: 800px) {
  .kpis, .split, .columns, .cover.active { grid-template-columns: 1fr; }
  .slide { aspect-ratio: auto; min-height: 640px; }
  .panel h1 { font-size: 30px; }
}
@media print {
  .banner, .nav { display: none; }
  .stage { display: block; padding: 0; }
  .slide, .slide.active, .cover.active {
    display: flex; break-after: page; width: 13.333in; height: 7.5in; box-shadow: none; margin: 0;
  }
  @page { size: 13.333in 7.5in; margin: 0; }
}
"""


def visible_text(html: str) -> str:
    """Drop style, script, and attributes so the grounding check sees prose only."""
    html = re.sub(r"<style[\s\S]*?</style>", " ", html, flags=re.IGNORECASE)
    html = re.sub(r"<script[\s\S]*?</script>", " ", html, flags=re.IGNORECASE)
    html = re.sub(r"\sstyle=\"[^\"]*\"", " ", html)
    html = re.sub(r"\ssrc=\"[^\"]*\"", " ", html)
    html = re.sub(r"<[^>]+>", " ", html)
    return unescape(html)


def _css(theme: Theme) -> str:
    return (
        _CSS.replace("__INK__", theme.ink)
        .replace("__PAPER__", theme.paper)
        .replace("__CARD__", theme.card)
        .replace("__COPPER__", theme.copper)
        .replace("__GREEN__", theme.green)
        .replace("__BRICK__", theme.brick)
        .replace("__MUTED__", theme.muted)
        .replace("__LINE__", theme.line)
    )


def _kpis(cards: list[Card]) -> str:
    parts = []
    for card in cards:
        parts.append(
            "<article class='kpi'>"
            f"<p class='label'>{escape(card.label)}</p>"
            f"<p class='value'>{escape(card.value)}</p>"
            f"<p class='note'>{escape(card.note)}</p>"
            "</article>"
        )
    return "<div class='kpis'>" + "".join(parts) + "</div>"


def _paras(lines: list[str]) -> str:
    return "".join(f"<p>{escape(line)}</p>" for line in lines)


def _items(lines: list[str], empty: str) -> str:
    content = lines or [empty]
    return "".join(f"<div class='item'>{escape(line)}</div>" for line in content)


def _img(png: bytes, alt: str) -> str:
    encoded = base64.b64encode(png).decode("ascii")
    return f"<img alt='{escape(alt)}' src='data:image/png;base64,{encoded}'>"


def _footer(package: QbrPackage, theme: Theme) -> str:
    return (
        "<div class='foot'><span>"
        + escape(theme.footer)
        + "</span><span>"
        + escape(f"{package.account.name}  ·  {package.quarter_label}")
        + "</span></div>"
    )


def _slide(title: str, inner: str, *, cover: bool = False) -> str:
    kind = "slide cover" if cover else "slide"
    return f"<section class='{kind}' data-title='{escape(title)}'>{inner}</section>"


def render_html(package: QbrPackage, theme: Theme, charts: ChartSet | None = None) -> str:
    charts = charts or build_charts(package, theme)
    kicker = escape(f"{package.account.name}  ·  {package.quarter_label}")
    facts = "".join(
        "<div class='fact'><p class='label'>" + escape(label) + "</p><p class='value'>" + escape(value) + "</p></div>"
        for label, value in cover_facts(package)
    )
    cover = _slide(
        "Cover",
        "<div class='panel'>"
        "<div class='eyebrow'>Quarterly business review</div>"
        f"<div class='brand'>{escape(theme.vendor_name.upper())} · {escape(theme.product_name.upper())}</div>"
        f"<div class='badge'>{escape(package.account.monogram)}</div>"
        f"<h1>{escape(package.account.name)}</h1>"
        f"<div class='quarter'>{escape(package.quarter_label)}</div>"
        f"<div class='health'>{escape(package.health.replace('_', ' ').upper())}</div>"
        "<p class='fine'>Synthetic fixture. Fictional account. Every figure is a fixture or a formula.</p>"
        "</div>"
        "<div class='facts'><p class='lead'>Prepared for the quarterly review.</p>" + facts + "</div>",
        cover=True,
    )
    executive = _slide(
        "Executive summary",
        "<div class='toprule'></div>"
        f"<p class='kicker'>{kicker}</p><h2>Executive summary</h2>"
        "<div class='split'><div>"
        + _paras(package.narrative.executive_bullets)
        + "</div><div>"
        + _kpis(executive_cards(package))
        + "</div></div>"
        + _footer(package, theme),
    )
    adoption = _slide(
        "Adoption and usage",
        "<div class='toprule'></div>"
        f"<p class='kicker'>{kicker}</p><h2>Adoption and usage</h2>"
        + _kpis(adoption_cards(package))
        + "<div class='split'>"
        + _img(charts.adoption.png, "Adoption, utilization, and breadth by quarter")
        + "<aside class='note'><h3>This quarter</h3>"
        + _paras(package.narrative.adoption_notes)
        + "</aside></div>"
        + _footer(package, theme),
    )
    value = _slide(
        "Value and ROI",
        "<div class='toprule'></div>"
        f"<p class='kicker'>{kicker}</p><h2>Value and ROI</h2>"
        + _kpis(value_cards(package))
        + "<div class='split'>"
        + _img(charts.value.png, "Value delivered against quarterly contract cost")
        + "<aside class='note'><h3>How the dollars are built</h3>"
        + _paras(package.narrative.value_notes)
        + "</aside></div>"
        + _footer(package, theme),
    )
    support = _slide(
        "Support and SLA",
        "<div class='toprule'></div>"
        f"<p class='kicker'>{kicker}</p><h2>Support and SLA</h2>"
        + _kpis(support_cards(package))
        + "<div class='split'>"
        + _img(charts.support.png, "SLA attainment by quarter")
        + "<aside class='note'><h3>Ticket record</h3>"
        + _paras(package.narrative.support_notes)
        + "</aside></div>"
        + _footer(package, theme),
    )
    benchmark = _slide(
        "Peer benchmark",
        "<div class='toprule'></div>"
        "<p class='kicker'>Synthetic peer curve</p><h2>Peer benchmark</h2>"
        + "".join(f"<p class='bench-note'>{escape(line)}</p>" for line in package.narrative.benchmark_notes)
        + "<div class='bench'>"
        + _img(charts.benchmark.png, "Percentile versus the synthetic peer curve")
        + "</div>"
        + _footer(package, theme),
    )
    diagnosis = _slide(
        "Risks and opportunities",
        "<div class='toprule'></div>"
        "<p class='kicker'>Rules fired from the ledger</p><h2>Risks and opportunities</h2>"
        + "<div class='columns'><div class='col'><h3>Risks</h3>"
        + _items(package.narrative.risks, EMPTY_RISK)
        + "</div><div class='col'><h3>Opportunities</h3>"
        + _items(package.narrative.opportunities, EMPTY_OPPORTUNITY)
        + "</div></div>"
        + _footer(package, theme),
    )
    recommendations = _slide(
        "Recommendations",
        "<div class='toprule'></div>"
        "<p class='kicker'>What the CSM does next</p><h2>Recommendations</h2>"
        + "".join(f"<div class='rec'>{escape(line)}</div>" for line in package.narrative.recommendations)
        + _footer(package, theme),
    )
    body_rows = []
    for name, shown, source, formula in appendix_rows(package):
        body_rows.append(
            "<tr><td>"
            + escape(name)
            + "</td><td>"
            + escape(shown)
            + "</td><td>"
            + escape(source)
            + "</td><td>"
            + escape(formula)
            + "</td></tr>"
        )
    appendix = _slide(
        "Metric trace",
        "<div class='toprule'></div>"
        "<p class='kicker'>Trace every figure</p><h2>Metric trace</h2>"
        "<p class='bench-note'>Headline metrics for this review. The JSON ledger beside the deck holds every record.</p>"
        "<table><thead><tr><th>Metric</th><th>Value</th><th>Source</th><th>Formula</th></tr></thead><tbody>"
        + "".join(body_rows)
        + "</tbody></table>"
        + _footer(package, theme),
    )
    slides = [
        cover,
        executive,
        adoption,
        value,
        support,
        benchmark,
        diagnosis,
        recommendations,
        appendix,
    ]
    title = escape(f"QBR · {package.account.name} · {package.quarter_label} · Synthetic")
    script = """
const slides = Array.from(document.querySelectorAll('.slide'));
let index = 0;
const label = document.getElementById('current-title');
function show(next) {
  index = (next + slides.length) % slides.length;
  slides.forEach((slide, i) => slide.classList.toggle('active', i === index));
  label.textContent = slides[index].dataset.title;
}
document.getElementById('prev').addEventListener('click', () => show(index - 1));
document.getElementById('next').addEventListener('click', () => show(index + 1));
document.addEventListener('keydown', (event) => {
  if (event.key === 'ArrowRight' || event.key === ' ') { event.preventDefault(); show(index + 1); }
  if (event.key === 'ArrowLeft') { event.preventDefault(); show(index - 1); }
});
show(0);
"""
    return (
        "<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>{title}</title><style>{_css(theme)}</style></head><body>"
        "<div class='banner'>Synthetic fixture · fictional Bramble book · not a customer record</div>"
        "<div class='stage'>"
        + "".join(slides)
        + "</div><div class='nav'><button id='prev' type='button'>Previous</button>"
        "<span id='current-title'>Cover</span>"
        "<button id='next' type='button'>Next</button></div>"
        f"<script>{script}</script></body></html>"
    )
