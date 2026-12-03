"""View model shared by the PowerPoint and HTML renderers."""

from __future__ import annotations

from dataclasses import dataclass

from quarterdeck.formatting import format_metric
from quarterdeck.models import QbrPackage

EMPTY_RISK = "No risk rule fired this quarter."
EMPTY_OPPORTUNITY = "No expansion rule fired this quarter."
EMPTY_WIN = "No win rule fired this quarter."

APPENDIX_METRICS = (
    "adoption_rate",
    "seat_utilization",
    "team_breadth",
    "hours_saved",
    "value_delivered_usd",
    "quarterly_cost_usd",
    "roi_multiple",
    "payback_months",
    "sla_attainment",
    "csat",
    "p1_incidents",
    "days_to_renewal",
)


@dataclass(frozen=True)
class Card:
    label: str
    value: str
    note: str


def _fmt(package: QbrPackage, name: str, period: str | None = None) -> str:
    return format_metric(package.ledger.get(name, period or package.quarter))


def cover_facts(package: QbrPackage) -> list[tuple[str, str]]:
    return [
        ("Review date", package.prepared_on.isoformat()),
        ("Customer success manager", package.account.csm_name),
        ("Economic buyer", package.account.buyer_role),
        (
            "Segment",
            f"{package.segment_label} · {package.account.industry} · {package.account.region}",
        ),
        ("Contract ARR", _fmt(package, "arr_usd")),
        (
            "Renewal",
            f"{package.account.renewal_date.isoformat()} · {_fmt(package, 'days_to_renewal')} days",
        ),
        ("Licensed seats", _fmt(package, "licensed_seats")),
        ("Health", package.health.replace("_", " ")),
    ]


def executive_cards(package: QbrPackage) -> list[Card]:
    return [
        Card("Value delivered", _fmt(package, "value_delivered_usd"), "hours times the hourly rate"),
        Card("ROI multiple", _fmt(package, "roi_multiple"), "value divided by quarterly cost"),
        Card("Adoption", _fmt(package, "adoption_rate"), "active users divided by seats"),
        Card("SLA", _fmt(package, "sla_attainment"), "met tickets divided by eligible"),
    ]


def adoption_cards(package: QbrPackage) -> list[Card]:
    return [
        Card("Adoption", _fmt(package, "adoption_rate"), "active users / licensed seats"),
        Card("Utilization", _fmt(package, "seat_utilization"), "active seat-weeks / capacity"),
        Card("Team breadth", _fmt(package, "team_breadth"), "active teams / provisioned"),
        Card("Workflows", _fmt(package, "workflows_completed"), "completed this quarter"),
    ]


def value_cards(package: QbrPackage) -> list[Card]:
    return [
        Card("Hours saved", _fmt(package, "hours_saved"), "workflow hours plus deflection"),
        Card("Value delivered", _fmt(package, "value_delivered_usd"), "hours times the hourly rate"),
        Card("Quarterly cost", _fmt(package, "quarterly_cost_usd"), "ARR split across the year"),
        Card("Payback", _fmt(package, "payback_months"), "months at this quarter's run-rate"),
    ]


def support_cards(package: QbrPackage) -> list[Card]:
    return [
        Card("SLA", _fmt(package, "sla_attainment"), "met / eligible"),
        Card("CSAT", _fmt(package, "csat"), "average response on a five-point scale"),
        Card("P1 incidents", _fmt(package, "p1_incidents"), "opened this quarter"),
        Card("Resolution", _fmt(package, "median_resolution_hours"), "median hours"),
    ]


def history(package: QbrPackage, name: str) -> tuple[list[str], list[float]]:
    labels = [quarter[-2:] for quarter in package.history]
    values = [package.ledger.value(name, quarter) for quarter in package.history]
    return labels, values


def percentile_items(package: QbrPackage) -> list[tuple[str, float, str]]:
    rows = (
        ("adoption_rate", "Adoption"),
        ("seat_utilization", "Utilization"),
        ("team_breadth", "Breadth"),
        ("roi_multiple", "ROI"),
        ("sla_attainment", "SLA"),
    )
    items: list[tuple[str, float, str]] = []
    for name, label in rows:
        record = package.ledger.get(f"{name}__percentile", package.quarter)
        items.append((label, record.value, format_metric(record)))
    return items


def appendix_rows(package: QbrPackage) -> list[tuple[str, str, str, str]]:
    rows: list[tuple[str, str, str, str]] = []
    for name in APPENDIX_METRICS:
        record = package.ledger.get(name, package.quarter)
        rows.append(
            (
                record.name,
                format_metric(record),
                record.source,
                record.formula or "source field",
            )
        )
    return rows
