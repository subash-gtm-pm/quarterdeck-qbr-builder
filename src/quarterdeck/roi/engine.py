"""Deterministic ROI math. Every output is a MetricRecord."""

from __future__ import annotations

from quarterdeck.connectors.bundle import ConnectorBundle
from quarterdeck.errors import DataQualityError, GroundingError
from quarterdeck.models import (
    BillingQuarter,
    MetricLedger,
    MetricRecord,
    QbrPackage,
    SupportQuarter,
    UsageQuarter,
    ValueAssumptions,
)
from quarterdeck.narrative.polish import apply_polish
from quarterdeck.narrative.templates import build_narrative
from quarterdeck.roi.benchmarks import percentile
from quarterdeck.roi.rules import classify_health, evaluate_rules

# Named on purpose. A bare 60 or 4 in a formula would show up on the
# appendix as an untraceable digit. These constants are ledger records.
POLICY = {
    "minutes_per_hour": 60.0,
    "quarters_per_year": 4.0,
    "months_per_quarter": 3.0,
    "percent_scale": 100.0,
    "seat_expansion_rate": 0.15,
}

BENCHMARK_METRICS = (
    "adoption_rate",
    "seat_utilization",
    "team_breadth",
    "roi_multiple",
    "sla_attainment",
)

QOQ_METRICS = (
    "adoption_rate",
    "seat_utilization",
    "team_breadth",
    "hours_saved",
    "value_delivered_usd",
    "roi_multiple",
    "sla_attainment",
    "active_users",
    "workflows_completed",
    "p1_incidents",
    "tickets_opened",
)

RATIO_QOQ = {
    "adoption_rate",
    "seat_utilization",
    "team_breadth",
    "sla_attainment",
}


def _record(
    ledger: MetricLedger,
    *,
    account_id: str,
    name: str,
    period: str,
    value: float,
    unit: str,
    source: str,
    formula: str | None = None,
    inputs: list[str] | None = None,
) -> MetricRecord:
    metric_id = f"{account_id}:{period}:{name}"
    return ledger.add(
        MetricRecord(
            metric_id=metric_id,
            account_id=account_id,
            name=name,
            period=period,
            value=float(value),
            unit=unit,
            source=source,
            formula=formula,
            inputs=inputs or [],
            synthetic=True,
        )
    )


def _id(account_id: str, period: str, name: str) -> str:
    return f"{account_id}:{period}:{name}"


_ASSUMPTIONS = {
    "hourly_rate_usd",
    "minutes_saved_per_workflow",
    "minutes_saved_per_deflected_ticket",
}
_POLICY = set(POLICY)


def _inputs(account_id: str, period: str, names: list[str]) -> list[str]:
    linked: list[str] = []
    for name in names:
        if name == "weeks_in_quarter":
            linked.append(_id(account_id, "calendar", name))
        elif name in _ASSUMPTIONS:
            linked.append(_id(account_id, "assumption", name))
        elif name in _POLICY:
            linked.append(_id(account_id, "policy", name))
        else:
            linked.append(_id(account_id, period, name))
    return linked


