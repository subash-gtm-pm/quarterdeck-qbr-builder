"""Choose fixture or live connectors. Benchmarks stay on the synthetic curves either way."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from quarterdeck.config import Settings
from quarterdeck.connectors.fixtures import FixtureBook
from quarterdeck.connectors.live import LiveCrmConnector, LiveSupportConnector, LiveUsageConnector
from quarterdeck.connectors.mappers import BenchmarkSource
from quarterdeck.models import Account, BillingQuarter, QuarterInfo, SupportQuarter, UsageQuarter


class _FixtureUsage:
    def __init__(self, book: FixtureBook) -> None:
        self.book = book

    def fetch(self, account_id: str, quarter: str) -> UsageQuarter:
        return self.book.fetch(account_id, quarter)


class _FixtureSupport:
    def __init__(self, book: FixtureBook) -> None:
        self.book = book

    def fetch(self, account_id: str, quarter: str) -> SupportQuarter:
        return self.book.fetch_support(account_id, quarter)


class UsageConnector(Protocol):
    def fetch(self, account_id: str, quarter: str) -> UsageQuarter: ...


class CrmConnector(Protocol):
    def fetch_account(self, account_id: str) -> Account: ...

    def fetch_billing(self, account_id: str, quarter: str) -> BillingQuarter: ...

    def list_accounts(self) -> list[Account]: ...


class SupportConnector(Protocol):
    def fetch(self, account_id: str, quarter: str) -> SupportQuarter: ...


@dataclass
class ConnectorBundle:
    book: FixtureBook
    usage: UsageConnector
    crm: CrmConnector
    support: SupportConnector
    benchmarks: BenchmarkSource
    usage_mode: str
    crm_mode: str
    support_mode: str

    def quarter(self, key: str) -> QuarterInfo:
        return self.book.quarter(key)

    def history_through(self, quarter: str) -> list[str]:
        return self.book.history_through(quarter)


def load_bundle(settings: Settings) -> ConnectorBundle:
    book = FixtureBook.load(settings.fixture_dir())
    if settings.usage_api_base_url:
        usage: UsageConnector = LiveUsageConnector(settings.usage_api_base_url, settings.usage_api_token)
        usage_mode = "live"
    else:
        usage = _FixtureUsage(book)
        usage_mode = "fixture"
    if settings.crm_api_base_url:
        crm: CrmConnector = LiveCrmConnector(
            settings.crm_api_base_url,
            settings.crm_api_token,
            provider=settings.crm_provider,
        )
        crm_mode = "live"
    else:
        crm = book
        crm_mode = "fixture"
    if settings.support_api_base_url:
        support: SupportConnector = LiveSupportConnector(settings.support_api_base_url, settings.support_api_token)
        support_mode = "live"
    else:
        support = _FixtureSupport(book)
        support_mode = "fixture"
    return ConnectorBundle(
        book=book,
        usage=usage,
        crm=crm,
        support=support,
        benchmarks=book,
        usage_mode=usage_mode,
        crm_mode=crm_mode,
        support_mode=support_mode,
    )
