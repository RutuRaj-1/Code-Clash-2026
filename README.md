# JANSETU AI 2.0 — From Voice to Entitlements

**Code Clash 2026 — AI for Bharat**

JANSETU AI 2.0 is a mobile-first, multilingual, offline-capable PWA copilot for Indian government schemes and prerequisite citizen services. It combines **Sarvam AI** (`saaras:v4` STT, `bulbul:v3` TTS, `sarvam-105b-conversations`) and **Google Gemini** (`gemini-3.5-flash-lite`) with deterministic Kleene K3 eligibility rules, prerequisite service graph resolution, and fail-closed publication governance.

## Architecture & Scope

- **350 Government Schemes** curated in `DRAFT` across **7 Sectors** (`50` per sector): `social_welfare`, `energy_ev`, `finance_banking`, `education`, `women_empowerment`, `agriculture_rural`, `healthcare_insurance`.
- **100 Distinct Government Services** curated in `DRAFT` (issuance, renewal, correction, verification, portal registration).
- **14 Detailed Workflow Bundles** (`2` per sector) with deterministic `RuleNode` ASTs, `DocumentGroup`s (`ALL`/`ANY`), and `PrerequisiteEdge`s.
- **7 Supported Locales:** `en-IN`, `hi-IN`, `mr-IN` (reviewed), plus `bn-IN`, `ta-IN`, `te-IN`, `gu-IN` (explicitly labelled as machine-assisted awaiting native review).
- **7 Citizen Routes:** `/` (`/need`), `/schemes` (+ `/schemes/:schemeId`), `/services` (+ `/services/:serviceId`), `/eligibility`, `/documents`, `/apply`, `/follow-up`, plus a shared `CopilotDrawer`.

## Local Development Setup

### 1. Environment
Copy `.env.example` to `.env` and add server-side `SARVAM_API_KEY` / `GEMINI_API_KEY` if testing live AI providers. Never commit `.env` or service account JSONs.

### 2. Backend (FastAPI + Firestore Emulator)
```bash
cd backend
pip install -r requirements.txt
cd ..
firebase emulators:exec --only firestore --project demo-codeclash-2026 "python -m pytest backend/tests -v"
```
Run API server:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend PWA (React + TypeScript + Vite + Tailwind)
```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

## Demo Flow (Once Records Are Human-Reviewed & Published)
1. **Language Onboarding:** Select one of 7 languages in `LanguageSelectionModal`.
2. **Voice/Text Need Intake (`/`):** Accept consent, speak in regional or mixed Hindi/Marathi-English (`saaras:v4`), review editable transcript, and run grounded discovery.
3. **Adaptive Eligibility (`/eligibility`):** Answer deduplicated MCQs / voice inputs, or tap `"I don't know"`, and inspect tri-state rule traces (`PASS`, `FAIL`, `UNKNOWN`).
4. **Document & Dependency Intelligence (`/documents`):** Upload/capture a public notice or synthetic sample (`gemini-3.5-flash-lite` with PII masking), confirm extracted facts, check `ALL`/`ANY` readiness, and view ordered prerequisite services.
5. **Action Plan & Follow-Up (`/apply`, `/follow-up`):** Follow version-locked steps, pass pre-submission readiness checks, open official portals in a new tab, share a non-sensitive helper checklist, and log masked self-reported follow-ups.

## Honest Limitations
- All `350` schemes and `100` services are currently in `DRAFT` (`0` published) awaiting human reviewer sign-off (`data/HUMAN_REVIEW_CHECKLIST.md`).
- Live HTTPS hosting deployment has not been executed from this local workspace; see `RELEASE_READINESS.md` and `Deployment.md`.
