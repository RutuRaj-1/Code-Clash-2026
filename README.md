<div align="center">

# JANSETU

### *From Spoken Need to Actionable Government Service — Don't Just Discover Benefits. Access Them.*

**Code Clash 2026 — AI for Bharat**

<p>
  <img src="https://img.shields.io/badge/React-19-075A92?style=for-the-badge&logo=react&logoColor=white" alt="React 19" />
  <img src="https://img.shields.io/badge/TypeScript-Strict-1B365D?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript" />
  <img src="https://img.shields.io/badge/Tailwind_CSS-v4-0D6862?style=for-the-badge&logo=tailwindcss&logoColor=white" alt="Tailwind CSS" />
  <img src="https://img.shields.io/badge/Vite-PWA-075A92?style=for-the-badge&logo=vite&logoColor=white" alt="Vite PWA" />
  <img src="https://img.shields.io/badge/FastAPI-Python_3.11+-0D6862?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Firebase-Cloud_Firestore-1B365D?style=for-the-badge&logo=firebase&logoColor=white" alt="Firebase Cloud Firestore" />
  <img src="https://img.shields.io/badge/Sarvam_AI-STT%20%7C%20TTS%20%7C%20LLM-075A92?style=for-the-badge" alt="Sarvam AI" />
  <img src="https://img.shields.io/badge/Google_Gemini-3.5_Flash_Lite-1B365D?style=for-the-badge&logo=googlegemini&logoColor=white" alt="Gemini 3.5 Flash-Lite" />
</p>

<p>
  <img src="https://img.shields.io/badge/Languages-7_Indian_Locales-0D6862?style=flat-square" alt="7 Languages" />
  <img src="https://img.shields.io/badge/Implemented-100_Schemes_%C2%B7_10_Workflows-075A92?style=flat-square" alt="100 Implemented Schemes" />
  <img src="https://img.shields.io/badge/Target_Scale-350_Schemes_%C2%B7_100_Services-1B365D?style=flat-square" alt="350 Schemes 100 Services Target" />
  <img src="https://img.shields.io/badge/Architecture-Zero--Hallucination_Deterministic_Rules-0D6862?style=flat-square" alt="Deterministic Engine" />
</p>

[**Technical Architecture (`Project.md`)**](Project.md) · [**Design System (`Design.md`)**](Design.md) · [**Deployment Guide (`Deployment.md`)**](Deployment.md)

</div>

---

## Overview

**JANSETU** is a mobile-first, voice-first multilingual citizen copilot for Indian government schemes and prerequisite services. Citizens describe their need in **Marathi (`mr-IN`), Hindi (`hi-IN`), English (`en-IN`), Bengali (`bn-IN`), Telugu (`te-IN`), Tamil (`ta-IN`), or Gujarati (`gu-IN`)** using speech or text, and JANSETU guides them from initial discovery through deterministic eligibility screening, document gap resolution, prerequisite service dependency ordering, official portal application steps, and post-submission follow-up.

> **Privacy-Safe PWA Caching:** Static application shell assets are precached by Workbox (`vite-plugin-pwa`). All `/api/*` requests—including citizen facts, conversation turns, voice audio, and uploaded documents—stay strictly `NetworkOnly` and are never cached offline.

---

## Implemented Baseline vs. 350-Scheme / 100-Service Target

| Capability | Verified on `main` Today | Code Clash 2026 Expansion Target |
| :--- | :--- | :--- |
| **Government Schemes** | **100** reviewed schemes (`90` `REVIEWED_DISCOVERY`, `10` `WORKFLOW_READY`) | **350** reviewed schemes (`50` per sector × `7` sectors) |
| **Sectors / Domains** | **5** (`social_welfare`, `energy_ev`, `finance_banking`, `education`, `women_empowerment`) | **7** (expanding above 5 + `agriculture_rural` & `healthcare_insurance`) |
| **End-to-End Workflows** | **10** deep workflow bundles (`2` per domain) | **14+** deep workflow bundles (`2+` per sector) |
| **Government Services** | **15** deduplicated `prerequisite_services` (`45` document types, `34` groups, `22` edges) | **100** distinct government services with independent discovery + prerequisites |
| **Languages** | **7** Indian locales (`mr-IN`, `hi-IN`, `en-IN`, `bn-IN`, `te-IN`, `ta-IN`, `gu-IN`) | **7** Indian locales across all 350 schemes & 100 services |

