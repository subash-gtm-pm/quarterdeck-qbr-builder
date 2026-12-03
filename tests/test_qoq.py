from __future__ import annotations

import pytest

from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import build_qbr


def test_vesper_adoption_qoq(vesper):
    current = 112 / 120
    prior = 62 / 80
    assert vesper.ledger.value("adoption_rate__qoq_abs", "2026Q3") == pytest.approx(current - prior)
    assert vesper.ledger.value("adoption_rate__qoq_pct", "2026Q3") == pytest.approx((current - prior) / prior)
    assert vesper.ledger.value("adoption_rate__qoq_pp", "2026Q3") == pytest.approx((current - prior) * 100)


def test_cinder_adoption_fell(bundle, assumptions):
    package = build_qbr("cinder-retail", "2026Q3", assumptions, bundle)
    assert package.ledger.value("adoption_rate__qoq_pct", "2026Q3") < -0.2
    assert any(item.insight_id == "risk_adoption_decline" for item in package.insights)


def test_first_quarter_has_no_qoq(bundle):
    package = build_qbr(
        "marlow-health",
        "2026Q1",
        ValueAssumptions(),
        bundle,
    )
    assert package.prior_quarter is None
    assert package.ledger.maybe("adoption_rate__qoq_pp", "2026Q1") is None
    assert package.narrative.executive_bullets
