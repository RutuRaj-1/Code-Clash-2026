"""Pydantic v2 schemas for Schemes, GovernmentServices, Sources, and Versions."""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl, model_validator

from app.domain.taxonomy import SECTORS, SUPPORTED_LOCALES

VALID_SECTOR_IDS = frozenset(sector.id for sector in SECTORS)
VALID_LOCALE_CODES = frozenset(SUPPORTED_LOCALES)


class LifecycleStatus(str, Enum):
    """Publication lifecycle states for schemes, services, and versions."""

    DRAFT = "DRAFT"
    REVIEWED_DISCOVERY = "REVIEWED_DISCOVERY"
    WORKFLOW_READY = "WORKFLOW_READY"
    STALE = "STALE"
    ARCHIVED = "ARCHIVED"


class TranslationStatus(str, Enum):
    VERIFIED = "verified"
    MACHINE_TRANSLATED = "machine_translated"
    PENDING = "pending"


class LocalizedText(BaseModel):
    """Multilingual text map with explicit translation verification status."""

    translations: Dict[str, str] = Field(..., min_length=1)
    translation_status: Dict[str, TranslationStatus] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_locales(self) -> "LocalizedText":
        for locale in self.translations:
            if locale not in VALID_LOCALE_CODES:
                raise ValueError(f"Unsupported locale code: '{locale}'.")
        return self


class SourceVerificationStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class SnapshotStatus(str, Enum):
    LIVE_VERIFIED = "live_verified"
    CURATED_CHECKSUM_PENDING_LIVE_SNAPSHOT = "curated_checksum_pending_live_snapshot"
    BLOCKED_ROBOTS_CAPTCHA = "blocked_robots_captcha"
    INACCESSIBLE = "inaccessible"


class SourceRecord(BaseModel):
    """Official primary source metadata."""

    source_id: str = Field(..., min_length=3, max_length=120)
    authority: str = Field(..., min_length=2, max_length=200)
    official_url: HttpUrl
    source_type: Literal["portal", "gazette", "pib", "gr", "guidelines"]
    verification_status: SourceVerificationStatus = SourceVerificationStatus.PENDING
    is_synthetic: bool = False


class SourceVersion(BaseModel):
    """Immutable snapshot of an official source."""

    source_version_id: str = Field(..., min_length=3, max_length=140)
    source_id: str = Field(..., min_length=3, max_length=120)
    content_sha256: str = Field(..., min_length=64, max_length=64)
    retrieved_at: datetime
    effective_from: Optional[datetime] = None
    effective_until: Optional[datetime] = None
    snapshot_status: SnapshotStatus
    is_synthetic: bool = False


class JurisdictionScope(BaseModel):
    level: Literal["central", "state", "ut", "joint"]
    state_code: str = Field(default="ALL", min_length=2, max_length=10)


class BenefitDetail(BaseModel):
    """Scheme benefit summary; unknown amounts must remain explicitly unknown."""

    benefit_type: Literal[
        "cash_transfer", "subsidy", "scholarship", "insurance", "credit", "in_kind", "unknown"
    ]
    amount_inr: Optional[float] = Field(default=None, ge=0)
    amount_status: Literal["published", "varies", "unknown"] = "unknown"
    unknown_reason: Optional[str] = None
    summary: LocalizedText

    @model_validator(mode="after")
    def check_unknown_explicitness(self) -> "BenefitDetail":
        if self.amount_status == "published" and self.amount_inr is None:
            raise ValueError("Published benefit amount_inr must be provided.")
        if self.amount_status == "unknown" and self.amount_inr is not None:
            raise ValueError("Unknown benefit cannot carry a numeric amount_inr.")
        return self


class ApplicationChannel(str, Enum):
    OFFICIAL_PORTAL = "official_portal"
    CSC_ASSISTED = "csc_assisted"
    BANK = "bank"
    INSTITUTION = "institution"
    OFFLINE = "offline"
    HYBRID = "hybrid"


class ApplicationStepDoc(BaseModel):
    step_number: int = Field(..., ge=1)
    step_id: str = Field(..., min_length=3, max_length=100)
    title: LocalizedText
    description: LocalizedText
    channel: ApplicationChannel
    portal_url: Optional[HttpUrl] = None
    required_doc_group_ids: List[str] = Field(default_factory=list)


