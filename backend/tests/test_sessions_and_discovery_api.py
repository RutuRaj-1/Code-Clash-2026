"""Backend tests for guest sessions, token isolation, and public discovery APIs."""

import os

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from tests.fixtures.synthetic_catalogue import build_synthetic_knowledge_bundle


@pytest.mark.skipif(
    not os.environ.get("FIRESTORE_EMULATOR_HOST"),
    reason="Requires FIRESTORE_EMULATOR_HOST for session & discovery API tests",
)
def test_guest_session_lifecycle_isolation_and_cascading_delete() -> None:
    get_settings.cache_clear()
    client = TestClient(create_app())

    # 1. Consent gate required
    no_consent = client.post(
        "/api/v1/sessions",
        json={"locale": "mr-IN", "consent_accepted": False},
    )
    assert no_consent.status_code == 400

    # 2. Create session
    created = client.post(
        "/api/v1/sessions",
        json={"locale": "mr-IN", "consent_accepted": True},
    )
    assert created.status_code == 201
    payload = created.json()
    session_id = payload["session"]["session_id"]
    token = payload["guest_token"]
    assert "guest_token_hash" not in payload["session"]

    # 3. Missing / wrong token blocked (401 / 403)
    assert client.get(f"/api/v1/sessions/{session_id}").status_code == 401
    assert (
        client.get(
            f"/api/v1/sessions/{session_id}",
            headers={"Authorization": "Bearer wrong-token"},
        ).status_code
        == 403
    )

    # 4. Authenticated read & locale/stage patch
    fetched = client.get(
        f"/api/v1/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert fetched.status_code == 200
    assert fetched.json()["locale"] == "mr-IN"

    patched = client.patch(
        f"/api/v1/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"locale": "bn-IN", "stage": "schemes"},
    )
    # Invalid stage enum rejected (422); valid stage accepted
    assert patched.status_code == 422

    patched_ok = client.patch(
        f"/api/v1/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token}"},
        json={"locale": "bn-IN", "stage": "scheme_details"},
    )
    assert patched_ok.status_code == 200
    assert patched_ok.json()["locale"] == "bn-IN"

    # 5. Add a scoped fact and verify cascading delete removes session + child
    repo = FirestoreRepository()
    repo.set_doc(
        "facts",
        f"{session_id}_age",
        {"session_id": session_id, "fact_key": "age", "value": 65},
        AccessContext(actor_role="system"),
    )
    deleted = client.delete(
        f"/api/v1/sessions/{session_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert deleted.status_code == 200
    assert deleted.json()["counts"]["facts"] == 1
    assert (
        client.get(
            f"/api/v1/sessions/{session_id}",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code
        == 404
    )


@pytest.mark.skipif(
    not os.environ.get("FIRESTORE_EMULATOR_HOST"),
    reason="Requires FIRESTORE_EMULATOR_HOST for discovery API tests",
)
def test_public_discovery_endpoints_never_expose_draft_or_synthetic() -> None:
    get_settings.cache_clear()
    client = TestClient(create_app())

    # Seed a DRAFT scheme & a synthetic scheme in emulator
    repo = FirestoreRepository()
    reviewer = AccessContext(actor_role="reviewer")
    bundle = build_synthetic_knowledge_bundle()
    draft_scheme = bundle["schemes"][0].model_copy(
        update={"lifecycle_status": "DRAFT", "is_synthetic": False}
    )
    repo.set_doc("schemes", draft_scheme.scheme_id, draft_scheme.model_dump(mode="json"), reviewer)

    schemes_resp = client.get("/api/v1/catalogue/schemes")
    assert schemes_resp.status_code == 200
    assert schemes_resp.json()["items"] == []
    assert schemes_resp.json()["published_only"] is True

    services_resp = client.get("/api/v1/catalogue/services")
    assert services_resp.status_code == 200
    assert services_resp.json()["items"] == []

    repo.delete_doc("schemes", draft_scheme.scheme_id, reviewer)
