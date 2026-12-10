"""Health, wins, risks, and opportunities. Thresholds are documented in roi-methodology.md."""

from __future__ import annotations

from quarterdeck.formatting import format_metric
from quarterdeck.models import Account, Health, Insight, MetricLedger

# Adoption
ADOPTION_STRONG = 0.80
ADOPTION_OK = 0.60
ADOPTION_LOW = 0.45
# ROI multiple
ROI_STRONG = 2.0
ROI_OK = 1.0
ROI_WEAK = 0.6
ROI_WIN = 1.5
# SLA
SLA_STRONG = 0.97
SLA_RISK = 0.95
SLA_LOW = 0.93
# Utilization
UTIL_STRONG = 0.75
UTIL_LOW = 0.40
UTIL_FULL = 0.85
# QoQ adoption, relative
QOQ_DROP = -0.10
QOQ_SOFT = -0.04
QOQ_GAIN = 0.08
QOQ_WIN_PP = 5.0
# Other
P1_CLUSTER = 2
P1_SINGLE = 1
RENEWAL_SOON_DAYS = 90
RENEWAL_WINDOW_DAYS = 120
PIPELINE_MIN = 20_000
GAUGE_THIN = 0.20
FLOORBOARD_STRONG = 0.55
SEAT_EXPANSION_RATE = 0.15


def _fmt(ledger: MetricLedger, name: str, period: str) -> str:
    return format_metric(ledger.get(name, period))


def _ids(ledger: MetricLedger, period: str, *names: str) -> list[str]:
    found: list[str] = []
    for name in names:
        if name in {
            "hourly_rate_usd",
            "minutes_saved_per_workflow",
            "minutes_saved_per_deflected_ticket",
        }:
            found.append(ledger.get(name, "assumption").metric_id)
        elif name == "weeks_in_quarter":
            found.append(ledger.get(name, "calendar").metric_id)
        else:
            found.append(ledger.get(name, period).metric_id)
    return found


def classify_health(ledger: MetricLedger, quarter: str, prior: str | None) -> tuple[int, Health]:
    """Label the account for the cover slide.

    The score is a conversation label, not a probability. Expanding starts at 5
    so one strong chart cannot hide a weak renewal. Steady starts at 2 so a
    flat, healthy account is not marked at-risk. A single P1 still costs a
    point: urgent incidents dominate the meeting even when the count is small.
    """
    score = 0
    adoption = ledger.value("adoption_rate", quarter)
    roi = ledger.value("roi_multiple", quarter)
    sla = ledger.value("sla_attainment", quarter)
    util = ledger.value("seat_utilization", quarter)
    p1 = ledger.value("p1_incidents", quarter)
    days = ledger.value("days_to_renewal", quarter)

    if adoption >= ADOPTION_STRONG:
        score += 2
    elif adoption >= ADOPTION_OK:
        score += 1
    elif adoption < ADOPTION_LOW:
        score -= 1

    if roi >= ROI_STRONG:
        score += 2
    elif roi >= ROI_OK:
        score += 1
    elif roi < ROI_WEAK:
        score -= 2

    if sla >= SLA_STRONG:
        score += 1
    elif sla < SLA_LOW:
        score -= 1

    if prior and ledger.maybe("adoption_rate__qoq_pct", quarter):
        delta = ledger.value("adoption_rate__qoq_pct", quarter)
        if delta <= QOQ_DROP:
            score -= 2
        elif delta <= QOQ_SOFT:
            score -= 1
        elif delta >= QOQ_GAIN:
            score += 1

    if p1 >= 3:
        score -= 2
    elif p1 >= P1_SINGLE:
        score -= 1

    if util >= UTIL_STRONG:
        score += 1
    elif util < UTIL_LOW:
        score -= 1

    if days <= RENEWAL_SOON_DAYS and roi < ROI_OK:
        score -= 1

    if score >= 5:
        return score, "expanding"
    if score >= 2:
        return score, "steady"
    return score, "at_risk"