def compute_quarter(
    ledger: MetricLedger,
    *,
    account_id: str,
    period: str,
    usage: UsageQuarter,
    support: SupportQuarter,
    billing: BillingQuarter,
    assumptions: ValueAssumptions,
    weeks: int,
) -> None:
    raw_counts = {
        "licensed_seats": usage.licensed_seats,
        "active_users": usage.active_users,
        "weekly_active_user_weeks": usage.weekly_active_user_weeks,
        "provisioned_teams": usage.provisioned_teams,
        "active_teams": usage.active_teams,
        "workflows_completed": usage.workflows_completed,
        "deflected_tickets": usage.deflected_tickets,
        "floorboard_active_users": usage.floorboard_active_users,
        "gauge_active_users": usage.gauge_active_users,
        "tickets_opened": support.tickets_opened,
        "tickets_closed": support.tickets_closed,
        "sla_met_count": support.sla_met_count,
        "sla_eligible": support.sla_eligible,
        "p1_incidents": support.p1_incidents,
        "csat_responses": support.csat_responses,
    }
    for name, value in raw_counts.items():
        source = "support_api" if name.startswith(("tickets", "sla", "p1", "csat")) else "usage_api"
        _record(
            ledger,
            account_id=account_id,
            name=name,
            period=period,
            value=value,
            unit="count",
            source=source,
        )
    _record(
        ledger,
        account_id=account_id,
        name="csat_sum",
        period=period,
        value=support.csat_sum,
        unit="score",
        source="support_api",
    )
    _record(
        ledger,
        account_id=account_id,
        name="median_first_response_hours",
        period=period,
        value=support.median_first_response_hours,
        unit="hours",
        source="support_api",
    )
    _record(
        ledger,
        account_id=account_id,
        name="median_resolution_hours",
        period=period,
        value=support.median_resolution_hours,
        unit="hours",
        source="support_api",
    )
    _record(
        ledger,
        account_id=account_id,
        name="arr_usd",
        period=period,
        value=billing.arr_usd,
        unit="usd",
        source="crm",
    )
    _record(
        ledger,
        account_id=account_id,
        name="expansion_pipeline_usd",
        period=period,
        value=billing.expansion_pipeline_usd,
        unit="usd",
        source="crm",
    )
    _record(
        ledger,
        account_id=account_id,
        name="discount_pct",
        period=period,
        value=billing.discount_pct,
        unit="ratio",
        source="crm",
    )

    adoption = usage.active_users / usage.licensed_seats
    utilization = usage.weekly_active_user_weeks / (usage.licensed_seats * weeks)
    breadth = usage.active_teams / usage.provisioned_teams
    workflow_hours = usage.workflows_completed * assumptions.minutes_saved_per_workflow / POLICY["minutes_per_hour"]
    deflection_hours = (
        usage.deflected_tickets * assumptions.minutes_saved_per_deflected_ticket / POLICY["minutes_per_hour"]
    )
    hours_saved = workflow_hours + deflection_hours
    value = hours_saved * assumptions.hourly_rate_usd
    quarterly_cost = billing.arr_usd / POLICY["quarters_per_year"]
    if quarterly_cost <= 0:
        raise DataQualityError("Quarterly contract cost must be positive.")
    roi = value / quarterly_cost
    net = value - quarterly_cost
    if value <= 0:
        raise DataQualityError("Value delivered is zero, so payback is undefined.")
    payback = billing.arr_usd / (value / POLICY["months_per_quarter"])
    sla = support.sla_met_count / support.sla_eligible
    if support.csat_responses <= 0:
        raise DataQualityError("CSAT responses are required in this book.")
    csat = support.csat_sum / support.csat_responses
    proposed_seats = round(usage.licensed_seats * POLICY["seat_expansion_rate"])

    derived: list[tuple[str, float, str, str, list[str]]] = [
        (
            "adoption_rate",
            adoption,
            "ratio",
            "active_users / licensed_seats",
            ["active_users", "licensed_seats"],
        ),
        (
            "seat_utilization",
            utilization,
            "ratio",
            "weekly_active_user_weeks / (licensed_seats * weeks_in_quarter)",
            ["weekly_active_user_weeks", "licensed_seats", "weeks_in_quarter"],
        ),
        (
            "team_breadth",
            breadth,
            "ratio",
            "active_teams / provisioned_teams",
            ["active_teams", "provisioned_teams"],
        ),
        (
            "workflow_hours",
            workflow_hours,
            "hours",
            "workflows_completed * minutes_saved_per_workflow / minutes_per_hour",
            ["workflows_completed", "minutes_saved_per_workflow", "minutes_per_hour"],
        ),
        (
            "deflection_hours",
            deflection_hours,
            "hours",
            "deflected_tickets * minutes_saved_per_deflected_ticket / minutes_per_hour",
            ["deflected_tickets", "minutes_saved_per_deflected_ticket", "minutes_per_hour"],
        ),
        (
            "hours_saved",
            hours_saved,
            "hours",
            "workflow_hours + deflection_hours",
            ["workflow_hours", "deflection_hours"],
        ),
        (
            "value_delivered_usd",
            value,
            "usd",
            "hours_saved * hourly_rate_usd",
            ["hours_saved", "hourly_rate_usd"],
        ),
        (
            "quarterly_cost_usd",
            quarterly_cost,
            "usd",
            "arr_usd / quarters_per_year",
            ["arr_usd", "quarters_per_year"],
        ),
        (
            "roi_multiple",
            roi,
            "multiple",
            "value_delivered_usd / quarterly_cost_usd",
            ["value_delivered_usd", "quarterly_cost_usd"],
        ),
        (
            "net_value_usd",
            net,
            "usd",
            "value_delivered_usd - quarterly_cost_usd",
            ["value_delivered_usd", "quarterly_cost_usd"],
        ),
        (
            "payback_months",
            payback,
            "months",
            "arr_usd / (value_delivered_usd / months_per_quarter)",
            ["arr_usd", "value_delivered_usd", "months_per_quarter"],
        ),
        (
            "sla_attainment",
            sla,
            "ratio",
            "sla_met_count / sla_eligible",
            ["sla_met_count", "sla_eligible"],
        ),
        (
            "csat",
            csat,
            "score",
            "csat_sum / csat_responses",
            ["csat_sum", "csat_responses"],
        ),
        (
            "proposed_seat_expansion",
            proposed_seats,
            "count",
            "round(licensed_seats * seat_expansion_rate)",
            ["licensed_seats", "seat_expansion_rate"],
        ),
    ]
    for name, value_out, unit, formula, inputs in derived:
        _record(
            ledger,
            account_id=account_id,
            name=name,
            period=period,
            value=value_out,
            unit=unit,
            source="computed",
            formula=formula,
            inputs=_inputs(account_id, period, inputs),
        )


