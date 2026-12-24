"""Session-protected application planning, task progress, and follow-up APIs."""

from __future__ import annotations

from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import PlanStatus
from app.services.planner_service import (
    ApplicationPlannerService,
    HelperShareSummary,
    PlanBundleResponse,
    TaskDisplayStatus,
)
from app.services.session_service import GuestSessionService

router = APIRouter(prefix="/plans", tags=["plans"])


class GeneratePlanRequest(BaseModel):
    session_id: Optional[str] = None
    target_type: Literal["scheme", "service"] = "scheme"
    target_id: Optional[str] = None
    regenerate: bool = False


class UpdateTaskRequest(BaseModel):
    session_id: Optional[str] = None
    status: TaskDisplayStatus


class FollowUpStatusRequest(BaseModel):
    session_id: Optional[str] = None
    status: PlanStatus
    reference_number: Optional[str] = Field(default=None, max_length=64)


def _get_session_service() -> GuestSessionService:
    return GuestSessionService(FirestoreRepository())


def _get_planner_service() -> ApplicationPlannerService:
    return ApplicationPlannerService(FirestoreRepository(), allow_synthetic_in_tests=False)


def _extract_bearer(authorization: Optional[str]) -> Optional[str]:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip()
    return None


def _require_sid(body_id: Optional[str], header_id: Optional[str]) -> str:
    sid = body_id or header_id
    if not sid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Active session_id is required.",
        )
    return sid


@router.post("/generate", response_model=PlanBundleResponse)
def generate_plan(
    req: GeneratePlanRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    planner: ApplicationPlannerService = Depends(_get_planner_service),
) -> PlanBundleResponse:
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return planner.generate_plan(
        session,
        target_type=req.target_type,
        target_id=req.target_id,
        regenerate=req.regenerate,
    )


@router.get("/current", response_model=PlanBundleResponse)
def get_current_plan(
    session_id: Optional[str] = Query(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    planner: ApplicationPlannerService = Depends(_get_planner_service),
) -> PlanBundleResponse:
    sid = _require_sid(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return planner.get_current_plan(session)


@router.patch("/tasks/{task_id}", response_model=PlanBundleResponse)
def update_plan_task(
    task_id: str,
    req: UpdateTaskRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    planner: ApplicationPlannerService = Depends(_get_planner_service),
) -> PlanBundleResponse:
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return planner.update_task_status(session, task_id, req.status)


@router.post("/follow-up", response_model=PlanBundleResponse)
def record_follow_up(
    req: FollowUpStatusRequest,
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    planner: ApplicationPlannerService = Depends(_get_planner_service),
) -> PlanBundleResponse:
    sid = _require_sid(req.session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return planner.record_status_event(
        session, status_value=req.status, reference_number=req.reference_number
    )


@router.get("/share", response_model=HelperShareSummary)
def get_helper_share(
    session_id: Optional[str] = Query(default=None),
    x_session_id: Optional[str] = Header(default=None),
    authorization: Optional[str] = Header(default=None),
    session_svc: GuestSessionService = Depends(_get_session_service),
    planner: ApplicationPlannerService = Depends(_get_planner_service),
) -> HelperShareSummary:
    sid = _require_sid(session_id, x_session_id)
    session, _ = session_svc.authenticate(sid, _extract_bearer(authorization))
    return planner.get_helper_share_summary(session)
