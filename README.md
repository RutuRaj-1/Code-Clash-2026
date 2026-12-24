# JANSETU AI 2.0 — From Voice to Entitlements

**Code Clash 2026 — AI for Bharat**

JANSETU AI 2.0 is a mobile-first, multilingual conversational application copilot for Indian government schemes and prerequisite citizen services. Built as a modular monorepo with a **React + TypeScript + Vite + Tailwind** frontend and a **FastAPI + Pydantic** backend backed by **Firebase Cloud Firestore** (configured in Prompt 02).

## Architecture Capacity

- **350 Government Schemes** across **7 Sectors** (50 target schemes per sector):
  1. Social Welfare & Senior Citizen Support (`social_welfare`)
  2. Energy & Electric Mobility (`energy_ev`)
  3. Finance, Banking & Credit (`finance_banking`)
  4. Education & Scholarships (`education`)
  5. Women & Child Empowerment (`women_empowerment`)
  6. Agriculture & Rural Development (`agriculture_rural`)
  7. Healthcare & Public Insurance (`healthcare_insurance`)
- **100 Distinct Government Services** (issuance, renewal, correction, verification, and portal-assisted prerequisite workflows)
- **7 Supported Locales:** `en-IN`, `hi-IN`, `mr-IN`, `bn-IN`, `te-IN`, `ta-IN`, `gu-IN`

## Monorepo Structure

```text
CodeClash2026/
├── backend/              # FastAPI + Pydantic v2 API, domain taxonomy, services, repositories, pytest suite
├── frontend/             # React 19 + TypeScript + Vite + Tailwind v4 shell, API client, Vitest suite
├── data/                 # Modular sector schemes, prerequisite services, and source manifests
├── firebase.json         # Firestore emulator & rules configuration
├── firestore.rules       # Deny-by-default client rules (Admin SDK access only)
├── firestore.indexes.json
├── .env.example          # Placeholder-only environment template
├── context.md            # Master implementation context (JANSETU AI 2.0)
├── Design.md             # Civic Conversational Minimalism design tokens & UI rules
└── BUILD_STATUS.md       # 25-prompt implementation tracker & verification log
```

## Quick Start (Prompt 01 Foundation)

### 1. Environment
Copy `.env.example` to `.env` when needed. Prompt 01 runs with zero external credentials.

### 2. Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Health check: `GET http://127.0.0.1:8000/api/v1/health`

Run backend smoke tests:
```bash
cd backend
python -m pytest -v
```

### 3. Frontend (React + Vite + Tailwind)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. The Vite dev server proxies `/api/*` to `http://127.0.0.1:8000`.

Run frontend tests & production build:
```bash
cd frontend
npm test
npm run build
```