class Scheme(BaseModel):
    """Canonical government scheme record (capacity: 350 across 7 sectors)."""

    scheme_id: str = Field(..., min_length=3, max_length=120)
    canonical_slug: str = Field(..., min_length=3, max_length=140)
    sector: str
    title: LocalizedText
    short_description: LocalizedText
    jurisdiction: JurisdictionScope
    beneficiaries: List[
        Literal[
            "individual",
            "household",
            "senior_citizen",
            "student",
            "woman",
            "farmer",
            "business",
            "artisan",
            "shg_collective",
            "disabled",
        ]
    ] = Field(..., min_length=1)
    benefits: BenefitDetail
    eligibility_summary: LocalizedText
    rule_group_id: Optional[str] = None
    document_group_ids: List[str] = Field(default_factory=list)
    application_channels: List[ApplicationChannel] = Field(..., min_length=1)
    official_portal_url: Optional[HttpUrl] = None
    deadline_status: Literal["published", "ongoing", "closed", "unknown"] = "unknown"
    deadline_date: Optional[datetime] = None
    application_steps: List[ApplicationStepDoc] = Field(default_factory=list)
    active_version_id: str = Field(..., min_length=3, max_length=140)
    source_version_ids: List[str] = Field(..., min_length=1)
    lifecycle_status: LifecycleStatus = LifecycleStatus.DRAFT
    last_reviewed_at: Optional[datetime] = None
    is_synthetic: bool = False

    @model_validator(mode="after")
    def validate_sector_and_deadline(self) -> "Scheme":
        if self.sector not in VALID_SECTOR_IDS:
            raise ValueError(f"Invalid sector '{self.sector}'. Must be one of {sorted(VALID_SECTOR_IDS)}.")
        if self.deadline_status == "published" and self.deadline_date is None:
            raise ValueError("Published deadline_status requires deadline_date.")
        return self


class SchemeVersion(BaseModel):
    """Immutable versioned snapshot of a Scheme."""

    scheme_version_id: str = Field(..., min_length=3, max_length=140)
    scheme_id: str = Field(..., min_length=3, max_length=120)
    version_number: int = Field(..., ge=1)
    lifecycle_status: LifecycleStatus
    source_version_ids: List[str] = Field(..., min_length=1)
    created_at: datetime
    reviewer_id: Optional[str] = None
    is_synthetic: bool = False


class ServiceFeeInfo(BaseModel):
    fee_inr: Optional[float] = Field(default=None, ge=0)
    fee_status: Literal["published", "free", "varies", "unknown"] = "unknown"
    unknown_reason: Optional[str] = None

    @model_validator(mode="after")
    def validate_fee(self) -> "ServiceFeeInfo":
        if self.fee_status == "published" and self.fee_inr is None:
            raise ValueError("Published fee_status requires fee_inr.")
        if self.fee_status == "unknown" and self.fee_inr is not None:
            raise ValueError("Unknown fee_status cannot specify fee_inr.")
        return self


class ProcessingTimeInfo(BaseModel):
    min_days: Optional[int] = Field(default=None, ge=0)
    max_days: Optional[int] = Field(default=None, ge=0)
    timeline_status: Literal["published", "varies", "unknown"] = "unknown"
    unknown_reason: Optional[str] = None

    @model_validator(mode="after")
    def validate_timeline(self) -> "ProcessingTimeInfo":
        if self.timeline_status == "published" and (self.min_days is None or self.max_days is None):
            raise ValueError("Published timeline_status requires min_days and max_days.")
        if self.min_days is not None and self.max_days is not None and self.min_days > self.max_days:
            raise ValueError("min_days cannot exceed max_days.")
        return self


class GovernmentService(BaseModel):
    """Canonical government service record (capacity: 100 distinct services)."""

    service_id: str = Field(..., min_length=3, max_length=120)
    canonical_slug: str = Field(..., min_length=3, max_length=140)
    service_category: Literal[
        "issuance", "renewal", "correction", "verification", "portal_registration", "certificate"
    ]
    name: LocalizedText
    purpose: LocalizedText
    department: str = Field(..., min_length=2, max_length=200)
    jurisdiction: JurisdictionScope
    required_doc_group_ids: List[str] = Field(default_factory=list)
    prerequisite_fact_keys: List[str] = Field(default_factory=list)
    fees: ServiceFeeInfo = Field(default_factory=ServiceFeeInfo)
    processing_time: ProcessingTimeInfo = Field(default_factory=ProcessingTimeInfo)
    official_channels: List[ApplicationChannel] = Field(..., min_length=1)
    official_portal_url: Optional[HttpUrl] = None
    active_version_id: Optional[str] = Field(default=None, max_length=140)
    source_version_ids: List[str] = Field(..., min_length=1)
    lifecycle_status: LifecycleStatus = LifecycleStatus.DRAFT
    last_reviewed_at: Optional[datetime] = None
    is_synthetic: bool = False


class ServiceVersion(BaseModel):
    """Immutable versioned snapshot of a GovernmentService."""

    service_version_id: str = Field(..., min_length=3, max_length=140)
    service_id: str = Field(..., min_length=3, max_length=120)
    version_number: int = Field(..., ge=1)
    lifecycle_status: LifecycleStatus
    source_version_ids: List[str] = Field(..., min_length=1)
    content_checksum: str = Field(..., min_length=64, max_length=64)
    created_at: datetime
    reviewer_id: Optional[str] = None
    is_synthetic: bool = False
