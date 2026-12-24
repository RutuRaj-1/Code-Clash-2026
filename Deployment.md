# JANSETU AI 2.0 — Deployment Guide (`codeclash-rvb-2026`)

## 1. Prerequisites
- Firebase project: `codeclash-rvb-2026`
- Server-side service account JSON (`GOOGLE_APPLICATION_CREDENTIALS`, gitignored)
- Server-side `SARVAM_API_KEY` and `GEMINI_API_KEY` (never exposed to frontend)
- Explicit `AUTHORIZED_REVIEWER_IDS` for human-controlled publication

## 2. Firestore Rules & Indexes
```bash
firebase deploy --only firestore:rules,firestore:indexes --project codeclash-rvb-2026
```
- `firestore.rules` enforces deny-by-default (`allow read, write: if false;`) so all reads/writes flow through the FastAPI Admin SDK backend.
- `firestore.indexes.json` deploys 10 compound indexes for sector/status/session queries.

## 3. Human-Reviewed Catalogue Publication
1. Reviewers verify evidence in `data/HUMAN_REVIEW_CHECKLIST.md`.
2. Promote approved records using `CataloguePublicationService` (`explicit_human_approval=True`) and `scripts/import_catalogue.py --execute`.
3. Verify published counts (`REVIEWED_DISCOVERY` / `WORKFLOW_READY`) before opening citizen traffic.

## 4. Backend (FastAPI HTTPS)
1. Configure production `.env` from `.env.production.example` (`APP_ENV=production`, `FIRESTORE_EMULATOR_HOST=""`).
2. Start behind HTTPS (e.g. Cloud Run / Render / Railway):
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8080
   ```
3. Verify health probe: `GET /api/v1/health?probe=true`.

## 5. Frontend PWA (Firebase Hosting)
```bash
cd frontend
VITE_API_BASE_URL="https://your-backend-https-url" npm run build
cd ..
firebase deploy --only hosting --project codeclash-rvb-2026
```
- `firebase.json` configures SPA rewrites (`** -> /index.html`) for all 7 citizen routes (`/`, `/schemes`, `/services`, `/eligibility`, `/documents`, `/apply`, `/follow-up`).
