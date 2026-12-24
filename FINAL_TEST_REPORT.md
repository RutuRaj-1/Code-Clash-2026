# JANSETU AI 2.0 — Final Test Report

**Date:** 2026-12-24  
**Scope:** Full backend, frontend, PWA, knowledge base validation, and isolated E2E verification.

## 1. Test Execution Summary

| Suite / Check | Environment | Passed | Failed | Skipped | Duration |
|---|---|---:|---:|---:|---|
| Backend `pytest` (`backend/tests`) | Firebase Firestore Emulator (`demo-codeclash-2026`) | 52 | 0 | 0 | 4.15s |
| Frontend `vitest run` (`frontend/tests`) | jsdom + React Testing Library | 11 | 0 | 0 | 2.57s |
| Frontend `tsc -b --noEmit && vite build` | Node / Vite 6.2.0 | Pass (0 errors) | 0 | 0 | 0.96s |
| `scripts/validate_catalogue.py` | Local JSON KB (`data/`) | Pass (450 records) | 0 | 0 | <1s |
| `scripts/import_catalogue.py --dry-run --stats --report-coverage` | Local KB + Emulator | Pass (0 errors) | 0 | 0 | <1s |

## 2. Live Provider Verification (Bounded)
- **Sarvam STT (`saaras:v4`, `codemix`) & TTS (`bulbul:v3`, `mp3`):** Passed across all 7 configured locales (`en-IN`, `hi-IN`, `mr-IN`, `bn-IN`, `ta-IN`, `te-IN`, `gu-IN`).
- **Sarvam LLM (`sarvam-105b-conversations`):** Passed on Marathi-English combined intent extraction (`COMBINED_NEED`, `MH`) and grounded Marathi copilot explanation.
- **Gemini (`gemini-3.5-flash-lite`):** Passed on intent extraction (`SCHEME_DISCOVERY`, `energy_ev`, `MH`) and multimodal PDF readability check (`unreadable` on blank synthetic PDF).

## 3. Knowledge Base Audit Counts
- **Schemes:** `350 / 350` across `7` sectors (`50` per sector), `0` duplicates, all in `DRAFT` (`0` published).
- **Government Services:** `100 / 100` distinct services, all in `DRAFT` (`0` published).
- **Detailed Workflows:** `14 / 14` (`7` sector files × `2` workflows) validated and evaluated deterministically.
- **Sources & Versions:** `450` official sources + `450` source versions (`PENDING` human review).