def _add_qoq(ledger: MetricLedger, account_id: str, quarter: str, prior: str) -> None:
    for name in QOQ_METRICS:
        current = ledger.get(name, quarter)
        previous = ledger.get(name, prior)
        absolute = current.value - previous.value
        _record(
            ledger,
            account_id=account_id,
            name=f"{name}__qoq_abs",
            period=quarter,
            value=absolute,
            unit=current.unit if current.unit != "ratio" else "ratio",
            source="computed",
            formula=f"{name} - prior {name}",
            inputs=[current.metric_id, previous.metric_id],
        )
        # A zero prior makes a relative change undefined. Skip it instead of
        # writing an infinity the narrative might print.
        if previous.value != 0:
            _record(
                ledger,
                account_id=account_id,
                name=f"{name}__qoq_pct",
                period=quarter,
                value=absolute / previous.value,
                unit="ratio",
                source="computed",
                formula=f"({name} - prior) / prior",
                inputs=[current.metric_id, previous.metric_id],
            )
        if name in RATIO_QOQ:
            _record(
                ledger,
                account_id=account_id,
                name=f"{name}__qoq_pp",
                period=quarter,
                value=absolute * 100.0,
                unit="pp",
                source="computed",
                formula=f"({name} - prior) * percent_scale",
                inputs=[current.metric_id, previous.metric_id],
            )


