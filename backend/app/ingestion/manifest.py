"""Source manifest models and official domain allowlist definitions."""

from typing import FrozenSet, List, Literal, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, HttpUrl

DEFAULT_ALLOWED_DOMAINS: FrozenSet[str] = frozenset(
    {
        "gov.in",
        "nic.in",
        "india.gov.in",
        "myscheme.gov.in",
        "pib.gov.in",
        "maharashtra.gov.in",
        "mahadbt.maharashtra.gov.in",
        "aaplesarkar.mahaonline.gov.in",
        "scholarships.gov.in",
        "pmsuryaghar.gov.in",
        "pmedrive.heavyindustries.gov.in",
        "financialservices.gov.in",
        "wcd.gov.in",
        "rbi.org.in",
        "mudra.org.in",
        "jansamarth.in",
        "pmvidyalaxmi.co.in",
        "npstrust.org.in",
        "standupmitra.in",
        "mahadiscom.in",
        "mahaurja.com",
        "eeslindia.org",
    }
)


def is_url_allowlisted(
    url: str, allowed_domains: FrozenSet[str] = DEFAULT_ALLOWED_DOMAINS
) -> bool:
    """Return True only if URL uses http(s) and matches an allowlisted domain."""
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.lower().rstrip(".")
    for domain in allowed_domains:
        d = domain.lower().lstrip(".")
        if host == d or host.endswith(f".{d}"):
            return True
    return False


class SourceManifestEntry(BaseModel):
    """Single official source entry tracked for ingestion."""

    source_id: str = Field(..., min_length=3, max_length=120)
    entity_type: Literal["scheme", "service"]
    sector: Optional[str] = None
    service_category: Optional[
        Literal[
            "issuance",
            "renewal",
            "correction",
            "verification",
            "portal_registration",
            "certificate",
        ]
    ] = None
    authority: str = Field(..., min_length=2, max_length=200)
    official_url: HttpUrl
    source_type: Literal["portal", "gazette", "pib", "gr", "guidelines", "dataset"]
    jurisdiction_level: Literal["central", "state", "ut", "joint"] = "central"
    state_code: str = Field(default="ALL", min_length=2, max_length=10)
    rate_limit_seconds: float = Field(default=1.0, ge=0.0, le=30.0)
    is_synthetic: bool = False


class SourceManifest(BaseModel):
    """Collection of official source manifest entries."""

    version: str = Field(default="2.0.0")
    entries: List[SourceManifestEntry] = Field(default_factory=list)
