"""Load the hand-authored synthetic book.

These JSON files are the data. Nothing here is sampled or simulated at runtime.
The loader rejects a file that is not marked synthetic, and it rejects counts
that exceed capacity, because the ROI formulas divide by seats and eligible tickets.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from quarterdeck.connectors.mappers import BenchmarkCurve, BenchmarkSource
from quarterdeck.errors import DataQualityError, UnknownAccountError, UnknownQuarterError
from quarterdeck.models import (
    Account,
    BillingQuarter,
    QuarterInfo,
    SupportQuarter,
    UsageQuarter,
)


def _load(path: Path) -> dict:
    if not path.is_file():
        raise DataQualityError(f"Missing fixture file: {path}")
    with path.open(encoding="utf-8") as handle:
        payload = json.load(handle)
    if not payload.get("synthetic", False) and path.name != "manifest.json":
        raise DataQualityError(f"{path.name} must set synthetic=true")
    return payload


class FixtureBook(BenchmarkSource):
    """Synthetic book. Every connector method reads a labelled fixture."""

    def __init__(self, root: Path) -> None:
        self.root = root
        manifest = _load(root / "manifest.json")
        if not manifest.get("synthetic"):
            raise DataQualityError("manifest.json must set synthetic=true")
        self.disclaimer = str(manifest["disclaimer"])
        self.vendor_name = str(manifest["vendor_name"])
        self.platform_name = str(manifest["platform_name"])
        self.weeks_in_quarter = int(manifest["weeks_in_quarter"])
        self.default_quarter = str(manifest["default_quarter"])
        self.quarters: dict[str, QuarterInfo] = {}
        for key, raw in manifest["quarters"].items():
            self.quarters[key] = QuarterInfo(
                key=key,
                start=date.fromisoformat(raw["start"]),
                end=date.fromisoformat(raw["end"]),
                prior=raw["prior"],
                label=raw["label"],
                short_label=raw["short_label"],
                prepared_on=date.fromisoformat(raw["prepared_on"]),
            )
        accounts_payload = _load(root / "accounts.json")
        self._accounts = {item["account_id"]: Account.model_validate(item) for item in accounts_payload["accounts"]}
        self._usage = _load(root / "usage.json")["accounts"]
        self._support = _load(root / "support.json")["accounts"]
        self._billing = _load(root / "billing.json")["accounts"]
        bench = _load(root / "benchmarks.json")
        self._knots = [int(item) for item in bench["knots"]]
        self._segments = bench["segments"]
        self._validate()

    @classmethod
    def load(cls, root: Path) -> FixtureBook:
        return cls(root)

    def _validate(self) -> None:
        for account_id in self._accounts:
            for source_name, blob in (
                ("usage", self._usage),
                ("support", self._support),
                ("billing", self._billing),
            ):
                if account_id not in blob:
                    raise DataQualityError(f"{source_name} fixture missing {account_id}")
                for quarter in self.quarters:
                    if quarter not in blob[account_id]:
                        raise DataQualityError(f"{source_name} fixture missing {account_id} {quarter}")
            for quarter in self.quarters:
                usage = self.fetch(account_id, quarter)
                support = self.fetch_support(account_id, quarter)
                self._check_usage(account_id, quarter, usage)
                self._check_support(account_id, quarter, support)

    def _check_usage(self, account_id: str, quarter: str, usage: UsageQuarter) -> None:
        where = f"{account_id} {quarter}"
        if usage.active_users > usage.licensed_seats:
            raise DataQualityError(f"{where}: active users exceed licensed seats")
        if usage.active_teams > usage.provisioned_teams:
            raise DataQualityError(f"{where}: active teams exceed provisioned teams")
        cap = usage.licensed_seats * self.weeks_in_quarter
        if usage.weekly_active_user_weeks > cap:
            raise DataQualityError(f"{where}: seat-weeks exceed licensed capacity")
        if usage.floorboard_active_users > usage.licensed_seats:
            raise DataQualityError(f"{where}: Floorboard users exceed seats")
        if usage.gauge_active_users > usage.licensed_seats:
            raise DataQualityError(f"{where}: Gauge users exceed seats")

    def _check_support(self, account_id: str, quarter: str, support: SupportQuarter) -> None:
        where = f"{account_id} {quarter}"
        if support.sla_met_count > support.sla_eligible:
            raise DataQualityError(f"{where}: SLA met count exceeds eligible tickets")
        if support.p1_incidents > support.tickets_opened:
            raise DataQualityError(f"{where}: P1 incidents exceed opened tickets")
        if support.csat_responses and support.csat_sum / support.csat_responses > 5:
            raise DataQualityError(f"{where}: CSAT average is above 5")

    def list_accounts(self) -> list[Account]:
        return list(self._accounts.values())

    def fetch_account(self, account_id: str) -> Account:
        try:
            return self._accounts[account_id]
        except KeyError as exc:
            raise UnknownAccountError(account_id) from exc

    def quarter(self, key: str) -> QuarterInfo:
        try:
            return self.quarters[key]
        except KeyError as exc:
            raise UnknownQuarterError(key) from exc

    def history_through(self, quarter: str) -> list[str]:
        self.quarter(quarter)
        ordered = list(self.quarters)
        if quarter not in ordered:
            raise UnknownQuarterError(quarter)
        return ordered[: ordered.index(quarter) + 1]

    def fetch(self, account_id: str, quarter: str) -> UsageQuarter:
        self.fetch_account(account_id)
        self.quarter(quarter)
        try:
            raw = self._usage[account_id][quarter]
        except KeyError as exc:
            raise DataQualityError(f"No usage for {account_id} {quarter}") from exc
        return UsageQuarter.model_validate(raw)

    def fetch_support(self, account_id: str, quarter: str) -> SupportQuarter:
        self.fetch_account(account_id)
        self.quarter(quarter)
        try:
            raw = self._support[account_id][quarter]
        except KeyError as exc:
            raise DataQualityError(f"No support for {account_id} {quarter}") from exc
        return SupportQuarter.model_validate(raw)

    def fetch_billing(self, account_id: str, quarter: str) -> BillingQuarter:
        self.fetch_account(account_id)
        self.quarter(quarter)
        try:
            raw = self._billing[account_id][quarter]
        except KeyError as exc:
            raise DataQualityError(f"No billing for {account_id} {quarter}") from exc
        return BillingQuarter.model_validate(raw)

    def curve(self, segment: str, metric: str) -> BenchmarkCurve:
        try:
            segment_blob = self._segments[segment]
            raw = segment_blob["metrics"][metric]
        except KeyError as exc:
            raise DataQualityError(f"No benchmark for {segment} {metric}") from exc
        values = {knot: float(raw[f"p{knot}"]) for knot in self._knots}
        return BenchmarkCurve(segment=segment, metric=metric, knots=values)

    def cohort_n(self, segment: str) -> int:
        try:
            return int(self._segments[segment]["cohort_n"])
        except KeyError as exc:
            raise DataQualityError(f"No cohort size for {segment}") from exc

    def segment_label(self, segment: str) -> str:
        try:
            return str(self._segments[segment]["label"])
        except KeyError as exc:
            raise DataQualityError(f"No segment label for {segment}") from exc
