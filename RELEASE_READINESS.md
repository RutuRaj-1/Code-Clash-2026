# JANSETU AI 2.0 — Release Readiness Assessment

**Date:** 2026-12-24  
**Final Competition Release Verdict:** **PRIORITY 1 LIVE PUBLICATION VERIFIED — BLOCKED ON HOSTING PROVISIONING & LIVE HTTPS BACKEND DEPLOYMENT**

## 1. Completed & Verified Gates
- **Backend Automated Suite (`pytest` in Firestore Emulator `demo-codeclash-2026`):** `53 passed, 0 failed, 0 skipped` (`5.41s`).
- **Frontend Automated Suite (`vitest run`):** `11 passed, 0 failed, 0 skipped` (`2.57s`).
- **Frontend PWA Production Build (`tsc -b --noEmit && vite build`):** Passed (`0` errors, `0.96s`).
- **Catalogue Validation & Dry-Run (`350` schemes, `100` services, `14` workflows, `450` sources):** Passed (`0` errors).
- **Live AI Provider Checks:** Sarvam STT (`saaras:v4`), Sarvam TTS (`bulbul:v3`), Sarvam LLM (`sarvam-105b-conversations`), and Gemini (`gemini-3.5-flash-lite` text + multimodal) all verified with bounded live calls.
- **Live Cloud Firestore Publication & E2E Workflow (`codeclash-rvb-2026`):** Priority 1 workflow (`sch_sw_shravan_bal` as `WORKFLOW_READY` + `svc_aaple_sarkar_domicile_cert`, `svc_aaple_sarkar_income_cert`, `svc_uidai_aadhaar_update` as `REVIEWED_DISCOVERY`) published transactionally by reviewer `ruturaj_bhome` (`batch_id=priority1_shravan_bal_v3`). Verified live `/api/v1/catalogue/{schemes,services}`, `/api/v1/discovery/query`, `/api/v1/eligibility/{questionnaire,facts,evaluate}` (`UNKNOWN` -> `PASS` at ₹18,000 -> `UNKNOWN` at disputed ₹21,000), `/api/v1/documents/checklist` (`dg_sw_mh_residence_proof` `ANY` alternatives + conditional `dg_sw_aadhaar_correction`), and `/api/v1/plans/generate` (`5` tasks).
- **Security & Privacy:** Cross-session isolation, PII masking, prompt-injection defense, URL grounding, `UNKNOWN`-eligibility readiness block, and private-cache exclusions verified (`0` secret leaks).

## 2. Actual Published Counts in `codeclash-rvb-2026`
- **Published Schemes (`WORKFLOW_READY`):** `1 / 350` (`sch_sw_shravan_bal` in `social_welfare`; remaining `349` preserved in `DRAFT`)
- **Published Government Services (`REVIEWED_DISCOVERY`):** `3 / 100` (`svc_aaple_sarkar_domicile_cert`, `svc_aaple_sarkar_income_cert`, `svc_uidai_aadhaar_update`; remaining `97` preserved in `DRAFT`)
- **Published Sources & Source Versions:** `4 / 450`

## 3. Remaining Release Blockers
1. **Remaining Catalogue Review (Optional for Demo):** `349` schemes and `97` services remain in `DRAFT` until explicit human reviewer approval.
2. **Firebase CLI Re-Auth & Hosting Provisioning:** `firebase deploy --only firestore:rules,firestore:indexes,hosting --project codeclash-rvb-2026` requires `firebase login --reauth` and enabling `firebasehosting.googleapis.com` / default Hosting site on `codeclash-rvb-2026`.
3. **Live HTTPS Backend & Browser Smoke Test:** Deploy `backend/Dockerfile` over HTTPS (Cloud Run / cloud environment with `gcloud` + `docker`) and run a live browser E2E smoke test against the deployed frontend + backend.
