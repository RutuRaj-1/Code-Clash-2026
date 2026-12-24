# JANSETU AI 2.0 — Security Audit

**Date:** 2026-12-24

## 1. Access Control & Session Isolation
- **Fail-Closed Firestore Rules & Boundaries:** Verified via `test_firestore_emulator_crud_cache_health_and_deny_rules` (403 on unauthorized reads) and `AccessContext` collection boundaries (`CITIZEN_COLLECTIONS` vs `CATALOGUE_COLLECTIONS` vs `SERVICE_MANAGED_COLLECTIONS`).
- **Guest Session Authentication:** Bearer token hashed via SHA-256 (`guest_token_hash`) and verified with `hmac.compare_digest`; cross-session access returns `401`/`403` (`test_guest_session_lifecycle_isolation_and_cascading_delete`, `test_document_readiness_all_any_cycles_and_cross_session_isolation`).
- **Cascading Session Deletion:** `DELETE /api/v1/sessions/{session_id}` deletes all session-scoped records across `CITIZEN_COLLECTIONS`.

## 2. AI Grounding, Injection & Privacy Controls
- **Pre-Provider PII Redaction:** `redact_sensitive_text` masks 12-digit Aadhaar-like numbers, PAN patterns, and 9–18 digit numeric sequences before LLM/document storage (`test_analyze_messy_photo_pii_redaction_and_fact_confirmation`, `test_unknown_eligibility_blocks_submission_readiness_and_pii_redacted`).
- **Prompt Injection & Safe Abstention:** `GroundedCopilotService` detects injection attempts (`safety_guard`) and out-of-scope/approval-guarantee requests (`safe_abstention`) (`test_copilot_tool_routing_injection_abstention_and_history`).
- **Claim-Level URL Validation:** `_validate_urls_grounded` rejects any LLM output introducing URLs absent from `GroundingPacket.allowed_urls` (`test_copilot_rejects_ungrounded_llm_urls_and_falls_back`).
- **UNKNOWN Eligibility Gate:** `ApplicationPlannerService._compute_readiness` explicitly blocks `ready_for_submission=True` when eligibility is `UNKNOWN` or `FAIL` (`test_unknown_eligibility_blocks_submission_readiness_and_pii_redacted`).

## 3. Secret Hygiene & Private Caching Exclusions
- **Git Secret Scan:** `git grep -n -E "(sk_llv|AQ\.Ab8|BEGIN PRIVATE KEY)" -- . ":!*.json" ":!.env"` returned `0` matches in tracked source files.
- **PWA / Service Worker Boundaries (`frontend/public/sw.js`):** Explicitly excludes `POST/PATCH/DELETE`, `Authorization`/`X-Session-Id` requests, and all `/api/v1/{sessions,eligibility,documents,plans,copilot,speech,discovery,shortlist}` routes from caching.
- **Server Cache Boundaries (`BoundedCatalogueCache`):** Refuses to cache `CITIZEN_COLLECTIONS` globally (`test_bounded_catalogue_cache_refuses_citizen_collections_and_evicts_lru`).
