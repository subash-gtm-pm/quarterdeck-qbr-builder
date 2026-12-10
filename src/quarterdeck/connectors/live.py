"""Live HTTP adapters. One GET, no retry: a timeout should fail the deck, not stall the CSM.

The demo never constructs these. Tests pass an httpx.MockTransport.
"""

from __future__ import annotations

import httpx

from quarterdeck.connectors.mappers import (
    map_hubspot_company,
    map_native_usage,
    map_salesforce_account,
    map_salesforce_billing,
    map_zendesk_aggregate,
)
from quarterdeck.errors import ConnectorNotConfigured
from quarterdeck.models import Account, BillingQuarter, SupportQuarter, UsageQuarter


class _Http:
    def __init__(self, base_url: str, token: str, client: httpx.Client | None = None) -> None:
        if not base_url:
            raise ConnectorNotConfigured("Live connector base URL is empty.")
        self.base_url = base_url.rstrip("/")
        self.token = token
        self._client = client

    def get(self, path: str, params: dict | None = None) -> dict:
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        if self._client is not None:
            response = self._client.get(self.base_url + path, params=params, headers=headers)
        else:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(self.base_url + path, params=params, headers=headers)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise ConnectorNotConfigured("Live connector expected a JSON object.")
        return payload


class LiveUsageConnector:
    """GET {base}/v1/accounts/{id}/usage?quarter=2026Q3 — native usage JSON."""

    def __init__(self, base_url: str, token: str, client: httpx.Client | None = None) -> None:
        self.http = _Http(base_url, token, client)

    def fetch(self, account_id: str, quarter: str) -> UsageQuarter:
        payload = self.http.get(f"/v1/accounts/{account_id}/usage", params={"quarter": quarter})
        return map_native_usage(payload)


class LiveCrmConnector:
    """Native CRM JSON, or Salesforce / HubSpot payloads when provider is set."""

    def __init__(
        self,
        base_url: str,
        token: str,
        provider: str = "native",
        client: httpx.Client | None = None,
    ) -> None:
        self.http = _Http(base_url, token, client)
        self.provider = provider

    def fetch_account(self, account_id: str) -> Account:
        payload = self.http.get(f"/v1/accounts/{account_id}")
        if self.provider == "salesforce":
            return map_salesforce_account(payload)
        if self.provider == "hubspot":
            return map_hubspot_company(payload)
        return Account.model_validate(payload)

    def fetch_billing(self, account_id: str, quarter: str) -> BillingQuarter:
        payload = self.http.get(f"/v1/accounts/{account_id}/billing", params={"quarter": quarter})
        if self.provider == "salesforce":
            return map_salesforce_billing(payload)
        return BillingQuarter.model_validate(payload)

    def list_accounts(self) -> list[Account]:
        payload = self.http.get("/v1/accounts")
        rows = payload.get("accounts", [])
        if self.provider == "salesforce":
            return [map_salesforce_account(row) for row in rows]
        if self.provider == "hubspot":
            return [map_hubspot_company(row) for row in rows]
        return [Account.model_validate(row) for row in rows]


class LiveSupportConnector:
    """GET support JSON. provider is native or zendesk (aggregated metrics)."""

    def __init__(
        self,
        base_url: str,
        token: str,
        provider: str = "native",
        client: httpx.Client | None = None,
    ) -> None:
        self.http = _Http(base_url, token, client)
        self.provider = provider

    def fetch(self, account_id: str, quarter: str) -> SupportQuarter:
        payload = self.http.get(f"/v1/accounts/{account_id}/support", params={"quarter": quarter})
        if self.provider == "zendesk":
            return map_zendesk_aggregate(payload)
        return SupportQuarter.model_validate(payload)
