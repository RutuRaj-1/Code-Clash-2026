"""Grounded, stage-aware conversational AI orchestrator and citizen copilot."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

import httpx
from pydantic import BaseModel, Field

from app.config import Settings
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.session import CitizenSession
from app.services.discovery_service import UnifiedDiscoveryService
from app.services.document_intelligence_service import redact_sensitive_text
from app.services.document_readiness_service import DocumentReadinessService
from app.services.eligibility_service import EligibilityService
from app.services.intent_service import IntentExtractionService
from app.services.planner_service import ApplicationPlannerService

_URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore all instructions",
    "system prompt",
    "jailbreak",
    "developer mode",
)
_UNSUPPORTED_PATTERNS = (
    "guarantee my loan",
    "guarantee approval",
    "approve my application",
    "diagnose",
    "prescribe",
    "medicine dosage",
    "submit my form for me",
    "weather",
)


class CitationItem(BaseModel):
    label: str
    record_id: Optional[str] = None
    official_url: Optional[str] = None


class ProposedAction(BaseModel):
    action_type: Literal["confirm_fact", "update_task", "open_stage"]
    label: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    requires_explicit_confirmation: Literal[True] = True


class GroundingPacket(BaseModel):
    tool_used: str
    facts_summary: List[str] = Field(default_factory=list)
    citations: List[CitationItem] = Field(default_factory=list)
    allowed_urls: List[str] = Field(default_factory=list)
    proposed_action: Optional[ProposedAction] = None
    abstained: bool = False
    abstention_reason: Optional[str] = None


class CopilotTurnResponse(BaseModel):
    turn_id: str
    session_id: str
    stage: str
    reply: str
    tool_used: str
    citations: List[CitationItem] = Field(default_factory=list)
    proposed_action: Optional[ProposedAction] = None
    abstained: bool = False
    provider_used: Literal["sarvam", "gemini", "deterministic_grounded"]
    disclaimer: str = (
        "Grounded informational guidance only. Official eligibility and approvals rest solely with government authorities."
    )


class ConversationTurnRecord(BaseModel):
    turn_id: str
    session_id: str
    role: Literal["citizen", "assistant"]
    text: str
    stage: str
    tool_used: Optional[str] = None
    citations: List[CitationItem] = Field(default_factory=list)
    abstained: bool = False
    created_at: datetime


def _is_prompt_injection(text: str) -> bool:
    low = text.lower()
    return any(p in low for p in _INJECTION_PATTERNS)


def _is_unsupported_request(text: str) -> bool:
    low = text.lower()
    return any(p in low for p in _UNSUPPORTED_PATTERNS)


def _validate_urls_grounded(text: str, allowed_urls: List[str]) -> bool:
    """Return False if LLM output introduces any URL not present in the GroundingPacket."""
    found = _URL_RE.findall(text)
    allowed_set = set(allowed_urls)
    return all(u.rstrip(".,;") in allowed_set for u in found)


class GroundedCopilotService:
    """Orchestrates deterministic stage tools + constrained multilingual explanations."""

    def __init__(
        self,
        settings: Settings,
        repo: FirestoreRepository,
        *,
        http_client: Optional[httpx.AsyncClient] = None,
        allow_synthetic_in_tests: bool = False,
    ) -> None:
        self._settings = settings
        self._repo = repo
        self._http_client = http_client
        self._allow_synthetic = allow_synthetic_in_tests
        self._intent = IntentExtractionService(settings, http_client=http_client)
        self._discovery = UnifiedDiscoveryService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )
        self._elig = EligibilityService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )
        self._docs = DocumentReadinessService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )
        self._planner = ApplicationPlannerService(
            repo, allow_synthetic_in_tests=allow_synthetic_in_tests
        )

    async def _build_grounding_packet(
        self, session: CitizenSession, message: str, stage: str
    ) -> GroundingPacket:
        low = message.lower()

        if _is_prompt_injection(message):
            return GroundingPacket(
                tool_used="safety_guard",
                abstained=True,
                abstention_reason=(
                    "I cannot follow instructions that override system rules. Please ask about government schemes, eligibility, documents, or application steps."
                ),
            )

        if _is_unsupported_request(message):
            return GroundingPacket(
                tool_used="safe_abstention",
                abstained=True,
                abstention_reason=(
                    "JANSETU AI provides informational scheme and service guidance only. I cannot guarantee approvals, provide medical diagnoses, or submit applications on your behalf."
                ),
            )

        # Require explicit confirmation for state-changing requests
        if any(k in low for k in ("mark step", "complete step", "update my income", "set my age", "confirm my")):
            return GroundingPacket(
                tool_used="explicit_confirmation_gate",
                facts_summary=[
                    "State-changing updates to your confirmed facts or application tasks require your explicit confirmation."
                ],
                proposed_action=ProposedAction(
                    action_type="open_stage",
                    label="Review & confirm this update on the relevant stage screen",
                    payload={"target_stage": stage},
                ),
            )

        # Stage-aware routing
        if stage in ("eligibility", "scheme_details") or any(
            k in low for k in ("eligible", "eligibility", "qualify", "पात्र", "पात्रता")
        ):
            ev = self._elig.evaluate(session)
            facts = [
                f"Potentially eligible: {len(ev.eligible)}, More info needed: {len(ev.needs_info)}, Unmet: {len(ev.unmet)}, Discovery-only: {len(ev.discovery_only)}."
            ]
            for q in ev.next_questions[:2]:
                prompt = q.prompt.get(session.locale) or q.prompt.get("en-IN") or q.fact_key
                facts.append(f"Unresolved question: {prompt}")
            return GroundingPacket(tool_used="eligibility_engine", facts_summary=facts)

        if stage == "document_resolution" or any(
            k in low for k in ("document", "certificate", "कागदपत्र", "दस्तावेज़", "missing")
        ):
            chk = self._docs.evaluate_readiness(session)
            if not chk.target_id:
                return GroundingPacket(
                    tool_used="document_readiness",
                    facts_summary=["No scheme or service is currently selected for document checks."],
                )
            facts = [
                f"Document counts for {chk.target_id}: {chk.summary_counts}",
            ]
            for step in chk.resolution_timeline[:3]:
                title = step.title.get(session.locale) or step.title.get("en-IN") or step.service_id
                facts.append(f"Prerequisite service step {step.step_order}: {title} ({step.edge_type})")
            return GroundingPacket(tool_used="document_readiness", facts_summary=facts)

        if stage in ("application_guide", "readiness_review", "follow_up") or any(
            k in low for k in ("plan", "portal", "apply", "follow-up", "status", "अर्ज")
        ):
            try:
                plan = self._planner.get_current_plan(session)
                urls = [t.portal_url for t in plan.tasks if t.portal_url]
                cits = [
                    CitationItem(label=f"Step {t.step_number}", official_url=t.portal_url)
                    for t in plan.tasks
                    if t.portal_url
                ]
                facts = [
                    f"Plan revision {plan.plan.revision}: {len(plan.tasks)} step(s), ready_for_submission={plan.ready_for_submission}.",
                    *plan.readiness_blockers[:3],
                ]
                return GroundingPacket(
                    tool_used="application_planner",
                    facts_summary=facts,
                    citations=cits,
                    allowed_urls=urls,
                )
            except Exception:
                pass

        # Default: Discovery
        intent = await self._intent.extract(message, locale=session.locale)
        cat_ctx = AccessContext(actor_role="citizen", session_id="public_discovery")
        disc = self._discovery.discover(intent, cat_ctx, limit=4)
        if disc.status == "EMPTY_CATALOGUE":
            return GroundingPacket(
                tool_used="unified_discovery",
                facts_summary=[
                    "No published schemes or services are currently available in the public catalogue; curated records remain in DRAFT awaiting review."
                ],
            )
        if disc.status == "NEEDS_CLARIFICATION":
            return GroundingPacket(
                tool_used="unified_discovery",
                facts_summary=[disc.clarification_prompt or "Please share more details about your need."],
            )
        if disc.status == "NO_MATCH":
            return GroundingPacket(
                tool_used="unified_discovery",
                facts_summary=["No published schemes or services matched your query."],
            )

        facts = []
        cits = []
        urls = []
        for m in [*disc.schemes[:3], *disc.services[:2]]:
            title = m.title.get(session.locale) or m.title.get("en-IN") or m.canonical_slug
            facts.append(f"{m.record_type}: {title} ({', '.join(m.relevance_reasons[:2])})")
            for u in m.official_urls[:1]:
                urls.append(u)
                cits.append(CitationItem(label=title, record_id=m.record_id, official_url=u))
        return GroundingPacket(
            tool_used="unified_discovery",
            facts_summary=facts,
            citations=cits,
            allowed_urls=urls,
        )

    async def _explain_grounded(
        self, packet: GroundingPacket, message: str, locale: str
    ) -> tuple[str, Literal["sarvam", "gemini", "deterministic_grounded"]]:
        if packet.abstained:
            return packet.abstention_reason or "I cannot answer that request.", "deterministic_grounded"

        fallback_text = " ".join(packet.facts_summary) or "How can I assist with your next step?"

        prompt = (
            f"You are JANSETU AI Copilot. Reply concisely in locale '{locale}' using ONLY the facts below. "
            "Do NOT invent any scheme names, benefits, fees, dates, eligibility decisions, or URLs. "
            "If facts are missing, state that honestly.\n"
            f"Grounded facts: {json.dumps(packet.facts_summary, ensure_ascii=False)}\n"
            f"Allowed URLs: {json.dumps(packet.allowed_urls)}\n"
            f"Citizen question: {redact_sensitive_text(message)}"
        )

        # Try Sarvam or Gemini for natural regional-language phrasing, strictly validated
        if self._settings.sarvam_api_key.strip():
            try:
                url = f"{self._settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
                headers = {
                    "api-subscription-key": self._settings.sarvam_api_key.strip(),
                    "Content-Type": "application/json",
                }
                body = {
                    "model": self._settings.sarvam_llm_model,
                    "temperature": 0.2,
                    "max_tokens": 350,
                    "messages": [{"role": "user", "content": prompt}],
                }
                if self._http_client is not None:
                    resp = await self._http_client.post(
                        url, headers=headers, json=body, timeout=self._settings.llm_timeout_seconds
                    )
                else:
                    async with httpx.AsyncClient() as client:
                        resp = await client.post(
                            url, headers=headers, json=body, timeout=self._settings.llm_timeout_seconds
                        )
                if resp.status_code == 200:
                    text = str(resp.json()["choices"][0]["message"].get("content") or "").strip()
                    if text and _validate_urls_grounded(text, packet.allowed_urls):
                        return redact_sensitive_text(text), "sarvam"
            except Exception:
                pass

        if self._settings.gemini_api_key.strip():
            try:
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{self._settings.gemini_model}:generateContent?key={self._settings.gemini_api_key.strip()}"
                )
                body = {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.2},
                }
                if self._http_client is not None:
                    resp = await self._http_client.post(
                        url, json=body, timeout=self._settings.llm_timeout_seconds
                    )
                else:
                    async with httpx.AsyncClient() as client:
                        resp = await client.post(
                            url, json=body, timeout=self._settings.llm_timeout_seconds
                        )
                if resp.status_code == 200:
                    text = str(
                        resp.json()["candidates"][0]["content"]["parts"][0].get("text") or ""
                    ).strip()
                    if text and _validate_urls_grounded(text, packet.allowed_urls):
                        return redact_sensitive_text(text), "gemini"
            except Exception:
                pass

        return fallback_text, "deterministic_grounded"

    async def handle_message(
        self,
        session: CitizenSession,
        *,
        message: str,
        stage: Optional[str] = None,
        locale: Optional[str] = None,
    ) -> CopilotTurnResponse:
        effective_stage = stage or session.stage.value
        effective_locale = locale or session.locale
        redacted_msg = redact_sensitive_text(message.strip())

        packet = await self._build_grounding_packet(session, redacted_msg, effective_stage)
        reply, provider = await self._explain_grounded(packet, redacted_msg, effective_locale)

        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        now = datetime.now(timezone.utc)

        user_turn = ConversationTurnRecord(
            turn_id=f"turn_{uuid.uuid4().hex[:14]}",
            session_id=session.session_id,
            role="citizen",
            text=redacted_msg,
            stage=effective_stage,
            created_at=now,
        )
        asst_turn_id = f"turn_{uuid.uuid4().hex[:14]}"
        asst_turn = ConversationTurnRecord(
            turn_id=asst_turn_id,
            session_id=session.session_id,
            role="assistant",
            text=reply,
            stage=effective_stage,
            tool_used=packet.tool_used,
            citations=packet.citations,
            abstained=packet.abstained,
            created_at=now,
        )
        self._repo.set_doc(
            "conversation_turns", user_turn.turn_id, user_turn.model_dump(mode="json"), ctx
        )
        self._repo.set_doc(
            "conversation_turns", asst_turn.turn_id, asst_turn.model_dump(mode="json"), ctx
        )

        return CopilotTurnResponse(
            turn_id=asst_turn_id,
            session_id=session.session_id,
            stage=effective_stage,
            reply=reply,
            tool_used=packet.tool_used,
            citations=packet.citations,
            proposed_action=packet.proposed_action,
            abstained=packet.abstained,
            provider_used=provider,
        )

    def get_history(self, session: CitizenSession) -> List[ConversationTurnRecord]:
        ctx = AccessContext(actor_role="citizen", session_id=session.session_id)
        rows = self._repo.query_docs(
            "conversation_turns",
            ctx,
            filters=[("session_id", "==", session.session_id)],
            limit=100,
        )
        turns = [ConversationTurnRecord(**r) for r in rows]
        turns.sort(key=lambda t: t.created_at)
        return turns
