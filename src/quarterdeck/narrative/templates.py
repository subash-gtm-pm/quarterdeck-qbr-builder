"""Deterministic QBR copy. Every figure comes from format_metric."""

from __future__ import annotations

from quarterdeck.formatting import format_metric
from quarterdeck.models import Account, Health, Insight, MetricLedger, Narrative


def _fmt(ledger: MetricLedger, name: str, period: str) -> str:
    return format_metric(ledger.get(name, period))


def _lines(insights: list[Insight], kind: str) -> list[str]:
    return [item.statement for item in insights if item.kind == kind]


def build_narrative(
    *,
    account: Account,
    quarter: str,
    quarter_label: str,
    prior_quarter: str | None,
    prior_label: str | None,
    health: Health,
    ledger: MetricLedger,
    insights: list[Insight],
    segment_label: str,
) -> Narrative:
    bullets = [
        (
            f"{account.name} is {health}. Value delivered this quarter is "
            f"{_fmt(ledger, 'value_delivered_usd', quarter)} against "
            f"{_fmt(ledger, 'quarterly_cost_usd', quarter)} of contract cost, a "
            f"{_fmt(ledger, 'roi_multiple', quarter)} return and a "
            f"{_fmt(ledger, 'payback_months', quarter)} month payback on "
            f"{_fmt(ledger, 'arr_usd', quarter)} ARR."
        ),
        (
            f"Adoption is {_fmt(ledger, 'adoption_rate', quarter)} of "
            f"{_fmt(ledger, 'licensed_seats', quarter)} licensed seats. "
            f"Seat utilization is {_fmt(ledger, 'seat_utilization', quarter)} and "
            f"team breadth is {_fmt(ledger, 'team_breadth', quarter)} "
            f"({_fmt(ledger, 'active_teams', quarter)} of "
            f"{_fmt(ledger, 'provisioned_teams', quarter)} teams)."
        ),
        (
            f"SLA attainment is {_fmt(ledger, 'sla_attainment', quarter)} on "
            f"{_fmt(ledger, 'sla_eligible', quarter)} eligible tickets, with "
            f"{_fmt(ledger, 'p1_incidents', quarter)} P1 incidents. CSAT is "
            f"{_fmt(ledger, 'csat', quarter)}."
        ),
        (f"Renewal is {_fmt(ledger, 'days_to_renewal', quarter)} days out ({account.renewal_date.isoformat()})."),
    ]
    if prior_quarter and prior_label and ledger.maybe("adoption_rate__qoq_pp", quarter):
        bullets[1] = (
            f"Adoption is {_fmt(ledger, 'adoption_rate', quarter)} of "
            f"{_fmt(ledger, 'licensed_seats', quarter)} licensed seats, from "
            f"{_fmt(ledger, 'adoption_rate', prior_quarter)} in {prior_label} "
            f"({_fmt(ledger, 'adoption_rate__qoq_pp', quarter)}). "
            f"Seat utilization is {_fmt(ledger, 'seat_utilization', quarter)} and "
            f"team breadth is {_fmt(ledger, 'team_breadth', quarter)}."
        )

    adoption_notes = [
        (
            f"{_fmt(ledger, 'active_users', quarter)} users took a key action. "
            f"Floorboard reached {_fmt(ledger, 'floorboard_active_users', quarter)} users "
            f"and Gauge reached {_fmt(ledger, 'gauge_active_users', quarter)}."
        )
    ]
    if prior_quarter and ledger.maybe("seat_utilization__qoq_pp", quarter):
        adoption_notes.append(
            f"Utilization moved {_fmt(ledger, 'seat_utilization__qoq_pp', quarter)} "
            f"and breadth moved {_fmt(ledger, 'team_breadth__qoq_pp', quarter)}."
        )
    adoption_notes.append(f"{_fmt(ledger, 'workflows_completed', quarter)} workflows completed in {quarter_label}.")

    value_notes = [
        (
            f"Workflow hours are {_fmt(ledger, 'workflow_hours', quarter)} and deflection "
            f"hours are {_fmt(ledger, 'deflection_hours', quarter)}, totaling "
            f"{_fmt(ledger, 'hours_saved', quarter)}."
        ),
        f"Net value is {_fmt(ledger, 'net_value_usd', quarter)}.",
        (
            f"Assumptions: {_fmt(ledger, 'hourly_rate_usd', 'assumption')} per hour, "
            f"{_fmt(ledger, 'minutes_saved_per_workflow', 'assumption')} minutes per workflow, "
            f"{_fmt(ledger, 'minutes_saved_per_deflected_ticket', 'assumption')} minutes "
            f"per deflected ticket."
        ),
    ]
    support_notes = [
        (
            f"Median first response is {_fmt(ledger, 'median_first_response_hours', quarter)} hours "
            f"and median resolution is {_fmt(ledger, 'median_resolution_hours', quarter)} hours."
        ),
        (
            f"{_fmt(ledger, 'tickets_closed', quarter)} tickets closed out of "
            f"{_fmt(ledger, 'tickets_opened', quarter)} opened."
        ),
    ]
    if prior_quarter and ledger.maybe("sla_attainment__qoq_pp", quarter):
        support_notes.append(f"SLA moved {_fmt(ledger, 'sla_attainment__qoq_pp', quarter)} versus {prior_label}.")
    benchmark_notes = [
        (
            f"Percentiles use the synthetic {segment_label} curve, a cohort of "
            f"{_fmt(ledger, 'cohort_n', quarter)} accounts."
        ),
        (
            f"Adoption is the {_fmt(ledger, 'adoption_rate__percentile', quarter)} percentile. "
            f"ROI is the {_fmt(ledger, 'roi_multiple__percentile', quarter)} percentile. "
            f"SLA is the {_fmt(ledger, 'sla_attainment__percentile', quarter)} percentile."
        ),
    ]
    return Narrative(
        executive_bullets=bullets,
        wins=_lines(insights, "win"),
        risks=_lines(insights, "risk"),
        opportunities=_lines(insights, "opportunity"),
        recommendations=_lines(insights, "recommendation"),
        adoption_notes=adoption_notes,
        value_notes=value_notes,
        support_notes=support_notes,
        benchmark_notes=benchmark_notes,
    )
