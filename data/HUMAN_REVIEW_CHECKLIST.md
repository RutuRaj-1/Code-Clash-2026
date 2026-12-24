# Prioritized Human-Review Checklist

All `350` schemes and `100` services are currently in `DRAFT` (`verification_status=PENDING`). Promote records to `REVIEWED_DISCOVERY` or `WORKFLOW_READY` **only** after a human reviewer verifies the official source evidence and records an explicit `ReviewDecisionInput`.

## Priority 1 — 14 Core Workflow Schemes (`WORKFLOW_READY` Candidates)

| Priority | Scheme ID | Portal URL | Automated Live Fetch Status | Reviewer Action Required |
|---:|---|---|---|---|
| P1 | `sch_sw_shravan_bal` | https://sjsa.maharashtra.gov.in/ | `fetched` (HTTP 200) | Verify INR 1,500/month & age 65+ / INR 21k income rule |
| P1 | `sch_sw_sanjay_gandhi_niradhar` | https://sjsa.maharashtra.gov.in/ | `fetched` (HTTP 200) | Verify INR 21k / INR 50k Divyang income rule |
| P1 | `sch_fb_pm_jan_dhan` | https://pmjdy.gov.in/ | `fetched` (HTTP 200) | Verify INR 2L RuPay cover & INR 10k OD rule |
| P1 | `sch_edu_pm_usp_csss` | https://scholarships.gov.in/ | `fetched` (HTTP 200) | Verify 80th percentile, INR 4.5L cap, NSP OTR |
| P1 | `sch_we_pmmvy` | https://pmmvy.wcd.gov.in/ | `fetched` (HTTP 200) | Verify INR 5k/6k 2nd girl child & exclusions |
| P1 | `sch_ag_rwbcis_pmfby` | https://pmfby.gov.in/ | `fetched` (HTTP 200) | Verify 2%/1.5%/5% cap & MH e-Pik Pahani |
| P1 | `sch_hc_pmjay` | https://beneficiary.nha.gov.in/ | `fetched` (HTTP 200) | Verify INR 5L cover & 70+ Vaya Vandana |
| P1 | `sch_edu_mahadbt_rcsm` | https://mahadbt.maharashtra.gov.in/ | `blocked_captcha` | Human browser check: verify INR 8L & CAP rule |
| P1 | `sch_ev_pm_surya_ghar` | https://www.pmsuryaghar.gov.in/ | `inaccessible` (403) | Human browser check: verify INR 30k/60k/78k slabs |
| P1 | `sch_ev_pm_e_drive` | https://pmedrive.heavyindustries.gov.in/ | `inaccessible` (Timeout) | Human browser check: verify 31 Mar 2028 & exclusions |
| P1 | `sch_fb_pm_mudra` | https://www.mudra.org.in/ | `inaccessible` (ConnectError) | Human browser check: verify Tarun Plus INR 20L |
| P1 | `sch_we_ladki_bahin` | https://ladakibahin.maharashtra.gov.in/ | `inaccessible` (403) | Human browser check: verify 21–65 & INR 2.5L |
| P1 | `sch_ag_pm_kisan` | https://pmkisan.gov.in/ | `inaccessible` (ConnectError) | Human browser check: verify INR 6k & exclusions |
| P1 | `sch_hc_mh_cmrf` | https://cmrf.maharashtra.gov.in/ | `inaccessible` (ConnectError) | Human browser check: verify INR 1.6L & hospital list |

## Priority 2 — 100 Distinct Government Services (`WORKFLOW_READY` / `REVIEWED_DISCOVERY`)
- Verify fees, processing timelines, and official URLs across all `100` services in `data/services/*.json`.

## Priority 3 — Remaining 336 Discovery Schemes (`REVIEWED_DISCOVERY`)
- Verify sector-by-sector (`social_welfare`, `energy_ev`, `finance_banking`, `education`, `women_empowerment`, `agriculture_rural`, `healthcare_insurance`) before running `CataloguePublicationService.publish_entity(..., explicit_human_approval=True)`.