def build_qbr(
    account_id: str,
    quarter: str,
    assumptions: ValueAssumptions,
    bundle: ConnectorBundle,
    *,
    polish: str = "off",
    settings=None,
) -> QbrPackage:
    account = bundle.crm.fetch_account(account_id)
    info = bundle.quarter(quarter)
    history = bundle.history_through(quarter)
    weeks = bundle.book.weeks_in_quarter
    ledger = MetricLedger()

    _record(
        ledger,
        account_id=account_id,
        name="weeks_in_quarter",
        period="calendar",
        value=weeks,
        unit="count",
        source="calendar",
        formula="fixture calendar constant",
    )
    policy_units = {
        "minutes_per_hour": "count",
        "quarters_per_year": "count",
        "months_per_quarter": "count",
        "percent_scale": "count",
        "seat_expansion_rate": "ratio",
    }
    for name, value in POLICY.items():
        _record(
            ledger,
            account_id=account_id,
            name=name,
            period="policy",
            value=value,
            unit=policy_units[name],
            source="policy",
            formula="conversion constant",
        )
    _record(
        ledger,
        account_id=account_id,
        name="hourly_rate_usd",
        period="assumption",
        value=assumptions.hourly_rate_usd,
        unit="usd",
        source="assumption",
    )
    _record(
        ledger,
        account_id=account_id,
        name="minutes_saved_per_workflow",
        period="assumption",
        value=assumptions.minutes_saved_per_workflow,
        unit="count",
        source="assumption",
    )
    _record(
        ledger,
        account_id=account_id,
        name="minutes_saved_per_deflected_ticket",
        period="assumption",
        value=assumptions.minutes_saved_per_deflected_ticket,
        unit="count",
        source="assumption",
    )

    for period in history:
        compute_quarter(
            ledger,
            account_id=account_id,
            period=period,
            usage=bundle.usage.fetch(account_id, period),
            support=bundle.support.fetch(account_id, period),
            billing=bundle.crm.fetch_billing(account_id, period),
            assumptions=assumptions,
            weeks=weeks,
        )

    days = (account.renewal_date - info.prepared_on).days
    _record(
        ledger,
        account_id=account_id,
        name="days_to_renewal",
        period=quarter,
        value=days,
        unit="days",
        source="computed",
        formula="renewal_date - prepared_on",
    )

    if info.prior:
        _add_qoq(ledger, account_id, quarter, info.prior)

    cohort = bundle.benchmarks.cohort_n(account.segment)
    _record(
        ledger,
        account_id=account_id,
        name="cohort_n",
        period=quarter,
        value=cohort,
        unit="count",
        source="benchmark_fixture",
        formula="synthetic cohort size for the segment",
    )
    for name in BENCHMARK_METRICS:
        curve = bundle.benchmarks.curve(account.segment, name)
        rank = percentile(ledger.value(name, quarter), curve)
        _record(
            ledger,
            account_id=account_id,
            name=f"{name}__percentile",
            period=quarter,
            value=rank,
            unit="percentile",
            source="computed",
            formula="linear interpolation on synthetic peer knots",
            inputs=[_id(account_id, quarter, name)],
        )
        for knot, knot_value in curve.knots.items():
            _record(
                ledger,
                account_id=account_id,
                name=f"{name}__p{knot}",
                period=quarter,
                value=knot_value,
                unit="ratio" if name != "roi_multiple" else "multiple",
                source="benchmark_fixture",
                formula=f"synthetic {account.segment} p{knot}",
            )

    health_score, health = classify_health(ledger, quarter, info.prior)
    _record(
        ledger,
        account_id=account_id,
        name="health_score",
        period=quarter,
        value=health_score,
        unit="count",
        source="computed",
        formula="weighted health rules in roi/rules.py",
    )

    insights = evaluate_rules(ledger, account, quarter, info.prior)
    package = QbrPackage(
        account=account,
        quarter=quarter,
        quarter_label=info.label,
        prior_quarter=info.prior,
        prepared_on=info.prepared_on,
        history=history,
        assumptions=assumptions,
        ledger=ledger,
        health=health,
        health_score=health_score,
        segment_label=bundle.benchmarks.segment_label(account.segment),
        cohort_n=cohort,
        insights=insights,
        narrative=build_narrative(
            account=account,
            quarter=quarter,
            quarter_label=info.label,
            prior_quarter=info.prior,
            prior_label=bundle.quarter(info.prior).label if info.prior else None,
            health=health,
            ledger=ledger,
            insights=insights,
            segment_label=bundle.benchmarks.segment_label(account.segment),
        ),
        narrative_mode="template",
        synthetic=True,
    )
    polished = apply_polish(package, polish=polish, settings=settings)
    if polished.narrative_mode == "template":
        from quarterdeck.narrative.guard import ungrounded_numbers

        violations = ungrounded_numbers(package.narrative.prose(), package.ledger)
        if violations:
            raise GroundingError(violations)
    return polished
