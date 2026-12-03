from __future__ import annotations

import struct

from pptx import Presentation

from quarterdeck.deck.charts import ADOPTION_SIZE, BENCHMARK_SIZE, DPI, build_charts
from quarterdeck.deck.html_renderer import render_html, visible_text
from quarterdeck.deck.layout_audit import audit_pptx, slide_text
from quarterdeck.deck.pptx_renderer import render_pptx
from quarterdeck.deck.slides_exporter import build_slides_document
from quarterdeck.deck.theme import resolve_theme
from quarterdeck.narrative.guard import ungrounded_numbers
from quarterdeck.service import generate_deck


def _png_size(png: bytes) -> tuple[int, int]:
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    width, height = struct.unpack(">II", png[16:24])
    return width, height


def test_chart_pixels_match_the_slide_slot(vesper):
    theme = resolve_theme("bramble", vesper.account.accent)
    charts = build_charts(vesper, theme)
    assert _png_size(charts.adoption.png) == (int(ADOPTION_SIZE[0] * DPI), int(ADOPTION_SIZE[1] * DPI))
    assert _png_size(charts.benchmark.png) == (
        int(BENCHMARK_SIZE[0] * DPI),
        int(BENCHMARK_SIZE[1] * DPI),
    )
    assert ungrounded_numbers(" ".join(charts.benchmark.annotations), vesper.ledger) == []


def test_vesper_deck_layout_and_grounding(tmp_path, vesper):
    theme = resolve_theme("bramble", vesper.account.accent)
    pptx_path = tmp_path / "deck.pptx"
    pptx_path.write_bytes(render_pptx(vesper, theme))
    presentation = Presentation(str(pptx_path))
    assert len(presentation.slides) == 9
    assert audit_pptx(pptx_path) == []
    text = slide_text(pptx_path)
    assert "Vesper Freight" in text
    assert "Synthetic fixture" in text
    assert "Executive summary" in text
    assert "Metric trace" in text
    assert ungrounded_numbers(text, vesper.ledger) == []
    html = render_html(vesper, theme)
    assert "https://" not in html
    assert "http://" not in html
    assert html.count("<section") == 9
    for title in (
        "Cover",
        "Executive summary",
        "Adoption and usage",
        "Value and ROI",
        "Support and SLA",
        "Peer benchmark",
        "Risks and opportunities",
        "Recommendations",
        "Metric trace",
    ):
        assert f"data-title='{title}'" in html
    assert "</section>176" not in html
    assert ungrounded_numbers(visible_text(html), vesper.ledger) == []
    document = build_slides_document(vesper, theme)
    assert document["synthetic"] is True
    assert len(document["slides"]) == 9


def test_every_account_deck_is_clean(settings, bundle, assumptions, tmp_path):
    for account in bundle.crm.list_accounts():
        result = generate_deck(
            account.account_id,
            "2026Q3",
            settings,
            assumptions,
            out_dir=tmp_path / account.account_id,
        )
        assert result.layout_issues == []
        assert result.slide_count == 9
        assert result.summary.synthetic is True
        package_text = slide_text(result.pptx_path)
        from quarterdeck.roi.engine import build_qbr

        package = build_qbr(account.account_id, "2026Q3", assumptions, bundle)
        assert ungrounded_numbers(package_text, package.ledger) == []
        html = open(result.html_path, encoding="utf-8").read()
        assert ungrounded_numbers(visible_text(html), package.ledger) == []
        if account.account_id == "vesper-freight":
            assert "#1F4E5A" in html or "1F4E5A" in html
        if account.account_id == "cinder-retail":
            assert "C4622D" in html


def test_customer_accent_changes_the_theme_token():
    themed = resolve_theme("bramble", "1F4E5A")
    plain = resolve_theme("bramble", None)
    assert themed.copper == "1F4E5A"
    assert plain.copper == "C4622D"
