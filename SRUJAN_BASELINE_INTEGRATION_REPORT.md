# SRUJAN Baseline Integration Report

**Date:** 25 December 2026 · **Merged to `main`:** yes, commit `c572db2`

## 1. Provenance

| | |
|---|---|
| Source | `RutuRaj-1/SRUJAN_2026_VARY`, commit `ad88fef89f5e53d9fe16439d0d99503d20dbc58c` |
| Source written | 18–19 December 2026, for SRUJAN 2026 (PS28) |
| Destination | `RutuRaj-1/Code-Clash-2026` |
| Code Clash commit before import | `779a7d141c6ec4b823132286010caffd92df2528` |
| Method | `git archive` of the source commit into a separate Git worktree. The source `.git` was not copied |

This is existing work, not code written in the Code Clash build window (10:00 on 24 December to 10:00 on 25 December 2026). The Round 2 rules prohibit project code written before that window, so **this application should not be submitted to Round 2 without written approval from the organisers**.

### Consolidation

| Commit | Contents |
|---|---|
| `779a7d1` | Last pushed Code Clash 2.0 version |
| `b7b7d91` | Code Clash 2.0 with final language-review edits |
| `555bbca` | SRUJAN import |
| `c572db2` | Merge into `main`; conflicts resolved in favour of the import |

The temporary integration and backup branches were removed after the merge. History was not rewritten.

## 2. Migrated files

The source commit has 452 tracked files; 433 were imported (13 of them, older reports, under `docs/srujan-baseline/`). All 100 files under `frontend/src` and 70 of 71 under `backend/app` are byte-identical apart from line endings.

| Area | Files |
|---|---:|
| `frontend/src` (27 component and 9 page `.tsx` files) | 100 |
| `backend/app` | 71 |
| Backend tests | 37 |
| Frontend tests | 16 |
| `data` | 137 |
| `scripts` | 14 |

### Changes made after import

| File | Change | Reason |
|---|---|---|
| `backend/app/config.py`, `.env*.example` | Gemini model is now `gemini-3.5-flash-lite` | `gemini-2.5-flash` returns 404 for new keys, so the fallback silently failed |
| `e2e/tests/journeys.spec.ts` | Button names updated | Tests were already stale at the source commit: its last eligibility redesign (`daeb7ee`) renamed the button |
| `backend/tests/integration/test_llm_and_discovery_live.py` | Uses the app's own database connection | Test was already stale at the source commit: it bypassed the 5-minute catalogue cache added in `4277ec8` |
| `scripts/import_catalogue.py` | `--execute` refuses live Firestore unless `ALLOW_LIVE_CATALOGUE_IMPORT=1` | Protect existing live records |
| `scripts/seed_e2e_emulator.py`, `scripts/ensure_emulator_catalogue.py` | Accept only `demo-*` projects | Protect every live project, not just one |
| `.firebaserc`, environment templates, two test files, checklist generator and checklist | Old project ID replaced | Point to `codeclash-rvb-2026` |
| `.gitignore` | Extra credential patterns | Keep Code Clash protections |
| README, context, BUILD_STATUS, Deployment, Project | Updated for this branch | Accuracy |

### Excluded

- Not in the source commit, so never copied: `.git`, `.env`, Firebase Admin key, emulator exports, logs, `node_modules`, virtual environments, builds.
- `.agents/` (17 files, tracked in the source): AI-assistant tooling, not part of the product.
- `docs/screenshots/pwa-qr.png`: pointed to a temporary SRUJAN link.
- `Srujan_Team_VARY.pptx.pdf`: the pitch deck for the other competition.
- Older reports moved to `docs/srujan-baseline/` with a "historical" notice.

## 3. Frontend routes

| Route | Page |
|---|---|
| `/`, `/need` | Voice-first workspace and discovery |
| `/eligibility` | Adaptive questionnaire |
| `/schemes` | Shortlist, comparison and details |
| `/apply` | Application roadmap |
| `/documents` | Checklist and prerequisite resolution |
| `/review` | Readiness review |
| `/follow-up` | Submission tracking |
| anything else | Redirects to `/` |

## 4. Backend API (`/api/v1`)

