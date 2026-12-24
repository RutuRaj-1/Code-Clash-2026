"""Top-level API v1 router."""

from fastapi import APIRouter

from app.api.v1.catalogue import router as catalogue_router
from app.api.v1.copilot import router as copilot_router
from app.api.v1.discovery import router as discovery_router
from app.api.v1.documents import router as documents_router
from app.api.v1.eligibility import router as eligibility_router
from app.api.v1.health import router as health_router
from app.api.v1.plans import router as plans_router
from app.api.v1.sessions import router as sessions_router
from app.api.v1.shortlist import router as shortlist_router
from app.api.v1.speech import router as speech_router

api_v1_router = APIRouter()
api_v1_router.include_router(health_router)
api_v1_router.include_router(sessions_router)
api_v1_router.include_router(catalogue_router)
api_v1_router.include_router(speech_router)
api_v1_router.include_router(discovery_router)
api_v1_router.include_router(eligibility_router)
api_v1_router.include_router(shortlist_router)
api_v1_router.include_router(documents_router)
api_v1_router.include_router(plans_router)
api_v1_router.include_router(copilot_router)