def evaluate_rules(
    ledger: MetricLedger,
    account: Account,
    quarter: str,
    prior: str | None,
) -> list[Insight]:
    insights: list[Insight] = []
    adoption = ledger.value("adoption_rate", quarter)
    roi = ledger.value("roi_multiple", quarter)
    sla = ledger.value("sla_attainment", quarter)
    util = ledger.value("seat_utilization", quarter)
    p1 = ledger.value("p1_incidents", quarter)
    days = ledger.value("days_to_renewal", quarter)
    pipeline = ledger.value("expansion_pipeline_usd", quarter)
    licensed = ledger.value("licensed_seats", quarter)
    gauge_share = ledger.value("gauge_active_users", quarter) / licensed
    floorboard_share = ledger.value("floorboard_active_users", quarter) / licensed

    if roi >= ROI_WIN:
        insights.append(
            Insight(
                insight_id="win_roi",
                kind="win",
                severity="info",
                title="Value cleared the win line",
                statement=(
                    f"ROI is {_fmt(ledger, 'roi_multiple', quarter)} on "
                    f"{_fmt(ledger, 'value_delivered_usd', quarter)} of delivered value."
                ),
                evidence=_ids(ledger, quarter, "roi_multiple", "value_delivered_usd"),
            )
        )
    if prior and ledger.maybe("adoption_rate__qoq_pp", quarter):
        if ledger.value("adoption_rate__qoq_pp", quarter) >= QOQ_WIN_PP:
            insights.append(
                Insight(
                    insight_id="win_adoption_gain",
                    kind="win",
                    severity="info",
                    title="Adoption gained",
                    statement=(
                        f"Adoption moved {_fmt(ledger, 'adoption_rate__qoq_pp', quarter)} "
                        f"from {_fmt(ledger, 'adoption_rate', prior)} to "
                        f"{_fmt(ledger, 'adoption_rate', quarter)}."
                    ),
                    evidence=_ids(
                        ledger,
                        quarter,
                        "adoption_rate__qoq_pp",
                        "adoption_rate",
                    )
                    + [ledger.get("adoption_rate", prior).metric_id],
                )
            )
    if sla >= SLA_STRONG:
        insights.append(
            Insight(
                insight_id="win_sla",
                kind="win",
                severity="info",
                title="SLA held",
                statement=(
                    f"SLA attainment is {_fmt(ledger, 'sla_attainment', quarter)} "
                    f"on {_fmt(ledger, 'sla_eligible', quarter)} eligible tickets."
                ),
                evidence=_ids(ledger, quarter, "sla_attainment", "sla_eligible"),
            )
        )
    if util >= UTIL_STRONG:
        insights.append(
            Insight(
                insight_id="win_utilization",
                kind="win",
                severity="info",
                title="Seats are in use",
                statement=f"Seat utilization is {_fmt(ledger, 'seat_utilization', quarter)}.",
                evidence=_ids(ledger, quarter, "seat_utilization"),
            )
        )

    if adoption < ADOPTION_LOW:
        insights.append(
            Insight(
                insight_id="risk_low_adoption",
                kind="risk",
                severity="high",
                title="Low adoption",
                statement=(
                    f"Adoption is {_fmt(ledger, 'adoption_rate', quarter)} of "
                    f"{_fmt(ledger, 'licensed_seats', quarter)} seats "
                    f"({_fmt(ledger, 'active_users', quarter)} active)."
                ),
                evidence=_ids(ledger, quarter, "adoption_rate", "licensed_seats", "active_users"),
            )
        )
    if prior and ledger.maybe("adoption_rate__qoq_pct", quarter):
        if ledger.value("adoption_rate__qoq_pct", quarter) <= -0.08:
            insights.append(
                Insight(
                    insight_id="risk_adoption_decline",
                    kind="risk",
                    severity="high",
                    title="Adoption declined",
                    statement=(
                        f"Adoption moved {_fmt(ledger, 'adoption_rate__qoq_pp', quarter)} "
                        f"from {_fmt(ledger, 'adoption_rate', prior)}."
                    ),
                    evidence=_ids(ledger, quarter, "adoption_rate__qoq_pp")
                    + [ledger.get("adoption_rate", prior).metric_id],
                )
            )
    if util < UTIL_LOW:
        insights.append(
            Insight(
                insight_id="risk_low_utilization",
                kind="risk",
                severity="medium",
                title="Low seat utilization",
                statement=(
                    f"Seat utilization is {_fmt(ledger, 'seat_utilization', quarter)} "
                    f"across {_fmt(ledger, 'licensed_seats', quarter)} licensed seats."
                ),
                evidence=_ids(ledger, quarter, "seat_utilization", "licensed_seats"),
            )
        )
    if sla < SLA_RISK:
        insights.append(
            Insight(
                insight_id="risk_sla",
                kind="risk",
                severity="high" if sla < SLA_LOW else "medium",
                title="SLA missed",
                statement=(
                    f"SLA attainment is {_fmt(ledger, 'sla_attainment', quarter)} "
                    f"with {_fmt(ledger, 'p1_incidents', quarter)} P1 incidents."
                ),
                evidence=_ids(ledger, quarter, "sla_attainment", "p1_incidents"),
            )
        )
    if p1 >= P1_CLUSTER:
        insights.append(
            Insight(
                insight_id="risk_p1",
                kind="risk",
                severity="high",
                title="P1 cluster",
                statement=(
                    f"{_fmt(ledger, 'p1_incidents', quarter)} P1 incidents landed this quarter. "
                    f"Median resolution is {_fmt(ledger, 'median_resolution_hours', quarter)} hours."
                ),
                evidence=_ids(ledger, quarter, "p1_incidents", "median_resolution_hours"),
            )
        )
    if roi < ROI_OK:
        insights.append(
            Insight(
                insight_id="risk_roi",
                kind="risk",
                severity="high" if roi < ROI_WEAK else "medium",
                title="Value below contract cost",
                statement=(
                    f"ROI is {_fmt(ledger, 'roi_multiple', quarter)}. Value delivered is "
                    f"{_fmt(ledger, 'value_delivered_usd', quarter)} against "
                    f"{_fmt(ledger, 'quarterly_cost_usd', quarter)} of quarterly contract cost."
                ),
                evidence=_ids(ledger, quarter, "roi_multiple", "value_delivered_usd", "quarterly_cost_usd"),
            )
        )
    if days <= RENEWAL_WINDOW_DAYS and (roi < 1.2 or adoption < ADOPTION_OK):
        insights.append(
            Insight(
                insight_id="risk_renewal",
                kind="risk",
                severity="high" if days <= RENEWAL_SOON_DAYS else "medium",
                title="Renewal pressure",
                statement=(
                    f"Renewal is in {_fmt(ledger, 'days_to_renewal', quarter)} days and ROI is "
                    f"{_fmt(ledger, 'roi_multiple', quarter)}."
                ),
                evidence=_ids(ledger, quarter, "days_to_renewal", "roi_multiple"),
            )
        )

    if util >= UTIL_FULL and adoption >= UTIL_FULL:
        insights.append(
            Insight(
                insight_id="opp_seats",
                kind="opportunity",
                severity="medium",
                title="Seat expansion",
                statement=(
                    f"Utilization is {_fmt(ledger, 'seat_utilization', quarter)} with adoption "
                    f"{_fmt(ledger, 'adoption_rate', quarter)}. The seat rule proposes "
                    f"{_fmt(ledger, 'proposed_seat_expansion', quarter)} more seats."
                ),
                evidence=_ids(
                    ledger,
                    quarter,
                    "seat_utilization",
                    "adoption_rate",
                    "proposed_seat_expansion",
                ),
            )
        )
    if gauge_share < GAUGE_THIN and floorboard_share >= FLOORBOARD_STRONG:
        insights.append(
            Insight(
                insight_id="opp_gauge",
                kind="opportunity",
                severity="medium",
                title="Gauge is thin",
                statement=(
                    f"Gauge is active for {_fmt(ledger, 'gauge_active_users', quarter)} users "
                    f"and Floorboard for {_fmt(ledger, 'floorboard_active_users', quarter)} "
                    f"of {_fmt(ledger, 'licensed_seats', quarter)} seats."
                ),
                evidence=_ids(
                    ledger,
                    quarter,
                    "gauge_active_users",
                    "floorboard_active_users",
                    "licensed_seats",
                ),
            )
        )
    if roi >= ROI_STRONG:
        insights.append(
            Insight(
                insight_id="opp_value_review",
                kind="opportunity",
                severity="low",
                title="Executive value review",
                statement=(
                    f"Walk {account.buyer_role} through "
                    f"{_fmt(ledger, 'value_delivered_usd', quarter)} of value on "
                    f"{_fmt(ledger, 'quarterly_cost_usd', quarter)} of quarterly cost "
                    f"({_fmt(ledger, 'roi_multiple', quarter)})."
                ),
                evidence=_ids(ledger, quarter, "value_delivered_usd", "quarterly_cost_usd", "roi_multiple"),
            )
        )
    if pipeline >= PIPELINE_MIN:
        insights.append(
            Insight(
                insight_id="opp_pipeline",
                kind="opportunity",
                severity="low",
                title="Open expansion pipeline",
                statement=(f"CRM shows {_fmt(ledger, 'expansion_pipeline_usd', quarter)} of open expansion pipeline."),
                evidence=_ids(ledger, quarter, "expansion_pipeline_usd"),
            )
        )

    insights.extend(_recommendations(insights, ledger, account, quarter))
    return insights


