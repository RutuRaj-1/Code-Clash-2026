"""Fail-closed rules for what a citizen may retrieve from the catalogue."""

from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional

PUBLISHED_STATUSES = ("REVIEWED_DISCOVERY", "WORKFLOW_READY")

# Identity, classification and provenance: safe without per-field evidence.
_STRUCTURAL_FIELDS = frozenset(
    {
        "id",
        "scheme_id",
        "service_id",
        "canonical_slug",
        "sector",
        "service_category",
        "lifecycle_status",
        "active_version_id",
        "active_version_number",
        "decision_id",
        "review_hash",
        "source_version_ids",
        "source_ids",
        "last_reviewed_at",
        "published_at",
        "visible_until",
        "verified_fields",
        "is_synthetic",
    }
)
# Fields whose meaning depends on evidence recorded against a sibling field.
_EVIDENCE_ALIASES = {"deadline_date": "deadline_status"}


def as_utc(value: datetime) -> datetime:
    """Treat naive datetimes as UTC so comparisons never raise."""
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def is_publicly_visible(
    record: Mapping[str, Any],
    now: Optional[datetime] = None,
    *,
    allow_synthetic: bool = False,
) -> bool:
    """True only for reviewed, versioned, unexpired records. Missing data hides."""
    if record.get("lifecycle_status") not in PUBLISHED_STATUSES:
        return False
    synthetic = record.get("is_synthetic")
    if synthetic is not False and not (allow_synthetic and synthetic is True):
        return False
    if not (
        record.get("active_version_id")
        and record.get("decision_id")
        and record.get("review_hash")
    ):
        return False
    visible_until = record.get("visible_until")
    if not isinstance(visible_until, datetime):
        return False
    return as_utc(visible_until) > (now or datetime.now(timezone.utc))


def to_public_view(record: Mapping[str, Any]) -> Dict[str, Any]:
    """Drop internal metadata and every field without reviewer-approved evidence."""
    verified = set(record.get("verified_fields") or ())
    return {
        key: value
        for key, value in record.items()
        if key in _STRUCTURAL_FIELDS or _EVIDENCE_ALIASES.get(key, key) in verified
    }
