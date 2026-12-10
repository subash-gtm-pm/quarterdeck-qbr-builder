"""Typed records shared by connectors, the ledger, and the deck.

A MetricRecord is the only object allowed to become a number on a slide.
The id is `{account}:{period}:{name}` so a formula can point at its inputs.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

Health = Literal["expanding", "steady", "at_risk"]
Severity = Literal["high", "medium", "low", "info"]
Segment = Literal["smb", "mid_market", "enterprise"]


class ValueAssumptions(BaseModel):
    """CSM-editable drivers. They are stamped into the ledger as assumptions."""

    hourly_rate_usd: float = Field(default=92.0, gt=0, le=1000)
    minutes_saved_per_workflow: float = Field(default=18.0, ge=0, le=240)
    minutes_saved_per_deflected_ticket: float = Field(default=22.0, ge=0, le=240)


class Account(BaseModel):
    account_id: str
    name: str
    monogram: str
    segment: Segment
    industry: str
    region: str
    csm_name: str
    csm_email: str
    buyer_role: str
    contract_start: date
    renewal_date: date
    accent: str | None = None
    synthetic: bool = True


class UsageQuarter(BaseModel):
    licensed_seats: int = Field(gt=0)
    active_users: int = Field(ge=0)
    weekly_active_user_weeks: int = Field(ge=0)
    provisioned_teams: int = Field(gt=0)
    active_teams: int = Field(ge=0)
    workflows_completed: int = Field(ge=0)
    deflected_tickets: int = Field(ge=0)
    floorboard_active_users: int = Field(ge=0)
    gauge_active_users: int = Field(ge=0)


class SupportQuarter(BaseModel):
    tickets_opened: int = Field(ge=0)
    tickets_closed: int = Field(ge=0)
    sla_met_count: int = Field(ge=0)
    sla_eligible: int = Field(gt=0)
    p1_incidents: int = Field(ge=0)
    csat_sum: float = Field(ge=0)
    csat_responses: int = Field(ge=0)
    median_first_response_hours: float = Field(ge=0)
    median_resolution_hours: float = Field(ge=0)


class BillingQuarter(BaseModel):
    arr_usd: float = Field(gt=0)
    expansion_pipeline_usd: float = Field(ge=0)
    discount_pct: float = Field(ge=0, le=1)
    billing_status: Literal["current", "past_due"]


class QuarterInfo(BaseModel):
    key: str
    start: date
    end: date
    prior: str | None
    label: str
    short_label: str
    prepared_on: date


class MetricRecord(BaseModel):
    """One number that is allowed to appear on a slide."""

    metric_id: str
    account_id: str
    name: str
    period: str
    value: float
    unit: str
    source: str
    formula: str | None = None
    inputs: list[str] = Field(default_factory=list)
    synthetic: bool = True


class MetricLedger(BaseModel):
    records: list[MetricRecord] = Field(default_factory=list)

    def add(self, record: MetricRecord) -> MetricRecord:
        if self.maybe(record.name, record.period) is not None:
            raise ValueError(f"Duplicate metric {record.name}@{record.period}")
        self.records.append(record)
        return record

    def maybe(self, name: str, period: str) -> MetricRecord | None:
        for record in self.records:
            if record.name == name and record.period == period:
                return record
        return None

    def get(self, name: str, period: str) -> MetricRecord:
        found = self.maybe(name, period)
        if found is None:
            raise KeyError(f"Missing metric {name}@{period}")
        return found

    def value(self, name: str, period: str) -> float:
        return self.get(name, period).value

    def names(self) -> set[str]:
        return {record.name for record in self.records}


class Insight(BaseModel):
    insight_id: str
    kind: Literal["win", "risk", "opportunity", "recommendation"]
    severity: Severity
    title: str
    statement: str
    evidence: list[str] = Field(default_factory=list)


class Narrative(BaseModel):
    executive_bullets: list[str]
    wins: list[str]
    risks: list[str]
    opportunities: list[str]
    recommendations: list[str]
    adoption_notes: list[str]
    value_notes: list[str]
    support_notes: list[str]
    benchmark_notes: list[str]

    def prose(self) -> str:
        chunks = [
            *self.executive_bullets,
            *self.wins,
            *self.risks,
            *self.opportunities,
            *self.recommendations,
            *self.adoption_notes,
            *self.value_notes,
            *self.support_notes,
            *self.benchmark_notes,
        ]
        return "\n".join(chunks)


class QbrPackage(BaseModel):
    account: Account
    quarter: str
    quarter_label: str
    prior_quarter: str | None
    prepared_on: date
    history: list[str]
    assumptions: ValueAssumptions
    ledger: MetricLedger
    health: Health
    health_score: int
    segment_label: str
    cohort_n: int
    insights: list[Insight]
    narrative: Narrative
    narrative_mode: str = "template"
    synthetic: bool = True

    def fmt_record(self, name: str, period: str | None = None) -> MetricRecord:
        return self.ledger.get(name, period or self.quarter)