---

## Application Showcase (Marathi Interface — `mr-IN`)

### 1. Voice-First Conversational Workspace & 7-Language Onboarding

| Desktop Workspace (`1280×800`) | Mobile Workspace (`375×812`) | 7-Language Welcome Modal (`375×812`) |
| :---: | :---: | :---: |
| <img src="docs/screenshots/home-desktop.png" alt="JANSETU Marathi Desktop Workspace" width="460" /> | <img src="docs/screenshots/home-mobile.png" alt="JANSETU Marathi Mobile Workspace" width="210" /> | <img src="docs/screenshots/language-modal-mobile.png" alt="7-Language Welcome Modal" width="210" /> |

### 2. Grounded Discovery & Adaptive Eligibility (`/eligibility`)

| Marathi Need Discovery (`375×812`) | Adaptive Eligibility — Desktop (`1280×800`) | Adaptive Eligibility — Mobile (`375×812`) |
| :---: | :---: | :---: |
| <img src="docs/screenshots/discovery-results-mobile.png" alt="Marathi Discovery Mobile" width="210" /> | <img src="docs/screenshots/eligibility-desktop.png" alt="Marathi Eligibility Desktop" width="460" /> | <img src="docs/screenshots/eligibility-mobile.png" alt="Marathi Eligibility Mobile" width="210" /> |

### 3. Shortlist, Document Dependency Resolution & Application Roadmap

| Personalized Shortlist (`/schemes`) | Document Checklist & Dependencies (`/documents`) | Application Roadmap (`/apply`) |
| :---: | :---: | :---: |
| <img src="docs/screenshots/schemes-mobile.png" alt="Marathi Scheme Shortlist Mobile" width="230" /> | <img src="docs/screenshots/documents-mobile.png" alt="Marathi Document Dependency Mobile" width="230" /> | <img src="docs/screenshots/apply-mobile.png" alt="Marathi Application Roadmap Mobile" width="230" /> |

---

## Seven-Stage Citizen Journey

| Stage | Route | Screen Component | Core Capability |
| :--- | :--- | :--- | :--- |
| **Welcome** | Modal Overlay | `LanguageSelectionModal` | Rotating 7-language native-script selector (`English`, `हिन्दी`, `मराठी`, `বাংলা`, `తెలుగు`, `தமிழ்`, `ગુજરાતી`) with pause & reduced-motion support. |
| **Stage 1** | `/` & `/need` | `NeedIntakePage` | Unified voice-first workspace: inline privacy consent, **Dictate** & **Voice Talk** modes, persisted chat history, and grounded `SchemeCard` retrieval. |
| **Stage 2** | `/eligibility` | `EligibilityPage` | Guided profiling backed by a `47`-key reusable question bank, selectable cards/dropdowns/numeric inputs, `Skip / I Don't Know`, answer editing, and live tri-state screening. |
| **Stage 3** | `/schemes` | `SchemeDetailPage` | Categorized shortlist (`Preliminary Match`, `Needs More Info`, `Criteria Not Met`), up to 3-scheme side-by-side comparison, `SourceStatus`, `EvidenceLink`, and spoken summaries. |
| **Stage 4** | `/apply` | `ApplicationGuidePage` | Ordered, version-locked `PlanDoc` / `PlanTaskDoc` checklist, prerequisite deep-links to `/documents`, and safe new-tab official portal handoffs (`noopener noreferrer`). |
| **Stage 5** | `/documents` | `DocumentResolutionPage` | Conditional document group evaluation, optional in-memory local upload extraction confirmation, and recursive `DependencyResolutionView` shortest-path ordering. |
| **Stage 6** | `/review` | `ReadinessReviewPage` | Consolidated pre-submission readiness gate (`ready` / `action_required` / `unable_to_assess`), masked acknowledgement references, and explicit submission confirmation. |
| **Stage 7** | `/follow-up` | `FollowUpPage` | Submission timestamp, masked reference tracking, official grievance channels, and citizen-reported status timeline clearly separated from official integrations. |

