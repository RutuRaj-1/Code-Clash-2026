"""Smoke tests for the FastAPI foundation and taxonomy contract."""

from fastapi.testclient import TestClient

from app.main import create_app

client = TestClient(create_app())


def test_health_endpoint_returns_ok_and_architecture_capacity() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "JANSETU AI 2.0"
    assert payload["version"] == "2.0.0"
    assert payload["database_mode"] in {"emulator", "configured", "unconfigured"}

    arch = payload["architecture"]
    assert arch["target_schemes"] == 350
    assert arch["target_sectors"] == 7
    assert arch["target_services"] == 100
    assert len(arch["sectors"]) == 7
    assert sum(sector["target_scheme_count"] for sector in arch["sectors"]) == 350
    assert "en-IN" in arch["supported_locales"]
    assert "hi-IN" in arch["supported_locales"]
    assert "mr-IN" in arch["supported_locales"]


def test_health_endpoint_sets_security_headers_and_cors() -> None:
    response = client.get(
        "/api/v1/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
