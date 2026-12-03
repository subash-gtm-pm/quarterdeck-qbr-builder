from __future__ import annotations

import httpx
import pytest

from quarterdeck.connectors.live import LiveCrmConnector, LiveUsageConnector
from quarterdeck.connectors.mappers import (
    map_hubspot_company,
    map_salesforce_account,
    map_salesforce_billing,
    map_zendesk_aggregate,
)
from quarterdeck.errors import UnknownAccountError


def test_fixture_book_rejects_unknown_account(bundle):
    with pytest.raises(UnknownAccountError):
        bundle.crm.fetch_account("real-customer")


def test_salesforce_and_hubspot_mappers():
    account = map_salesforce_account(
        {
            "Quarterdeck_Account_Key__c": "vesper-freight",
            "Name": "Vesper Freight",
            "Monogram__c": "VF",
            "Segment__c": "Mid-Market",
            "Industry": "Logistics",
            "Region__c": "Midwest",
            "Owner": {"Name": "Priya Raman", "Email": "priya.raman@bramble.example"},
            "Economic_Buyer_Role__c": "VP Operations",
            "Contract_Start__c": "2024-04-01",
            "Renewal_Date__c": "2027-03-31",
            "Synthetic__c": True,
        }
    )
    assert account.segment == "mid_market"
    assert account.synthetic is True
    billing = map_salesforce_billing(
        {"ARR__c": 186000, "Expansion_Pipeline__c": 48000, "Discount_Pct__c": 0.05, "Billing_Status__c": "Current"}
    )
    assert billing.arr_usd == 186000
    company = map_hubspot_company(
        {
            "properties": {
                "quarterdeck_account_key": "hartwell-manufacturing",
                "name": "Hartwell Manufacturing",
                "monogram": "HM",
                "segment": "enterprise",
                "industry": "Manufacturing",
                "region": "Great Lakes",
                "csm_name": "Megan Cho",
                "csm_email": "megan.cho@bramble.example",
                "economic_buyer_role": "VP Manufacturing",
                "contract_start": "2024-11-01",
                "renewal_date": "2027-04-30",
                "synthetic": "true",
            }
        }
    )
    assert company.account_id == "hartwell-manufacturing"


def test_zendesk_aggregate_mapper():
    quarter = map_zendesk_aggregate(
        {
            "tickets_opened": 18,
            "tickets_solved": 18,
            "sla_met": 18,
            "sla_measured": 18,
            "priority_urgent": 0,
            "satisfaction_score_sum": 84.6,
            "satisfaction_responses": 18,
            "reply_time_median_hours": 1.2,
            "full_resolution_median_hours": 5.5,
        }
    )
    assert quarter.p1_incidents == 0
    assert quarter.tickets_closed == 18


def test_live_usage_connector_parses_native_json():
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/accounts/vesper-freight/usage"
        assert request.url.params["quarter"] == "2026Q3"
        return httpx.Response(
            200,
            json={
                "licensed_seats": 120,
                "active_users": 112,
                "weekly_active_user_weeks": 1404,
                "provisioned_teams": 14,
                "active_teams": 13,
                "workflows_completed": 4280,
                "deflected_tickets": 310,
                "floorboard_active_users": 104,
                "gauge_active_users": 96,
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    connector = LiveUsageConnector("https://usage.example", "token", client=client)
    usage = connector.fetch("vesper-freight", "2026Q3")
    assert usage.active_users == 112


def test_live_crm_salesforce_provider_uses_the_mapper():
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/billing"):
            return httpx.Response(
                200,
                json={
                    "ARR__c": 132000,
                    "Expansion_Pipeline__c": 0,
                    "Discount_Pct__c": 0,
                    "Billing_Status__c": "Current",
                },
            )
        return httpx.Response(
            200,
            json={
                "Quarterdeck_Account_Key__c": "marlow-health",
                "Name": "Marlow Health",
                "Monogram__c": "MH",
                "Segment__c": "Mid-Market",
                "Industry": "Healthcare",
                "Region__c": "Northeast",
                "Owner": {"Name": "Andre Blake", "Email": "andre.blake@bramble.example"},
                "Economic_Buyer_Role__c": "Director of Clinical Operations",
                "Contract_Start__c": "2025-01-15",
                "Renewal_Date__c": "2027-07-15",
                "Synthetic__c": True,
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    connector = LiveCrmConnector("https://crm.example", "token", provider="salesforce", client=client)
    account = connector.fetch_account("marlow-health")
    billing = connector.fetch_billing("marlow-health", "2026Q3")
    assert account.name == "Marlow Health"
    assert billing.arr_usd == 132000
