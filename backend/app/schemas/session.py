"""Citizen session, confirmed fact, evaluation, and application plan schemas."""

from datetime import datetime
from enum import Enum
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field

from app.domain.taxonomy import SUPPORTED_LOCALES


class WorkflowStage(str, Enum):
    LOCALE_SELECT = "locale_select"
    NEED_INTAKE = "need_intake"
    ELIGIBILITY = "eligibility"
    SCHEME_DETAILS = "scheme_details"
    DOCUMENT_RESOLUTION = "document_resolution"
    APPLICATION_GUIDE = "application_guide"
    READINESS_REVIEW = "readiness_review"
    FOLLOW_UP = "follow_up"


class CitizenSession(BaseModel):
    """Scoped citizen session (guest_token_hash never returned in API responses)."""

    session_id: str = Field(..., min_length=6, max_length=100)
    locale: Literal["en-IN", "hi-IN", "mr-IN", "bn-IN", "te-IN", "ta-IN", "gu-IN"] = "en-IN"
    consent_accepted: bool = False
    stage: WorkflowStage = WorkflowStage.NEED_INTAKE
    selected_scheme_id: Optional[str] = None
    selected_scheme_version_id: Optional[str] = None
    candidate_scheme_ids: List[str] = Field(default_factory=list)
    skipped_fact_keys: List[str] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    expires_at: datetime


class ConfirmedFact(BaseModel):
    """Citizen fact with explicit provenance and confirmation flag."""

    fact_id: str = Field(..., min_length=3, max_length=120)
    session_id: str = Field(..., min_length=6, max_length=100)
    fact_key: str = Field(..., min_length=2, max_length=100)
    value: Any
    value_type: Literal["string", "number", "boolean", "date", "list"]
    provenance: Literal[
        "user_text", "user_mcq", "user_voice_confirmed", "ocr_confirmed"
    ]
    explicit_confirmation: bool = True
    confirmed_at: datetime


class TriStateVerdict(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


class EligibilityEvaluation(BaseModel):
    """Deterministic tri-state evaluation result for one scheme version."""

    evaluation_id: str = Field(..., min_length=3, max_length=140)
    session_id: str = Field(..., min_length=6, max_length=100)
    scheme_id: str = Field(..., min_length=3, max_length=120)
    scheme_version_id: str = Field(..., min_length=3, max_length=140)
    verdict: TriStateVerdict
    satisfied_rule_ids: List[str] = Field(default_factory=list)
    unmet_rule_ids: List[str] = Field(default_factory=list)
    unknown_rule_ids: List[str] = Field(default_factory=list)
    is_outdated: bool = False
    evaluated_at: datetime


class PlanStatus(str, Enum):
    DRAFT = "DRAFT"
    SCREENING = "SCREENING"
    BLOCKED = "BLOCKED"
    READY_FOR_REVIEW = "READY_FOR_REVIEW"
    HANDED_OFF = "HANDED_OFF"
    SUBMISSION_REPORTED = "SUBMISSION_REPORTED"
    CORRECTION_REPORTED = "CORRECTION_REPORTED"
    OUTCOME_REPORTED = "OUTCOME_REPORTED"
    CLOSED = "CLOSED"


class PlanTaskStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    BLOCKED = "BLOCKED"
    COMPLETED_BY_USER = "COMPLETED_BY_USER"
    SKIPPED = "SKIPPED"


class PlanTask(BaseModel):
    task_id: str = Field(..., min_length=3, max_length=120)
    plan_id: str = Field(..., min_length=3, max_length=120)
    session_id: str = Field(..., min_length=6, max_length=100)
    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=2, max_length=200)
    is_mandatory: bool = True
    prerequisite_task_ids: List[str] = Field(default_factory=list)
    status: PlanTaskStatus = PlanTaskStatus.PENDING


class ApplicationPlan(BaseModel):
    plan_id: str = Field(..., min_length=3, max_length=120)
    session_id: str = Field(..., min_length=6, max_length=100)
    scheme_id: str = Field(..., min_length=3, max_length=120)
    scheme_version_id: str = Field(..., min_length=3, max_length=140)
    revision: int = Field(default=1, ge=1)
    status: PlanStatus = PlanStatus.DRAFT
    created_at: datetime
    updated_at: datetime


class StatusEvent(BaseModel):
    event_id: str = Field(..., min_length=3, max_length=120)
    session_id: str = Field(..., min_length=6, max_length=100)
    plan_id: str = Field(..., min_length=3, max_length=120)
    status: PlanStatus
    provenance: Literal["citizen_self_reported", "system", "official_verified"]
    masked_reference_number: Optional[str] = None
    recorded_at: datetime


assert set(SUPPORTED_LOCALES) == {
    "en-IN",
    "hi-IN",
    "mr-IN",
    "bn-IN",
    "te-IN",
    "ta-IN",
    "gu-IN",
}