def _recommendations(
    insights: list[Insight],
    ledger: MetricLedger,
    account: Account,
    quarter: str,
) -> list[Insight]:
    by_id = {item.insight_id: item for item in insights}
    planned: list[Insight] = []

    def add(source_id: str, title: str, prefix: str) -> None:
        source = by_id.get(source_id)
        if source is None:
            return
        planned.append(
            Insight(
                insight_id=f"rec_{source_id}",
                kind="recommendation",
                severity=source.severity,
                title=title,
                statement=f"{prefix} {source.statement}",
                evidence=list(source.evidence),
            )
        )

    add("risk_renewal", "Put a save plan on the calendar", "Start with renewal.")
    add("risk_low_adoption", "Run an activation plan", "Activate the dark seats.")
    add("risk_adoption_decline", "Stop the adoption slide", "Name the teams that went quiet.")
    add("risk_sla", "Review support with the buyer", "Take support into the room.")
    add("risk_p1", "Close the P1 pattern", "Ask support for the incident narrative.")
    add("risk_roi", "Rebuild the value story", "Revisit the value drivers with the operator.")
    add("opp_seats", "Propose the extra seats", "Ask for the seats the usage supports.")
    add("opp_gauge", "Introduce Gauge", f"Take Gauge to the {account.buyer_role}.")
    add("opp_value_review", "Book the value review", "Use the quarter as the leave-behind.")
    add("opp_pipeline", "Qualify the open pipeline", "Confirm the CRM opportunity is real.")

    if not planned:
        planned.append(
            Insight(
                insight_id="rec_hold",
                kind="recommendation",
                severity="info",
                title="Hold the cadence",
                statement=(
                    f"Hold the quarterly cadence. ROI is {_fmt(ledger, 'roi_multiple', quarter)} "
                    f"and adoption is {_fmt(ledger, 'adoption_rate', quarter)}."
                ),
                evidence=_ids(ledger, quarter, "roi_multiple", "adoption_rate"),
            )
        )
    # Four asks fit the recommendations slide. Later rules still appear as
    # risks or opportunities; they are not dropped from the diagnosis.
    return planned[:4]
