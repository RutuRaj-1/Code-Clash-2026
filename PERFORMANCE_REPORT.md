# JANSETU AI 2.0 — Performance Report

**Date:** 2026-12-24

## 1. Frontend Production Bundle (Measured `vite build`)
| Asset | Raw Size | Gzipped Size |
|---|---:|---:|
| `dist/index.html` | 1.25 kB | 0.57 kB |
| `dist/assets/index-*.css` | 18.97 kB | 4.73 kB |
| `dist/assets/vendor-react-*.js` | 43.55 kB | 15.50 kB |
| `dist/assets/vendor-i18n-*.js` | 68.01 kB | 22.77 kB |
| `dist/assets/index-*.js` (Need Intake shell) | 298.03 kB | 89.44 kB |
| Lazy route chunks (8 routes) | 4.11–11.46 kB each | 1.55–3.77 kB each |

## 2. Bandwidth & Firestore Read Optimizations
- **Route-Level Code Splitting:** All secondary routes (`/schemes`, `/schemes/:id`, `/services`, `/services/:id`, `/eligibility`, `/documents`, `/apply`, `/follow-up`) load lazily via `React.lazy`.
- **Debounced Search & Pagination:** `250ms` debounce + `limit=20` pagination with `"Load More"` on `/schemes` and `/services`.
- **Client-Side Media Compression:** `compressImageIfNeeded` resizes images >1400px and compresses to JPEG `0.8` before upload; voice recorder caps bitrate at `24 kbps` and duration at `28s`.
- **Firestore Read Efficiency:** `BoundedCatalogueCache` (60s TTL, max 512 entries) caches public catalogue reads (`get_doc` / `get_docs`) to minimize Firestore read operations.

## 3. Test Suite Execution Timings (Measured)
- Full 52-test backend suite in Firestore Emulator: `4.15s`.
- Full 11-test frontend Vitest suite: `2.57s`.
- Production `tsc -b --noEmit && vite build`: `0.96s`.
