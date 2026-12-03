from __future__ import annotations

import pytest

from quarterdeck.config import Settings
from quarterdeck.connectors.bundle import load_bundle
from quarterdeck.models import ValueAssumptions
from quarterdeck.roi.engine import build_qbr


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings()


@pytest.fixture(scope="session")
def bundle(settings: Settings):
    return load_bundle(settings)


@pytest.fixture
def assumptions() -> ValueAssumptions:
    return ValueAssumptions(
        hourly_rate_usd=92,
        minutes_saved_per_workflow=18,
        minutes_saved_per_deflected_ticket=22,
    )


@pytest.fixture(scope="session")
def vesper(bundle):
    return build_qbr(
        "vesper-freight",
        "2026Q3",
        ValueAssumptions(
            hourly_rate_usd=92,
            minutes_saved_per_workflow=18,
            minutes_saved_per_deflected_ticket=22,
        ),
        bundle,
    )
