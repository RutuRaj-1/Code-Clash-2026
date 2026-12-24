"""Lazy Firebase Admin SDK initialization and cached health probing."""

import os
import threading
import time
from dataclasses import dataclass
from typing import Any, Optional

import firebase_admin
from firebase_admin import credentials, firestore
from google.auth.credentials import AnonymousCredentials

from app.config import ConfigurationError, Settings


class _EmulatorCredentials(credentials.Base):
    """Anonymous credentials for isolated local Firestore Emulator usage."""

    def get_credential(self) -> AnonymousCredentials:
        return AnonymousCredentials()


class DatabaseUnavailableError(RuntimeError):
    """Raised when Firestore is unconfigured or unreachable."""


@dataclass(frozen=True)
class DatabaseHealthStatus:
    """Result of a Firestore configuration or live connectivity probe."""

    mode: str  # emulator | configured | connected | unavailable | unconfigured
    detail: Optional[str] = None


_LOCK = threading.Lock()
_APPS: dict[str, firebase_admin.App] = {}
_PROBE_CACHE: dict[str, tuple[float, DatabaseHealthStatus]] = {}
_PROBE_TTL_SECONDS = 30.0


def _build_app_key(settings: Settings) -> str:
    return (
        f"{settings.effective_project_id()}|"
        f"{settings.firestore_emulator_host.strip()}|"
        f"{settings.resolved_credentials_path() or ''}"
    )


def get_firestore_client(settings: Settings) -> Any:
    """Lazily initialize Firebase Admin SDK and return a Firestore client."""
    settings.validate_firebase_config()
    project_id = settings.effective_project_id()

    if not settings.is_emulator and not project_id:
        raise DatabaseUnavailableError("Firebase project is not configured.")

    app_key = _build_app_key(settings)
    with _LOCK:
        app = _APPS.get(app_key)
        if app is None:
            app_name = f"jansetu-{abs(hash(app_key))}"
            try:
                app = firebase_admin.get_app(app_name)
            except ValueError:
                options = {"projectId": project_id} if project_id else {}
                if settings.is_emulator:
                    # The Firestore SDK only honours the process variable; without this a
                    # host set via .env alone would be routed to the live endpoint.
                    os.environ["FIRESTORE_EMULATOR_HOST"] = (
                        settings.firestore_emulator_host.strip()
                    )
                    # Emulator mode uses anonymous credentials and never touches production.
                    app = firebase_admin.initialize_app(
                        credential=_EmulatorCredentials(),
                        options=options,
                        name=app_name,
                    )
                else:
                    # Prevent an empty FIRESTORE_EMULATOR_HOST="" env var from
                    # routing gRPC to 'dns:///' instead of firestore.googleapis.com.
                    if os.environ.get("FIRESTORE_EMULATOR_HOST", "").strip() == "":
                        os.environ.pop("FIRESTORE_EMULATOR_HOST", None)
                    creds_path = settings.resolved_credentials_path()
                    cred = (
                        credentials.Certificate(str(creds_path))
                        if creds_path is not None
                        else credentials.ApplicationDefault()
                    )
                    app = firebase_admin.initialize_app(
                        credential=cred, options=options, name=app_name
                    )
            _APPS[app_key] = app

    return firestore.client(app=app)


def probe_firestore_health(
    settings: Settings, *, probe: bool = False
) -> DatabaseHealthStatus:
    """Return honest Firestore status, optionally running a lightweight read probe."""
    try:
        settings.validate_firebase_config()
    except ConfigurationError as exc:
        return DatabaseHealthStatus(mode="unavailable", detail=str(exc))

    base_mode = (
        "emulator"
        if settings.is_emulator
        else ("configured" if settings.effective_project_id() else "unconfigured")
    )

    if not probe:
        return DatabaseHealthStatus(mode=base_mode)

    if base_mode == "unconfigured":
        return DatabaseHealthStatus(
            mode="unconfigured",
            detail="FIREBASE_PROJECT_ID and FIRESTORE_EMULATOR_HOST are unset.",
        )

    cache_key = _build_app_key(settings)
    now = time.monotonic()
    cached = _PROBE_CACHE.get(cache_key)
    if cached and (now - cached[0]) < _PROBE_TTL_SECONDS:
        return cached[1]

    try:
        client = get_firestore_client(settings)
        # Lightweight single-doc read on a non-reserved sentinel path to verify connectivity.
        client.collection("schemes").document("health_probe_sentinel").get()
        status = DatabaseHealthStatus(mode="connected")
    except Exception as exc:  # noqa: BLE001
        status = DatabaseHealthStatus(
            mode="unavailable",
            detail=f"Firestore probe failed: {type(exc).__name__}",
        )

    _PROBE_CACHE[cache_key] = (now, status)
    return status


def clear_firebase_state_for_tests() -> None:
    """Reset cached probe results and test apps."""
    with _LOCK:
        _PROBE_CACHE.clear()
        for app in list(_APPS.values()):
            try:
                firebase_admin.delete_app(app)
            except ValueError:
                pass
        _APPS.clear()
