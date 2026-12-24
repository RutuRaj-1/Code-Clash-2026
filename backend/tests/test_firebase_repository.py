"""Unit and emulator integration tests for Firebase repository, boundaries, and caching."""

import json
import os
from pathlib import Path
from typing import Generator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import ConfigurationError, Settings
from app.main import create_app
from app.repositories.boundary import (
    CATALOGUE_COLLECTIONS,
    CITIZEN_COLLECTIONS,
    AccessContext,
    AccessDeniedError,
)
from app.repositories.cache import BoundedCatalogueCache
from app.repositories.firebase_client import (
    DatabaseUnavailableError,
    clear_firebase_state_for_tests,
    get_firestore_client,
    probe_firestore_health,
)
from app.repositories.firestore_repo import FirestoreRepository


@pytest.fixture(autouse=True)
def _reset_firebase_cache() -> Generator[None, None, None]:
    clear_firebase_state_for_tests()
    yield
    clear_firebase_state_for_tests()


def test_legacy_srujan_project_id_is_rejected() -> None:
    settings = Settings(firebase_project_id="jansetu-ai-6bbcb")
    with pytest.raises(ConfigurationError, match="forbidden"):
        settings.validate_firebase_config()


def test_emulator_forbidden_in_production_mode() -> None:
    settings = Settings(
        app_env="production",
        firebase_project_id="codeclash-rvb-2026",
        firestore_emulator_host="127.0.0.1:8088",
    )
    with pytest.raises(ConfigurationError, match="APP_ENV=production"):
        settings.validate_firebase_config()


def test_missing_credentials_file_fails_closed(tmp_path: Path) -> None:
    missing = tmp_path / "missing-creds.json"
    settings = Settings(
        firebase_project_id="codeclash-rvb-2026",
        google_application_credentials=str(missing),
        firestore_emulator_host="",
    )
    with pytest.raises(ConfigurationError, match="does not exist"):
        settings.validate_firebase_config()


def test_mismatched_credentials_project_id_fails_closed(tmp_path: Path) -> None:
    creds_file = tmp_path / "wrong-project.json"
    creds_file.write_text(
        json.dumps({"type": "service_account", "project_id": "other-project"}),
        encoding="utf-8",
    )
    settings = Settings(
        firebase_project_id="codeclash-rvb-2026",
        google_application_credentials=str(creds_file),
        firestore_emulator_host="",
    )
    with pytest.raises(ConfigurationError, match="does not match"):
        settings.validate_firebase_config()


def test_unconfigured_firestore_raises_unavailable_and_probes_honestly() -> None:
    settings = Settings(firebase_project_id="", firestore_emulator_host="")
    with pytest.raises(DatabaseUnavailableError):
        get_firestore_client(settings)

    status_no_probe = probe_firestore_health(settings, probe=False)
    assert status_no_probe.mode == "unconfigured"

    status_with_probe = probe_firestore_health(settings, probe=True)
    assert status_with_probe.mode == "unconfigured"
    assert status_with_probe.detail is not None


def test_access_context_enforces_catalogue_and_citizen_boundaries() -> None:
    citizen_a = AccessContext(actor_role="citizen", session_id="sess_a")
    reviewer = AccessContext(actor_role="reviewer")

    # Citizen can read catalogue, cannot write/delete catalogue
    citizen_a.authorize("schemes", "read", document_id="sch_1")
    with pytest.raises(AccessDeniedError):
        citizen_a.authorize("schemes", "write", document_data={"id": "sch_1"})
    with pytest.raises(AccessDeniedError):
        citizen_a.authorize("services", "delete", document_id="svc_1")

    # Reviewer can write catalogue & audit_logs, cannot read private citizen sessions
    reviewer.authorize("schemes", "write", document_data={"id": "sch_1"})
    reviewer.authorize("audit_logs", "write", document_data={"event": "publish"})
    with pytest.raises(AccessDeniedError):
        reviewer.authorize("sessions", "read", document_id="sess_a")

    # Citizen cannot read or write another session's data
    citizen_a.authorize(
        "facts", "write", document_data={"session_id": "sess_a", "key": "age"}
    )
    with pytest.raises(AccessDeniedError):
        citizen_a.authorize(
            "facts", "read", document_data={"session_id": "sess_b", "key": "age"}
        )
    with pytest.raises(AccessDeniedError):
        citizen_a.authorize("sessions", "read", document_id="sess_b")


