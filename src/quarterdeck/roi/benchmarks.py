"""Percentile interpolation against a synthetic peer curve."""

from __future__ import annotations

from quarterdeck.connectors.mappers import BenchmarkCurve

KNOTS = (10, 25, 50, 75, 90)


def percentile(value: float, curve: BenchmarkCurve) -> float:
    """Place a value on a five-knot curve.

    The fixture only publishes p10, p25, p50, p75, and p90, so the rank is
    linear between those knots rather than a fitted distribution. The ends
    stay inside 1 and 99 so a slide never says 0th or 120th, which a CSM
    would read as a broken chart. An exact knot returns that knot's percentile.
    """
    points = [(curve.knots[knot], float(knot)) for knot in KNOTS]
    if value <= points[0][0]:
        floor = points[0][0]
        if floor <= 0:
            return 1.0
        return max(1.0, 10.0 * value / floor)
    if value >= points[-1][0]:
        span = points[-1][0] - points[-2][0]
        if span <= 0:
            return 99.0
        extra = (value - points[-1][0]) / span
        return min(99.0, 90.0 + extra * 9.0)
    for (left_value, left_pct), (right_value, right_pct) in zip(points, points[1:], strict=False):
        if left_value <= value <= right_value:
            if right_value == left_value:
                return left_pct
            share = (value - left_value) / (right_value - left_value)
            return left_pct + share * (right_pct - left_pct)
    return 50.0
