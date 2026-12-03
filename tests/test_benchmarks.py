from __future__ import annotations

import pytest

from quarterdeck.connectors.mappers import BenchmarkCurve
from quarterdeck.roi.benchmarks import percentile


def _curve() -> BenchmarkCurve:
    return BenchmarkCurve(
        segment="mid_market",
        metric="adoption_rate",
        knots={10: 0.32, 25: 0.48, 50: 0.67, 75: 0.81, 90: 0.90},
    )


def test_percentile_on_a_knot():
    assert percentile(0.67, _curve()) == pytest.approx(50)


def test_percentile_midpoint():
    # Halfway from p50 0.67 to p75 0.81.
    assert percentile(0.74, _curve()) == pytest.approx(62.5)


def test_percentile_below_p10():
    assert percentile(0.16, _curve()) == pytest.approx(5)


def test_percentile_above_p90_caps_at_99():
    assert percentile(0.99, _curve()) == pytest.approx(99)


def test_vesper_adoption_is_above_the_mid_market_median(vesper):
    rank = vesper.ledger.value("adoption_rate__percentile", "2026Q3")
    assert rank > 90
    assert vesper.cohort_n == 48
