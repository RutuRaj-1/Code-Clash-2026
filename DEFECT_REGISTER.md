# JANSETU AI 2.0 — Defect Register

**Date:** 2026-12-24

| ID | Severity | Component | Description | Status | Resolution |
|---|---|---|---|---|---|
| DEF-001 | Medium | `backend/app/config.py` | Initial `sarvam-m` and `gemini-2.5-flash` defaults returned HTTP 400/404 against live provider APIs. | `RESOLVED` | Updated to `sarvam-105b-conversations` and `gemini-3.5-flash-lite`; verified live. |
| DEF-002 | High | `backend/app/services/planner_service.py` | `_compute_readiness` blocked `FAIL` eligibility but did not explicitly block `UNKNOWN` eligibility on `WORKFLOW_READY` schemes. | `RESOLVED` | Added `elif elig_verdict == TriStateVerdict.UNKNOWN:` readiness blocker and unit test (`test_unknown_eligibility_blocks_submission_readiness_and_pii_redacted`). |
| DEF-003 | Info | `data/` Catalogue | All `350` schemes, `100` services, and `450` sources are currently in `DRAFT` (`PENDING` human review); `6` of `14` live workflow source URLs were inaccessible (`403`/timeout) and `1` (`mahadbt`) had CAPTCHA in Prompt 13 audit. | `OPEN (Governance)` | Expected until human reviewers complete `data/HUMAN_REVIEW_CHECKLIST.md` and run publication CLI. |
| DEF-004 | High | `backend/app/repositories/firebase_client.py` | Setting `FIRESTORE_EMULATOR_HOST=""` in production `.env` caused `google-cloud-firestore` gRPC to resolve `dns:///` and fail to connect to live Cloud Firestore (`codeclash-rvb-2026`). | `RESOLVED` | Popped empty `FIRESTORE_EMULATOR_HOST` from `os.environ` when `not settings.is_emulator`; verified live read-only probe to `codeclash-rvb-2026` Cloud Firestore succeeded. |
