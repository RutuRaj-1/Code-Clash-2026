# JANSETU — End-to-End Vercel & Firebase Deployment Guide

> **Before pointing production at `codeclash-rvb-2026`:** Verify whether `codeclash-rvb-2026` already holds prior records in an incompatible schema. Either use a fresh Firebase project (recommended) or export/clear prior records with explicit authorization before importing the `100` reviewed schemes.

---

## 1. End-to-End Architecture on Vercel (Single-Project Deployment)

JANSETU is pre-configured to deploy **both the React PWA frontend and the FastAPI backend** in a single Vercel project using same-origin `/api/*` routing:

- **Frontend PWA:** Built from `frontend/` (`npm ci && npm run build` → `frontend/dist`) with security headers, Workbox offline shell caching, and `no-cache` headers on `/sw.js`, `/registerSW.js`, and `/index.html`.
- **FastAPI Serverless Backend ([api/index.py](api/index.py)):** Exposes `backend/app/main.py` at `/api/*` via [vercel.json](vercel.json) and root [requirements.txt](requirements.txt). Because frontend and backend share the exact same `https://<your-project>.vercel.app` origin, **no cross-origin CORS configuration is required**.
- **Cloud Firestore:** Accessed server-side only through `firebase-admin` using `FIREBASE_SERVICE_ACCOUNT_JSON` (inline JSON secret env var — no mounted file needed on Vercel).

---

## 2. Step-by-Step End-to-End Vercel Deployment

### Step 1 — Deploy Firestore Rules & Indexes

Deploy deny-by-default rules ([firestore.rules](firestore.rules)) and `15` compound indexes ([firestore.indexes.json](firestore.indexes.json)) to your target Firebase project (e.g., `codeclash-rvb-2026` or a clean Firebase project):

```powershell
firebase login --reauth
firebase deploy --only firestore:rules,firestore:indexes --project <your-firebase-project-id>
```

### Step 2 — Import the 100 Reviewed Schemes into Cloud Firestore

From your local terminal (with `GOOGLE_APPLICATION_CREDENTIALS` pointing to your target project's service-account JSON and `FIRESTORE_EMULATOR_HOST` unset):

```powershell
$env:FIREBASE_PROJECT_ID = "<your-firebase-project-id>"
$env:GOOGLE_APPLICATION_CREDENTIALS = "<path-to-service-account.json>"
$env:ALLOW_LIVE_CATALOGUE_IMPORT = "1"
python scripts/import_catalogue.py --execute --stats
```

### Step 3 — Import Project on Vercel & Configure Environment Variables

1. Go to [vercel.com/new](https://vercel.com/new) and import `RutuRaj-1/Code-Clash-2026` (`main` branch).
2. Keep **Root Directory** as `.` (repository root) so Vercel automatically reads [vercel.json](vercel.json), [api/index.py](api/index.py), and [requirements.txt](requirements.txt).
3. Add these **Environment Variables** in Vercel Project Settings (**Production**):

| Variable | Value | Visibility |
| :--- | :--- | :--- |
| `APP_ENV` | `production` | Server-only |
| `DEMO_MODE` | `false` | Server-only |
| `DEFAULT_LOCALE` | `mr-IN` | Server-only |
| `VOICE_ENABLED` | `true` | Server-only |
| `OCR_ENABLED` | `false` | Server-only |
| `FIREBASE_PROJECT_ID` | `<your-firebase-project-id>` | Server-only |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Full single-line contents of your Firebase Admin service-account JSON | **Secret (Server-only)** |
| `FRONTEND_ORIGINS` | `https://<your-project>.vercel.app` | Server-only |
| `LLM_PROVIDER` | `sarvam` | Server-only |
| `SARVAM_API_KEY` | Your Sarvam AI API key | **Secret (Server-only)** |
| `SARVAM_STT_MODEL` | `saaras:v4` | Server-only |
| `SARVAM_TTS_MODEL` | `bulbul:v4-flash` | Server-only |
| `SARVAM_CHAT_MODEL` | `sarvam-105b` | Server-only |
| `GEMINI_API_KEY` | Your Gemini API key (optional fallback) | **Secret (Server-only)** |
| `GEMINI_CHAT_MODEL` | `gemini-3.5-flash-lite` | Server-only |
| `VITE_API_BASE_URL` | *(leave empty for same-origin `/api/v1/*` on Vercel)* | Frontend public |
| `VITE_PUBLIC_APP_URL` | `https://<your-project>.vercel.app` | Frontend public |
| `VITE_DEFAULT_LOCALE` | `mr-IN` | Frontend public |

> **Security Rule:** Never prefix `SARVAM_API_KEY`, `GEMINI_API_KEY`, or `FIREBASE_SERVICE_ACCOUNT_JSON` with `VITE_`. Never set `FIRESTORE_EMULATOR_HOST` in production.

4. Click **Deploy** (or run `npx vercel --prod` from the repository root).

---

## 3. Post-Deployment Verification

1. **API & Firestore Health Probe:**
   ```powershell
   Invoke-RestMethod "https://<your-project>.vercel.app/api/v1/health?probe=true"
   ```
   Confirm `"status": "ok"`, `"firestore_connected": true`, `"firestore_auth_mode": "service_account"`, and `"sarvam_configured": true`.
2. **End-to-End Citizen Flow:**
   - Open `https://<your-project>.vercel.app`, select **मराठी / हिन्दी / English**, accept consent, test **Dictate** / text discovery, complete `/eligibility`, open `/schemes`, `/documents`, `/apply`, `/review`, and `/follow-up`.
3. **Generate Production PWA QR Code:**
   ```powershell
   node scripts/generate_pwa_qr.mjs https://<your-project>.vercel.app
   ```

---

## 4. Vercel Platform Limits & Container Alternative

- **Payload & Timeout Limits on Vercel:** Vercel Serverless enforces a `4.5 MB` request body limit and `10s` (Hobby) / `60s` (Pro) execution timeout.
- **Alternative Container Backend ([backend/Dockerfile](backend/Dockerfile)):** If you need `> 4.5 MB` uploads or long-running voice/LLM turns without Hobby timeouts, deploy [backend/Dockerfile](backend/Dockerfile) on **Google Cloud Run** or **Render**, set `VITE_API_BASE_URL=https://<your-backend-url>` on Vercel, and keep `FRONTEND_ORIGINS=https://<your-project>.vercel.app` on the backend.
