from app.compat import patch_forward_ref

patch_forward_ref()

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.report_store import ReportStore

client = TestClient(app)


@pytest.fixture(autouse=True)
def temp_report_store(tmp_path):
    store = ReportStore(path=str(tmp_path / "reports.json"))
    import app.main as main_module

    main_module.report_store = store
    yield store


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_scan_endpoint_returns_payload():
    response = client.post("/scan", json={"url": "https://royalmail-secure-track.top"})
    assert response.status_code == 200
    body = response.json()
    assert body["url"] == "https://royalmail-secure-track.top"
    assert body["verdict"] in {"caution", "danger"}


def test_report_submission_and_listing():
    payload = {
        "url": "https://phish.example/login",
        "description": "Suspicious login",
        "reporter_email": "tester@example.com",
        "tags": ["phishing"],
    }
    response = client.post("/reports", json=payload)
    assert response.status_code == 201
    report = response.json()
    assert report["status"] == "pending"

    list_response = client.get("/reports", params={"status": "pending"})
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


def test_moderation_and_trending_flow():
    payload = {
        "url": "https://bank-login.example",
        "description": "Fake banking portal",
        "tags": ["bank"],
    }
    report_response = client.post("/reports", json=payload)
    report_id = report_response.json()["id"]

    patch_resp = client.patch(
        f"/reports/{report_id}",
        json={"status": "approved", "moderator_notes": "Confirmed phishing"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "approved"

    trending_resp = client.get("/alerts/trending", params={"limit": 3})
    assert trending_resp.status_code == 200
    body = trending_resp.json()
    assert len(body) == 1
    assert body[0]["domain"] == "bank-login.example"


def test_scan_with_ai_features_returns_confidence():
    payload = {
        "url": "https://example-login.net",
        "features": {
            "mixed_content": True,
            "cross_origin_forms": 2,
            "http_forms": 1,
            "password_inputs": 1,
            "obfuscated_scripts": 1,
            "fullscreen_requests": False,
            "suspicious_inputs": 2,
        },
    }
    response = client.post("/scan", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["ai_confidence"] is not None
    assert body["verdict"] in {"caution", "danger"}
