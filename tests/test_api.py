from __future__ import annotations

from fastapi.testclient import TestClient

from quarterdeck.api.app import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["synthetic_fixtures"] is True


def test_accounts_are_labelled_synthetic():
    response = client.get("/v1/accounts")
    assert response.status_code == 200
    body = response.json()
    assert body["synthetic"] is True
    assert len(body["accounts"]) == 6


def test_unknown_account_is_404():
    response = client.get("/v1/accounts/not-a-customer/preview")
    assert response.status_code == 404


def test_zero_hourly_rate_is_rejected():
    response = client.post(
        "/v1/qbr/generate",
        json={"account_id": "vesper-freight", "hourly_rate_usd": 0},
    )
    assert response.status_code == 422


def test_generate_and_download_pptx():
    response = client.post(
        "/v1/qbr/generate",
        json={"account_id": "cinder-retail", "quarter": "2026Q3", "hourly_rate_usd": 92},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["synthetic"] is True
    assert body["summary"]["health"] == "at_risk"
    assert body["slide_count"] == 9
    assert body["layout_issues"] == []
    pptx = client.get(body["downloads"]["pptx"])
    assert pptx.status_code == 200
    assert pptx.content[:2] == b"PK"
    html = client.get(body["downloads"]["html"])
    assert html.status_code == 200
    assert b"Synthetic fixture" in html.content


def test_preview_changes_when_the_rate_changes():
    low = client.get(
        "/v1/accounts/hartwell-manufacturing/preview",
        params={"hourly_rate_usd": 50},
    )
    high = client.get(
        "/v1/accounts/hartwell-manufacturing/preview",
        params={"hourly_rate_usd": 100},
    )
    assert low.status_code == 200
    assert high.json()["summary"]["roi_multiple"] == pytest_approx(low.json()["summary"]["roi_multiple"] * 2)


def pytest_approx(value):
    import pytest

    return pytest.approx(value)