def test_bounded_catalogue_cache_refuses_citizen_collections_and_evicts_lru() -> None:
    cache = BoundedCatalogueCache(max_entries=2, ttl_seconds=60)

    for private_col in CITIZEN_COLLECTIONS:
        with pytest.raises(ValueError, match="Refusing to cache"):
            cache.set(private_col, "doc1", {"session_id": "s1"})
        with pytest.raises(ValueError, match="Refusing to cache"):
            cache.get(private_col, "doc1")

    assert "schemes" in CATALOGUE_COLLECTIONS
    cache.set("schemes", "s1", {"title": "Scheme 1"})
    cache.set("schemes", "s2", {"title": "Scheme 2"})
    assert cache.get("schemes", "s1") == {"title": "Scheme 1"}  # s1 now MRU

    # Adding s3 evicts s2 (LRU)
    cache.set("schemes", "s3", {"title": "Scheme 3"})
    assert cache.get("schemes", "s2") is None
    assert cache.get("schemes", "s1") == {"title": "Scheme 1"}
    assert cache.stats.evictions == 1

    cache.invalidate("schemes", "s1")
    assert cache.get("schemes", "s1") is None
    assert cache.stats.invalidations == 1


@pytest.mark.skipif(
    not os.environ.get("FIRESTORE_EMULATOR_HOST"),
    reason="Requires FIRESTORE_EMULATOR_HOST to run live emulator CRUD & rules checks",
)
def test_firestore_emulator_crud_cache_health_and_deny_rules() -> None:
    emulator_host = os.environ["FIRESTORE_EMULATOR_HOST"]
    project_id = os.environ.get("FIREBASE_PROJECT_ID", "demo-codeclash-2026")
    settings = Settings(
        firebase_project_id=project_id,
        firestore_emulator_host=emulator_host,
        catalogue_cache_ttl_seconds=60,
        catalogue_cache_max_entries=64,
    )
    repo = FirestoreRepository(settings=settings)
    reviewer = AccessContext(actor_role="reviewer")
    citizen_1 = AccessContext(actor_role="citizen", session_id="sess_emu_1")
    citizen_2 = AccessContext(actor_role="citizen", session_id="sess_emu_2")

    # 1. Public catalogue CRUD + bounded cache hit + invalidation (DRAFT hidden from citizen)
    repo.set_doc(
        "schemes",
        "sch_test_01",
        {"id": "sch_test_01", "sector": "education", "title": "Test Scholarship"},
        reviewer,
    )
    assert repo.get_doc("schemes", "sch_test_01", citizen_1) is None
    first_read = repo.get_doc("schemes", "sch_test_01", reviewer)
    assert first_read is not None and first_read["title"] == "Test Scholarship"

    admin = AccessContext(actor_role="admin")
    second_read = repo.get_doc("schemes", "sch_test_01", admin)
    assert second_read is not None and second_read["title"] == "Test Scholarship"
    assert repo.cache.stats.hits >= 1

    repo.delete_doc("schemes", "sch_test_01", reviewer)
    assert repo.get_doc("schemes", "sch_test_01", reviewer) is None

    # 2. Private citizen collection isolation (never cached, cross-session blocked)
    repo.set_doc(
        "sessions",
        "sess_emu_1",
        {"session_id": "sess_emu_1", "locale": "mr-IN"},
        citizen_1,
    )
    assert repo.get_doc("sessions", "sess_emu_1", citizen_1)["locale"] == "mr-IN"
    with pytest.raises(AccessDeniedError):
        repo.get_doc("sessions", "sess_emu_1", citizen_2)
    repo.delete_doc("sessions", "sess_emu_1", citizen_1)

    # 3. Health probe against emulator via FastAPI endpoint
    from app.config import get_settings

    get_settings.cache_clear()
    client = TestClient(create_app())
    resp = client.get("/api/v1/health?probe=true")
    assert resp.status_code == 200
    body = resp.json()
    assert body["database_mode"] == "connected", body

    # 4. Verify deny-by-default Firestore client rules (unauthenticated REST client -> 403)
    rules_probe = httpx.get(
        f"http://{emulator_host}/v1/projects/{project_id}/databases/(default)/documents/schemes/sch_test_01",
        timeout=5.0,
    )
    assert rules_probe.status_code == 403
