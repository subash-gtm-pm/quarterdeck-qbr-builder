"""Canonical display of a metric. Slides and the grounding guard share this."""

from __future__ import annotations

from quarterdeck.models import MetricRecord


def ordinal(value: int) -> str:
    number = abs(value)
    if 10 <= number % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{value}{suffix}"


def format_metric(record: MetricRecord) -> str:
    value = record.value
    unit = record.unit
    if unit == "ratio":
        return f"{value * 100:.1f}%"
    if unit == "usd":
        sign = "-" if value < 0 else ""
        return f"{sign}${abs(value):,.0f}"
    if unit == "multiple":
        return f"{value:.2f}x"
    if unit == "pp":
        return f"{value:+.1f} pp"
    if unit in {"hours", "months"}:
        return f"{value:,.1f}"
    if unit == "score":
        return f"{value:.1f}"
    if unit == "percentile":
        return ordinal(int(round(value)))
    if unit in {"count", "days"}:
        return f"{value:,.0f}"
    raise ValueError(f"Unknown unit '{unit}' on {record.metric_id}")


def segment_phrase(segment: str) -> str:
    return {"smb": "SMB", "mid_market": "mid-market", "enterprise": "enterprise"}[segment]
