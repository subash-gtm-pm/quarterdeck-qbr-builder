"""Generate a QBR package and write the deck files."""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from pydantic import BaseModel, Field

from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import ConnectorBundle, load_bundle
from quarterdeck.deck.charts import build_charts
from quarterdeck.deck.html_renderer import render_html
from quarterdeck.deck.layout_audit import audit_pptx
from quarterdeck.deck.pptx_renderer import render_pptx
from quarterdeck.deck.slides_exporter import (
    GoogleSlidesExporter,
    build_slides_document,
    write_mock,
)
from quarterdeck.deck.theme import resolve_theme
from quarterdeck.deck.visual_check import render_slide_pngs
from quarterdeck.errors import ConnectorNotConfigured
from quarterdeck.formatting import format_metric
from quarterdeck.models import QbrPackage, ValueAssumptions
from quarterdeck.roi.engine import build_qbr


class DeckSummary(BaseModel):
    account_id: str
    account_name: str
    quarter: str
    health: str
    synthetic: bool = True
    narrative_mode: str
    roi_multiple: float
    payback_months: float
    value_delivered_usd: float
    quarterly_cost_usd: float
    hours_saved: float
    adoption_rate: float
    sla_attainment: float
    arr_usd: float
    executive_bullets: list[str]
    wins: list[str]
    risks: list[str]
    opportunities: list[str]
    recommendations: list[str]


class GenerationResult(BaseModel):
    job_id: str
    summary: DeckSummary
    generation_ms: float
    output_dir: str
    pptx_path: str
    html_path: str
    ledger_path: str
    slides_path: str
    png_paths: list[str] = Field(default_factory=list)
    layout_issues: list[str] = Field(default_factory=list)
    slide_count: int
    slides_mode: str
    slides_presentation_id: str | None = None
    usage_mode: str
    crm_mode: str
    support_mode: str


def default_assumptions(settings: Settings) -> ValueAssumptions:
    return ValueAssumptions(
        hourly_rate_usd=settings.quarterdeck_hourly_rate_usd,
        minutes_saved_per_workflow=settings.quarterdeck_minutes_per_workflow,
        minutes_saved_per_deflected_ticket=settings.quarterdeck_minutes_per_deflected_ticket,
    )


def summarize(package: QbrPackage) -> DeckSummary:
    quarter = package.quarter
    ledger = package.ledger
    return DeckSummary(
        account_id=package.account.account_id,
        account_name=package.account.name,
        quarter=quarter,
        health=package.health,
        narrative_mode=package.narrative_mode,
        roi_multiple=ledger.value("roi_multiple", quarter),
        payback_months=ledger.value("payback_months", quarter),
        value_delivered_usd=ledger.value("value_delivered_usd", quarter),
        quarterly_cost_usd=ledger.value("quarterly_cost_usd", quarter),
        hours_saved=ledger.value("hours_saved", quarter),
        adoption_rate=ledger.value("adoption_rate", quarter),
        sla_attainment=ledger.value("sla_attainment", quarter),
        arr_usd=ledger.value("arr_usd", quarter),
        executive_bullets=package.narrative.executive_bullets,
        wins=package.narrative.wins,
        risks=package.narrative.risks,
        opportunities=package.narrative.opportunities,
        recommendations=package.narrative.recommendations,
    )


def render_package(
    package: QbrPackage,
    out_dir: Path,
    *,
    theme_id: str = "bramble",
    render_pngs: bool = False,
    slides_token: str = "",
    bundle: ConnectorBundle | None = None,
    generation_ms: float | None = None,
) -> GenerationResult:
    theme = resolve_theme(theme_id, package.account.accent)
    out_dir.mkdir(parents=True, exist_ok=True)
    charts = build_charts(package, theme)
    pptx_path = out_dir / "deck.pptx"
    html_path = out_dir / "deck.html"
    ledger_path = out_dir / "ledger.json"
    slides_path = out_dir / "slides.json"
    pptx_path.write_bytes(render_pptx(package, theme, charts))
    html_path.write_text(render_html(package, theme, charts), encoding="utf-8")
    ledger_path.write_text(package.ledger.model_dump_json(indent=2), encoding="utf-8")
    document = build_slides_document(package, theme)
    write_mock(document, slides_path)
    issues = audit_pptx(pptx_path)
    png_paths: list[str] = []
    if render_pngs:
        rendered = render_slide_pngs(pptx_path, out_dir / "png")
        if rendered:
            png_paths = [str(path) for path in rendered]
    slides_mode = "mock"
    presentation_id = None
    if slides_token:
        try:
            presentation_id = GoogleSlidesExporter(slides_token).create_presentation(document)
            slides_mode = "live"
        except ConnectorNotConfigured:
            slides_mode = "mock"
    from pptx import Presentation

    slide_count = len(Presentation(str(pptx_path)).slides)
    return GenerationResult(
        job_id=out_dir.name,
        summary=summarize(package),
        generation_ms=0 if generation_ms is None else generation_ms,
        output_dir=str(out_dir),
        pptx_path=str(pptx_path),
        html_path=str(html_path),
        ledger_path=str(ledger_path),
        slides_path=str(slides_path),
        png_paths=png_paths,
        layout_issues=issues,
        slide_count=slide_count,
        slides_mode=slides_mode,
        slides_presentation_id=presentation_id,
        usage_mode=bundle.usage_mode if bundle else "fixture",
        crm_mode=bundle.crm_mode if bundle else "fixture",
        support_mode=bundle.support_mode if bundle else "fixture",
    )


def generate_deck(
    account_id: str,
    quarter: str,
    settings: Settings,
    assumptions: ValueAssumptions | None = None,
    *,
    theme_id: str = "bramble",
    polish: str = "off",
    out_dir: Path | None = None,
    render_pngs: bool = False,
    job_id: str | None = None,
) -> GenerationResult:
    bundle = load_bundle(settings)
    assumptions = assumptions or default_assumptions(settings)
    started = time.perf_counter()
    package = build_qbr(
        account_id,
        quarter,
        assumptions,
        bundle,
        polish=polish,
        settings=settings,
    )
    target = out_dir or (settings.output_dir() / "jobs" / (job_id or uuid.uuid4().hex[:12]))
    result = render_package(
        package,
        target,
        theme_id=theme_id,
        render_pngs=render_pngs,
        slides_token=settings.google_slides_access_token,
        bundle=bundle,
    )
    result.generation_ms = (time.perf_counter() - started) * 1000
    return result


def display_map(package: QbrPackage) -> dict[str, str]:
    quarter = package.quarter
    names = [
        "adoption_rate",
        "seat_utilization",
        "team_breadth",
        "hours_saved",
        "value_delivered_usd",
        "quarterly_cost_usd",
        "roi_multiple",
        "payback_months",
        "net_value_usd",
        "sla_attainment",
        "csat",
        "p1_incidents",
        "days_to_renewal",
        "arr_usd",
        "licensed_seats",
        "active_users",
    ]
    return {name: format_metric(package.ledger.get(name, quarter)) for name in names}


def write_demo_summary(results: list[GenerationResult], path: Path, total_ms: float) -> None:
    payload = {
        "synthetic": True,
        "accounts": len(results),
        "total_ms": round(total_ms, 1),
        "mean_ms": round(total_ms / len(results), 1) if results else 0,
        "layout_issues": sum(len(item.layout_issues) for item in results),
        "decks": [item.model_dump() for item in results],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
