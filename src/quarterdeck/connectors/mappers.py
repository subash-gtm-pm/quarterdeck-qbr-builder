"""Pure maps from Salesforce, HubSpot, and a Zendesk-style aggregate into native records.

The demo does not call those APIs. Tests pass sample payloads through these functions
so a live sync job has a checked field mapping.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

from quarterdeck.models import Account, BillingQuarter, SupportQuarter, UsageQuarter


@dataclass(frozen=True)
class BenchmarkCurve:
    segment: str
    metric: str
    knots: dict[int, float]


class BenchmarkSource(Protocol):
    def curve(self, segment: str, metric: str) -> BenchmarkCurve: ...

    def cohort_n(self, segment: str) -> int: ...

    def segment_label(self, segment: str) -> str: ...


_SEGMENT = {
    "smb": "smb",
    "mid-market": "mid_market",
    "mid_market": "mid_market",
    "enterprise": "enterprise",
}


def _segment(value: str) -> str:
    key = value.strip().lower().replace(" ", "_")
    if key not in _SEGMENT and value.strip().lower() not in _SEGMENT:
        raise ValueError(f"Unknown segment '{value}'")
    return _SEGMENT.get(value.strip().lower(), _SEGMENT.get(key, key))


def map_salesforce_account(payload: dict) -> Account:
    """Map a simplified Salesforce Account export into the native account."""
    owner = payload.get("Owner") or {}
    return Account(
        account_id=str(payload["Quarterdeck_Account_Key__c"]),
        name=str(payload["Name"]),
        monogram=str(payload["Monogram__c"]),
        segment=_segment(str(payload["Segment__c"])),  # type: ignore[arg-type]
        industry=str(payload["Industry"]),
        region=str(payload.get("Region__c") or "Unspecified"),
        csm_name=str(owner.get("Name") or payload["CSM_Name__c"]),
        csm_email=str(owner.get("Email") or payload["CSM_Email__c"]),
        buyer_role=str(payload["Economic_Buyer_Role__c"]),
        contract_start=date.fromisoformat(payload["Contract_Start__c"]),
        renewal_date=date.fromisoformat(payload["Renewal_Date__c"]),
        accent=payload.get("Brand_Accent__c") or None,
        synthetic=bool(payload.get("Synthetic__c", True)),
    )


def map_salesforce_billing(payload: dict) -> BillingQuarter:
    return BillingQuarter(
        arr_usd=float(payload["ARR__c"]),
        expansion_pipeline_usd=float(payload.get("Expansion_Pipeline__c") or 0),
        discount_pct=float(payload.get("Discount_Pct__c") or 0),
        billing_status="past_due" if payload.get("Billing_Status__c") == "Past Due" else "current",
    )


def map_hubspot_company(payload: dict) -> Account:
    """Map a HubSpot company properties object into the native account."""
    props = payload["properties"]
    return Account(
        account_id=str(props["quarterdeck_account_key"]),
        name=str(props["name"]),
        monogram=str(props["monogram"]),
        segment=_segment(str(props["segment"])),  # type: ignore[arg-type]
        industry=str(props["industry"]),
        region=str(props.get("region") or "Unspecified"),
        csm_name=str(props["csm_name"]),
        csm_email=str(props["csm_email"]),
        buyer_role=str(props["economic_buyer_role"]),
        contract_start=date.fromisoformat(props["contract_start"]),
        renewal_date=date.fromisoformat(props["renewal_date"]),
        accent=props.get("brand_accent") or None,
        synthetic=str(props.get("synthetic", "true")).lower() == "true",
    )


def map_zendesk_aggregate(payload: dict) -> SupportQuarter:
    """Map a pre-aggregated Zendesk-style metrics object into a support quarter.

    Zendesk's ticket API is event-level. A sync job rolls tickets up first.
    This mapper accepts that rollup, using Zendesk metric names.
    """
    return SupportQuarter(
        tickets_opened=int(payload["tickets_opened"]),
        tickets_closed=int(payload["tickets_solved"]),
        sla_met_count=int(payload["sla_met"]),
        sla_eligible=int(payload["sla_measured"]),
        p1_incidents=int(payload["priority_urgent"]),
        csat_sum=float(payload["satisfaction_score_sum"]),
        csat_responses=int(payload["satisfaction_responses"]),
        median_first_response_hours=float(payload["reply_time_median_hours"]),
        median_resolution_hours=float(payload["full_resolution_median_hours"]),
    )


def map_native_usage(payload: dict) -> UsageQuarter:
    return UsageQuarter.model_validate(payload)