---

## Tech Stack & System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  CITIZEN CLIENT (Mobile-First Installable PWA)                               │
│  React 19 · TypeScript (Strict) · Vite 6 · Tailwind CSS v4 · i18next (7 loc) │
│  VoiceRecorder (Web Audio/MediaRecorder) · AudioPlayer · Civic Minimalism    │
└───────────────────────────────────────┬──────────────────────────────────────┘
                                        │ HTTPS REST (/api/v1/*) + Bearer Token
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│  FASTAPI GATEWAY & DETERMINISTIC CORE (Python 3.11+ · Pydantic v2 · Uvicorn) │
│  ├── /sessions     Guest token ownership, locale/stage sync, cascade delete  │
│  ├── /speech       Sarvam AI STT (saaras:v4) & TTS (bulbul:v4-flash)         │
│  ├── /discovery    Sarvam-105b / Gemini 3.5 Flash-Lite intent + Firestore ranking │
│  ├── /eligibility  Kleene K3 AST Evaluator + 47-key Question Bank & Aliases  │
│  ├── /schemes      Shortlist ranking + verified SchemeDetails & EvidenceLink │
│  ├── /documents    Conditional doc-groups + DependencyGraph topological sort │
│  ├── /plans        Version-locked PlanDoc/PlanTaskDoc + optimistic revision  │
│  ├── /conversation GroundingService + stage-aware ConversationalOrchestrator │
│  └── /application  Pre-submission readiness + masked StatusEvent timeline    │
└───────────────────┬───────────────────────────────────────┬──────────────────┘
                    │ Firebase Admin SDK                    │ Server-Only Keys
                    ▼                                       ▼
┌────────────────────────────────────────┐  ┌──────────────────────────────────┐
│  FIREBASE CLOUD FIRESTORE (NoSQL)      │  │  AI & SPEECH PROVIDERS           │
│  · 22 collections · 15 compound indexes│  │  · Sarvam AI (Primary STT/TTS/LLM│
│  · Deny-by-default client rules        │  │  · Google Gemini 3.5 Flash-Lite  │
│  · Immutable reviewed scheme versions  │  │  · Never exposed to browser client │
└────────────────────────────────────────┘  └──────────────────────────────────┘
```

### Key Architectural & Safety Guarantees

1. **Zero-Hallucination Eligibility:** LLMs assist with multilingual intent extraction and explanations, while all eligibility outcomes (`PASS`, `FAIL`, `UNKNOWN`), document readiness, and task dependencies are computed deterministically in pure Python. Missing answers stay `UNKNOWN`—never rejected.
2. **Deny-by-Default Database Boundary:** `firestore.rules` enforces `allow read, write: if false;` on all direct client SDK access. Every read/write flows through FastAPI with constant-time SHA-256 session Bearer token verification (`AccessContext`).
3. **Ephemeral Media & PII Protection:** Voice recordings are processed strictly in memory (`persisted_recording=False`), unmasked 12-digit Aadhaar numbers and banking PIN/OTP patterns are rejected (`422`), and `DELETE /api/v1/sessions/{id}` cascades across all session-owned subcollections.
4. **Publication Gates:** Citizen-facing endpoints only surface `REVIEWED_DISCOVERY` and `WORKFLOW_READY` schemes—strictly excluding `DRAFT`, `STALE`, `ARCHIVED`, expired, and `is_synthetic=True` records.

---

## Complete Codebase Summary

```text
.
├── frontend/
│   ├── src/
│   │   ├── api/                 # Typed REST clients (session, speech, discovery, eligibility, schemes, documents, plans, conversation, application)
│   │   ├── components/          # ui, layout, LanguageSelectionModal, VoiceRecorder, AudioPlayer, QuestionCard, SchemeCard, DocumentChecklist, TaskChecklist, StageAssistant, pwa
│   │   ├── pages/               # 8 pages (NeedIntake, LanguageSelect, Eligibility, SchemeDetail, ApplicationGuide, DocumentResolution, ReadinessReview, FollowUp)
│   │   ├── i18n/                # 7-locale dictionaries (en-IN, hi-IN, mr-IN, bn-IN, te-IN, ta-IN, gu-IN)
│   │   ├── state/               # SessionContext, PwaContext, usePwaLifecycle
│   │   └── utils/               # Regional-script voiceAnswerParser, safeUrl external-link sanitizer
│   └── tests/                   # 16 Vitest UI/unit test suites (27 tests)
├── backend/
│   ├── app/
│   │   ├── api/v1/              # 10 FastAPI routers (health, sessions, speech, discovery, eligibility, schemes, documents, plans, conversation, application)
│   │   ├── services/            # 16 services (question_bank, questionnaire, eligibility, retrieval, scheme_details, document_checks, dependency_graph, planner, orchestrator, grounding, speech, llm, application_readiness, session_service, shortlist, rate_limit)
│   │   ├── ingestion/           # SafeHttpFetcher (allowlist/robots/CAPTCHA guard), HTML/PDF extractors, normalizer, validator, publisher
│   │   ├── repositories/        # Lazy Firebase Admin SDK manager, FirestoreRepository, ValidatedFirestoreStore
│   │   ├── schemas/             # Strict Pydantic v2 contracts (ConfigDict(extra="forbid"))
│   │   ├── security/            # AccessContext, Bearer token verification, rate limiting, PII masking
│   │   └── config.py            # Env-driven Settings with SecretStr isolation & fail-closed checks
│   └── tests/                   # 73 unit tests + 25 integration tests
├── data/
│   ├── reviewed/                # 100 human-approved schemes (20 per domain: 90 REVIEWED_DISCOVERY + 10 WORKFLOW_READY)
│   ├── workflows/               # 10 complete end-to-end eligibility + document + step workflow bundles
│   ├── document_services/       # 5 prerequisite authority bundles (15 deduplicated services, 45 document types)
│   ├── sources/manifest.json    # Official allowlisted government portal registry (100 sources)
│   ├── qr/                      # Verified HTTPS QR assets
│   └── fixtures/                # Isolated synthetic test fixtures
├── docs/screenshots/            # 9 Marathi mobile & desktop application screenshots
├── scripts/                     # HTTPS preview lifecycle, catalogue validation/import, E2E runner & QR generator
└── e2e/                         # Playwright real-browser end-to-end test suite
```

### Curated Catalogue Coverage (`100` Implemented → `350` Schemes & `100` Services Target)

| Sector / Domain | Current Reviewed | Target | Deep `WORKFLOW_READY` Workflows Included |
| :--- | :---: | :---: | :--- |
| **Social Welfare (`social_welfare`)** | 20 | 50 | Shravan Bal Seva Rajya Nivruttivetan Yojana, Sanjay Gandhi Niradhar Anudan Yojana |
| **Energy & EV (`energy_ev`)** | 20 | 50 | PM Surya Ghar: Muft Bijli Yojana, PM E-DRIVE Scheme |
| **Finance & Banking (`finance_banking`)** | 20 | 50 | Pradhan Mantri Jan Dhan Yojana (PMJDY), Pradhan Mantri MUDRA Yojana (PMMY) |
| **Education (`education`)** | 20 | 50 | MahaDBT Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti, PM-USP Central Sector Scholarship |
| **Women Empowerment (`women_empowerment`)** | 20 | 50 | Mukhyamantri Majhi Ladki Bahin Yojana, Pradhan Mantri Matru Vandana Yojana (PMMVY 2.0) |
| **Agriculture & Rural (`agriculture_rural`)** | *Planned* | 50 | PM-KISAN, PM Fasal Bima Yojana (target expansion) |
| **Healthcare & Public Insurance (`healthcare_insurance`)** | *Planned* | 50 | Ayushman Bharat PM-JAY, Maharashtra CMRF (target expansion) |
| **Total Schemes** | **100** | **350** | **10 Implemented → 14+ Target Workflows** |
| **Government Services** | **15** (prereq) | **100** | **Prerequisite document issuance + independent citizen discovery (target expansion)** |

---

## Local Setup & Execution

### Prerequisites

- **Node.js** 20+ and **npm**
- **Python** 3.11+ (tested on Python 3.14)
- **Firebase CLI** (`npm install -g firebase-tools`) + **Java JDK/JRE** (for local Firestore Emulator)

### 1. Environment Configuration (No Hardcoded Secrets)

Copy `.env.example` to `.env` in the repository root:

```powershell
Copy-Item .env.example .env
```

Set your local values in `.env`:

- **Firestore Emulator (Local Development):** `FIREBASE_PROJECT_ID=demo-codeclash-2026`, `FIRESTORE_EMULATOR_HOST=127.0.0.1:8088`, `DEMO_MODE=true`
- **Live Cloud Firestore (Production Runtime):** `FIREBASE_PROJECT_ID=codeclash-rvb-2026`, `GOOGLE_APPLICATION_CREDENTIALS=<path-to-service-account-json>`, `DEMO_MODE=false` (never set `FIRESTORE_EMULATOR_HOST`)
- **AI & Speech Providers (Server-Only):** `LLM_PROVIDER=sarvam`, `SARVAM_API_KEY=<your-sarvam-key>`, optional `GEMINI_API_KEY=<your-gemini-key>`
- **Frontend Public Config:** `VITE_API_BASE_URL=http://localhost:8000`, `VITE_DEFAULT_LOCALE=mr-IN`

> Never commit `.env`, service-account JSON keys, or place server API keys in `VITE_*` variables.

### 2. Install and Run

```powershell
# One-time setup
cd backend; python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt; cd ..
cd frontend; npm ci; cd ..

# Terminal 1 - database emulator
firebase emulators:start --only firestore --project demo-codeclash-2026

# Terminal 2 - load the 100 schemes into the emulator, then start the backend
$env:FIREBASE_PROJECT_ID="demo-codeclash-2026"; $env:FIRESTORE_EMULATOR_HOST="127.0.0.1:8088"
backend\.venv\Scripts\python.exe scripts\ensure_emulator_catalogue.py
cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

# Terminal 3 - frontend at http://localhost:5173
cd frontend; npm run dev
```

### 3. Verification & Catalogue Scripts

```powershell
# Backend unit tests (73 passed)
cd backend; .\.venv\Scripts\python.exe -m pytest tests\unit -v

# Backend emulator integration tests (20 passed, 5 opt-in live skipped)
firebase emulators:exec --only firestore --project demo-codeclash-2026 "python -m pytest backend/tests/integration -v"

# Frontend TypeScript check, Vitest suite (27 passed) & PWA production build
cd frontend; npm run typecheck; npx vitest run; npm run build

# Validate all 100 reviewed scheme bundles & dry-run Firestore import
python scripts\validate_catalogue.py
python scripts\import_catalogue.py --dry-run

# Full Playwright E2E suite in isolated Firestore Emulator (2 passed)
firebase emulators:exec --only firestore --project demo-jansetu-ai "powershell -ExecutionPolicy Bypass -File scripts\run_e2e_emulator.ps1"
```

## Team

| Member | Role |
| :--- | :--- |
| **Ruturaj Bhome** | Team Leader |
| **Akhilesh Dhumal** | Developer |