| Area | Endpoints |
|---|---|
| Health | `GET /health`, `GET /health/qr` |
| Sessions | `POST /sessions`, `GET`/`PATCH`/`DELETE /sessions/{session_id}` |
| Speech | `POST /speech/transcribe`, `POST /speech/synthesize` |
| Discovery | `POST /discovery/search` |
| Conversation | `POST /conversation/message`, `GET /conversation/history` |
| Eligibility | `GET /eligibility/questions`, `POST /eligibility/answers`, `POST /eligibility/evaluate` |
| Schemes | `GET /schemes/shortlist`, `POST /schemes/select`, `GET /schemes/{scheme_id}/details` |
| Documents | `GET /documents/requirements`, `GET /documents/resolution`, `POST /documents/check`, `POST /documents/ocr-extract` |
| Plans | `GET /plans/current`, `POST /plans/generate`, `PATCH /plans/{plan_id}/tasks/{task_id}` |
| Application | `GET /application/readiness`, `GET /application/status`, `POST /application/submission`, `POST /application/status-events` |

## 5. Test results

| Check | Result |
|---|---|
| Backend unit tests | 73 passed |
| Backend integration tests in isolated emulators | 20 passed, including all 10 workflows end to end; 5 opt-in live tests skipped by default |
| Live AI tests with real keys | 4 passed: Sarvam speech, Sarvam and Gemini intent, seven-language intent, live discovery with an emulator database. The Gemini and discovery tests failed before the fixes in section 2 |
| Frontend Vitest | 27 passed in 16 files |
| TypeScript check, Vite and PWA build | Passed |
| Playwright journeys | First run 0 of 2 (stale button names); 2 of 2 after the fix |
| Catalogue validation | 100 records, 0 errors, 0 duplicates |
| Language files | 727 keys in each of 7 languages; none missing, extra or empty; placeholders match |

## 6. Comparison with the original

The migrated build and the existing SRUJAN build ran side by side against one emulator backend holding all 100 schemes.

- Page text and final URL matched on 8 of 9 addresses tested, and all seven languages matched on `/schemes`.
- On `/apply`, the two builds listed the same step's prerequisites in a different order. The page code is identical and each build had its own session, so this is probably order that varies by session in the original. The cause was not confirmed.
- Six screenshot pairs (home, eligibility and schemes, at phone and desktop width) were pixel-identical.
- No horizontal overflow at 375, 768 or 1280 px, no page errors and no server errors. The service worker registered in both.

## 7. Credential and database isolation

- No credential files, keys or `.env` files are in the commit; a pattern scan found only a fake key in a unit test.
- The original SRUJAN folder was not modified and its Firebase project was not contacted.
- The live `codeclash-rvb-2026` database was not contacted. All database tests used local `demo-jansetu-ai` emulators.
- Guards were tested with `codeclash-rvb-2026` as the target: the import and both seed scripts refused.
- The old project ID remains only in `docs/srujan-baseline/`.

## 8. Remaining limitations

1. **Not compatible with current live data.** An offline check of the Code Clash 2.0 data files found 0 of 350 scheme records and 0 of 450 source versions valid under this schema, with 13 collection names shared. Do not point this backend at it before roadmap phase 1.
2. Not deployed; no public link.
3. The live Firestore smoke test was not run because it writes to the live database.
4. Microphone recording was tested with simulated audio, not a real microphone. No physical phone was tested.
5. 80 of the 100 schemes are marked as awaiting a live source snapshot, and all were approved under one generic reviewer ID.
6. Bengali, Telugu, Tamil and Gujarati still show the original machine-translation notice. The recent language review covered the Code Clash text, not these dictionaries.
7. Reading text from photos needs Tesseract installed on the server; PDFs work without it.
8. Changes written to the database outside the running app can take up to 5 minutes to appear, because of the catalogue cache.
9. `e2e/playwright.config.ts` expects one specific installed Chromium version on Windows.

## 9. Preserved Code Clash work

Available in Git history at `779a7d1`: 350 schemes in 7 sectors, 100 government services, 14 workflows, service discovery pages, Gemini photo and PDF reading, offline public catalogue, publication governance, conditional rules and deployment files. The plan for bringing them in is in [CODECLASH_INTEGRATION_ROADMAP.md](CODECLASH_INTEGRATION_ROADMAP.md).
