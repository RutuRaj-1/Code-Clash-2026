# Code Clash 2.0 → SRUJAN Baseline: Integration Roadmap

Nothing in this roadmap has been started. All Code Clash 2.0 code and data is in Git history at commit `779a7d1`, with the final language-review edits in `b7b7d91`. To view it: `git worktree add ../codeclash-2.0 b7b7d91`.

## Rules for every phase

1. Add capability beside the baseline; do not replace a baseline component with a smaller one.
2. Keep all baseline tests passing, and add tests for the new capability.
3. Work in the emulator first. Live writes need explicit authorization.
4. Code Clash drafts stay drafts until a named person has reviewed them.

## Why this is a port, not a merge

Both backends use collections with the same names (for example `schemes`) but different record shapes.

| Concept | SRUJAN baseline | Code Clash 2.0 |
|---|---|---|
| Scheme | `SchemeDoc` + `SchemeVersionDoc` + `SchemeLocalizationDoc` | One `Scheme` record with embedded translations |
| Category | `primary_domain_id`, 5 values | `sector`, 7 values |
| Name | `official_name`, `aliases` | `title.translations` |
| Source link | `source_version_ids`, `SourceVersionDoc` | `sources` + `source_versions`, different fields |
| Rules | Discriminated AST with coverage levels | `RuleNode` AST |

## Phases

| # | Improvement | Code Clash source | Work in the baseline | Done when |
|---|---|---|---|---|
| 1 | Live-data compatibility | `backend/app/schemas/catalogue.py` | Choose separate collection names, a separate database, or a one-time converter. Back up existing live records first. | Existing published records remain readable and unchanged |
| 2 | Seven sectors | `backend/app/domain/taxonomy.py` | Extend `DomainSlug` in `schemas/enums.py`, `llm.py`, `retrieval.py`, `publisher.py`, frontend `types/enums.ts`, `NeedIntakePage`, `HowItWorksModal`, and all seven dictionaries | Agriculture and healthcare queries route correctly in all languages |
| 3 | 350 schemes | `data/schemes/`, `data/sources/`, `data/source_versions/` | Write a converter to baseline draft records. Remove duplicates: a name comparison found about 63 of the 100 SRUJAN schemes closely match a Code Clash scheme | Converter validates with 0 errors; every converted record is `DRAFT` |
| 4 | 14 workflows and conditional rules | `data/eligibility_rules/`, `document_groups/`, `prerequisite_edges/` | Convert rules to the baseline AST. Eight or more overlap existing workflows: compare rules field by field, including the disputed ₹21,000 income boundary | Each workflow has pass, fail and unknown tests |
| 5 | 100 government services and `/services` pages | `data/services/`, `ServicesDiscoveryPage`, `ServiceDetailPage` | Extend `PrerequisiteServiceDoc`; add service endpoints and pages in the Civic Azure design with full translations | Services are searchable without starting a scheme journey |
| 6 | Photo and PDF reading with Gemini | `document_intelligence_service.py` | Add as an opt-in extraction engine behind the existing confirmation step. The baseline promises images are never sent to external AI, so consent text must change first | Consent, masking and prompt-injection tests pass; local extraction still works |
| 7 | Offline public catalogue | `utils/offlineCache.ts`, `public/sw.js` | Add a Workbox runtime rule for public catalogue requests only. The baseline currently has no public catalogue endpoint | No session, answer or document data is ever cached |
| 8 | Publication governance | `services/publication.py` | Bring over the reviewer allowlist and maximum source age into `ingestion/publisher.py` | Unlisted reviewers cannot publish |
| 9 | Helper checklist sharing | `planner_service.py` (`get_helper_share_summary`) | Add endpoint and button on `/apply` | Shared text contains no personal facts |
| 10 | Deployment | `render.yaml`, `Deployment.md` | Adapt environment names to baseline settings | Hosted app completes one journey |

**Suggested order:** 1 → 2 → 3 → 4 → 5. Phases 6–9 are independent once phase 1 is decided.
