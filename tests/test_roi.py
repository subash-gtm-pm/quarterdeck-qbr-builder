from __future__ import annotations

import pytest

from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import POLICY, build_qbr


def test_vesper_q3_roi_matches_the_formula(vesper):
    workflows = 4280
    deflected = 310
    rate = 92
    minutes_workflow = 18
    minutes_ticket = 22
    arr = 186_000
    hours = (
        workflows * minutes_workflow / POLICY["minutes_per_hour"]
        + deflected * minutes_ticket / POLICY["minutes_per_hour"]
    )
    value = hours * rate
    quarterly_cost = arr / POLICY["quarters_per_year"]
    roi = value / quarterly_cost
    payback = arr / (value / POLICY["months_per_quarter"])
    ledger = vesper.ledger
    assert ledger.value("hours_saved", "2026Q3") == pytest.approx(hours)
    assert ledger.value("value_delivered_usd", "2026Q3") == pytest.approx(value)
    assert ledger.value("quarterly_cost_usd", "2026Q3") == pytest.approx(quarterly_cost)
    assert ledger.value("roi_multiple", "2026Q3") == pytest.approx(roi)
    assert ledger.value("payback_months", "2026Q3") == pytest.approx(payback)
    assert ledger.value("net_value_usd", "2026Q3") == pytest.approx(value - quarterly_cost)
    assert roi > 2


def test_adoption_utilization_and_breadth_are_ratios(vesper):
    assert vesper.ledger.value("adoption_rate", "2026Q3") == pytest.approx(112 / 120)
    assert vesper.ledger.value("seat_utilization", "2026Q3") == pytest.approx(1404 / (120 * 13))
    assert vesper.ledger.value("team_breadth", "2026Q3") == pytest.approx(13 / 14)
    assert vesper.ledger.value("sla_attainment", "2026Q3") == pytest.approx(1)


def test_hourly_rate_scales_dollars_not_hours(bundle, assumptions):
    baseline = build_qbr("marlow-health", "2026Q3", assumptions, bundle)
    richer = build_qbr(
        "marlow-health",
        "2026Q3",
        ValueAssumptions(
            hourly_rate_usd=assumptions.hourly_rate_usd * 2,
            minutes_saved_per_workflow=assumptions.minutes_saved_per_workflow,
            minutes_saved_per_deflected_ticket=assumptions.minutes_saved_per_deflected_ticket,
        ),
        bundle,
    )
    assert richer.ledger.value("hours_saved", "2026Q3") == pytest.approx(baseline.ledger.value("hours_saved", "2026Q3"))
    assert richer.ledger.value("value_delivered_usd", "2026Q3") == pytest.approx(
        baseline.ledger.value("value_delivered_usd", "2026Q3") * 2
    )
    assert richer.ledger.value("roi_multiple", "2026Q3") == pytest.approx(
        baseline.ledger.value("roi_multiple", "2026Q3") * 2
    )


def test_every_computed_metric_names_its_inputs(vesper):
    for record in vesper.ledger.records:
        if record.source != "computed" or not record.inputs:
            continue
        known = {item.metric_id for item in vesper.ledger.records}
        missing = [item for item in record.inputs if item not in known]
        assert missing == []


def test_health_labels_match_the_book(bundle, assumptions):
    expected = {
        "vesper-freight": "expanding",
        "pellucid-payments": "expanding",
        "marlow-health": "steady",
        "hartwell-manufacturing": "steady",
        "cinder-retail": "at_risk",
        "lowcountry-grocers": "at_risk",
    }
    for account_id, health in expected.items():
        package = build_qbr(account_id, "2026Q3", assumptions, bundle)
        assert package.health == health, account_id
        assert package.synthetic is True
