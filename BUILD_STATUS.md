# JANSETU AI 2.0 — Build Status

Tracks the locked 25-prompt implementation sequence defined in [context.md](context.md) for **Code Clash 2026 — AI for Bharat**.

## Summary

- **Current Phase:** Prompt 07 — Energy & Electric Vehicles Knowledge Base
- **Completed Prompts:** 7 / 25
- **Target Architecture:** 350 government schemes across 7 sectors + 100 distinct government services
- **Active Blockers:** None for Prompt 07. All 100 curated schemes (`50` `social_welfare` + `50` `energy_ev`) and `8` prerequisite services remain in `DRAFT` (`verification_status=PENDING`, `snapshot_status=curated_checksum_pending_live_snapshot`) awaiting human reviewer approval.

## Prompt Tracker

| Prompt | Increment | Status | Verification / Notes |
|---|---|---|---|
| 01 | Monorepo foundation: React + TS + Vite + Tailwind shell, FastAPI + Pydantic `/api/v1/health`, 7-sector/350-scheme/100-service taxonomy, connectivity test, docs & deny-by-default Firestore config | `COMPLETED` | Backend `pytest` (`2 passed` in `0.66s`), frontend `vitest run` (`2 passed`), `tsc -b --noEmit && vite build` (`1.58s`, 0 errors), live `/api/v1/health` CORS probe (`HTTP 200`, `350` schemes / `7` sectors / `100` services) |
| 02 | Firebase Admin SDK lazy connection, local emulator config, repository interface, access boundary & connection test | `COMPLETED` | `firebase-admin` lazy client + `FirestoreRepository` + `AccessContext` boundaries + `BoundedCatalogueCache` (public catalogue only); backend `pytest` inside isolated Firestore Emulator (`demo-codeclash-2026`: `10 passed in 1.49s`, including CRUD, cache hit/invalidation, cross-session block, `/api/v1/health?probe=true`, and deny-by-default `403` rules check); frontend `vitest run` (`2 passed`) & `tsc -b --noEmit && vite build` (`1.38s`) |
| 03 | Pydantic & TypeScript schemas, Firestore collections, typed rule/doc/service/task models, indexes & validation fixtures | `COMPLETED` | Strict Pydantic v2 (`catalogue`, `rules`, `documents`, `session`, `integrity`) & TypeScript (`catalogue`, `rules`, `documents`, `session`) contracts supporting 7×50 schemes, 100 services, 5 lifecycle states (`DRAFT`..`ARCHIVED`), explicit unknown fields, 10 compound indexes in `firestore.indexes.json`, and `is_synthetic=True` fixtures; backend `pytest` inside Firestore Emulator (`15 passed in 2.13s`), frontend `vitest` (`2 passed`) & `tsc -b --noEmit && vite build` (`796ms`) |
| 04 | Controlled data ingestion pipeline, source manifest, extraction/validation, deduplication & CLI import dry run | `COMPLETED` | Implemented `backend/app/ingestion/` (`manifest.py`, `fetcher.py` with allowlist/rate-limit/`robots.txt`/CAPTCHA respect, `extractors.py` for HTML/PDF/JSON with `FieldEvidence`, `normalizer.py` with `DRAFT`-only normalization & cross-sector dedup, `pipeline.py` with 7-sector/100-service coverage report) and `scripts/` (`ingest_sources.py`, `validate_catalogue.py`, `import_catalogue.py --dry-run --report-coverage`); backend `pytest` inside Firestore Emulator (`20 passed in 4.79s`), CLIs passed (`0` errors), frontend `vitest` (`2 passed`) & `vite build` (`1.41s`) |
| 05 | Reviewer publishing workflow, transactional Firestore import, immutable versions, stale/conflict checks & coverage counters | `COMPLETED` | Implemented `CataloguePublicationService` (`backend/app/services/publication.py`: `DRAFT`..`ARCHIVED` transition gates, explicit human reviewer & evidence checks, immutable `scheme_versions`/`service_versions`, batch idempotency, conflict detection, source freshness `STALE` flagging, transactional `CatalogueUnitOfWork` + `audit_logs`), `PublicCatalogueService` (`backend/app/services/catalogue_reader.py`: fail-closed citizen retrieval excluding synthetic/unpublished/expired records + sector/service stats), and extended `scripts/import_catalogue.py` (`--execute`, `--check-freshness`, `--stats`); backend `pytest` inside Firestore Emulator (`22 passed in 2.53s`), CLI `--dry-run --check-freshness --stats --report-coverage` passed, frontend `vitest` (`2 passed`) & `vite build` (`1.29s`) |
| 06 | Curate Sector 1 (Social Welfare & Senior Citizen Support, up to 50 schemes) & priority workflow | `COMPLETED` | Curated `50` unique `social_welfare` `DRAFT` schemes (Central + MH covering senior citizens, Divyang, vulnerable households, pensions, housing, food security, unorganised workers), `4` prerequisite services, `54` official sources (`PENDING` human review) & `54` source versions, and `2` detailed workflow bundles (`sch_sw_shravan_bal` & `sch_sw_sanjay_gandhi_niradhar` with deterministic `RuleNode`s, `7` `DocumentType`s, `4` `DocumentGroup`s, and `6` `PrerequisiteEdge`s); generated `data/reports/social_welfare_coverage.{md,json}`; `validate_catalogue.py` & `import_catalogue.py --dry-run` passed (`0` errors/duplicates); backend `pytest` inside Firestore Emulator (`23 passed in 3.60s`), frontend `vitest` (`2 passed`) & `vite build` (`686ms`) |
| 07 | Curate Sector 2 (Energy & Electric Mobility, up to 50 schemes) & citizen vs business distinction | `COMPLETED` | Curated `50` unique `energy_ev` `DRAFT` schemes (Central + MH covering rooftop solar, agri pumps, EVs, clean cooking, power subsidies, energy efficiency; differentiating `individual`, `household`, `farmer`, `business`), `4` new prerequisite services (`8` total), `54` new official sources (`108` total, `PENDING` human review) & `108` source versions, and `2` detailed workflow bundles (`sch_ev_pm_surya_ghar` & `sch_ev_pm_e_drive` with 2028 validity & private-4W exclusion, `RuleNode`s, `6` new `DocumentType`s, `3` `DocumentGroup`s, `4` `PrerequisiteEdge`s); generated `data/reports/energy_ev_coverage.{md,json}`; `validate_catalogue.py` & `import_catalogue.py --dry-run` passed (`100` schemes / `8` services / `0` errors); backend `pytest` inside Firestore Emulator (`24 passed in 2.56s`), frontend `vitest` (`2 passed`) & `vite build` (`614ms`) |
| 08 | Curate Sector 3 (Finance, Banking & Credit, up to 50 schemes) & informational safeguards | `PENDING` | — |
| 09 | Curate Sector 4 (Education & Scholarships, up to 50 schemes) & prerequisite journey | `PENDING` | — |
| 10 | Curate Sector 5 (Women & Child Empowerment, up to 50 schemes) & unique catalogue audit | `PENDING` | — |
| 11 | Curate Sectors 6 & 7 (Agriculture & Rural Development, Healthcare & Public Insurance, up to 100 schemes) + 100 distinct services | `PENDING` | — |
| 12 | Multilingual i18n (`en-IN`, `hi-IN`, `mr-IN`, `bn-IN`, `te-IN`, `ta-IN`, `gu-IN`), session contracts & route layout | `PENDING` | — |
| 13 | Configurable Sarvam STT/TTS adapters, mic/audio playback, text fallback & error states | `PENDING` | — |
| 14 | Source-grounded structured intent extraction & Firestore-backed multilingual retrieval across 7 sectors | `PENDING` | — |
| 15 | Voice-first need intake & candidate discovery workspace | `PENDING` | — |
| 16 | Deterministic tri-state eligibility evaluator, evidence refs, boundary & conflict tests | `PENDING` | — |
| 17 | Adaptive question selector & eligibility MCQ/voice interface with confirmed fact reuse | `PENDING` | — |
| 18 | Eligible/uncertain/unmet shortlist, reason explanations & selected scheme persistence | `PENDING` | — |
| 19 | Detailed scheme information & official source/version view | `PENDING` | — |
| 20 | Conditional document checklist, official alternatives, optional synthetic OCR & gap detection | `PENDING` | — |
| 21 | Prerequisite service graph traversal (100-service network), cycle detection & obstacle resolution | `PENDING` | — |
| 22 | Personalized application task planner, new-tab official links, persisted progress & resume | `PENDING` | — |
| 23 | Shared conversational orchestration, grounded step-specific Q&A & consistent voice/text outputs | `PENDING` | — |
| 24 | Pre-submission readiness review, submission/follow-up provenance, security/privacy & E2E tests | `PENDING` | — |
| 25 | Final integration, deployment readiness, 350-scheme/7-sector/100-service audit & release gate | `PENDING` | — |
