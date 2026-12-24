# JANSETU AI 2.0 — Final Record-Specific Approval Checklist

> **Governance Gate:** All records remain in `DRAFT` (`0 / 350` schemes, `0 / 100` services published).  
> **Competition Recommendation:** Prioritize **`sch_sw_shravan_bal`** as the single fully verified `WORKFLOW_READY` demonstration workflow, while keeping `sch_fb_pm_jan_dhan` and `sch_hc_pmjay` as `REVIEWED_DISCOVERY` (informational guidance) or in `DRAFT` until bank/NHA portal checks are completed.

---

## Priority 1 (`WORKFLOW_READY` Candidate) — `sch_sw_shravan_bal`
- **Scheme:** Shravan Bal Seva Rajya Nivruttivetan Yojana (Maharashtra)
- **Official Source:** `https://sjsa.maharashtra.gov.in/` (HTTP 200 verified)
- **Verified Rules & Disputed-Boundary Safety:**
  - `residency_state == "MH"` AND `residency_years_mh >= 15` AND `age >= 65`
  - `is_bpl == True` OR (`family_annual_income_inr < 21000` -> `PASS`, `family_annual_income_inr == 21000` -> **`UNKNOWN`** until `disputed_income_threshold_verified` is confirmed, `> 21000` -> `FAIL`).
- **Linked Services:**
  - `svc_aaple_sarkar_domicile_cert` (`ISSUES`, Mandatory)
  - `svc_aaple_sarkar_income_cert` (`ISSUES`, Conditional when `is_bpl == False`)
  - `svc_uidai_aadhaar_update` (`CORRECTS`, Conditional **only** when `aadhaar_mismatch_or_update_needed == True`)

---

## Priority 2 (`REVIEWED_DISCOVERY` / Optional) — `sch_fb_pm_jan_dhan` & `sch_hc_pmjay`
- **`sch_fb_pm_jan_dhan` (`https://pmjdy.gov.in/`):**
  - Requires `residency_country == "IN"` AND `is_unbanked == True` AND (`age >= 18` adult OR `10..17` with `bank_allows_independent_minor == True` OR `< 18` with `has_guardian_kyc == True`).
  - Includes `PAN` or `Form 60` (`dg_fb_pmjdy_pan_or_form60`) and conditional RuPay/overdraft disclosures.
- **`sch_hc_pmjay` (`https://beneficiary.nha.gov.in/`):**
  - Separate pathways: Standard (`in_secc_or_eligible_ration_card == True` AND `nha_beneficiary_portal_verified == True`) OR `age >= 70` (Ayushman Vaya Vandana).
  - Mandatory ABHA dependency removed; `svc_abha_health_id` is strictly optional.

---

## Explicit Approval Decision (Reply to Authorize Publication)
- **Approve Priority 1 (`sch_sw_shravan_bal` + `svc_aaple_sarkar_domicile_cert`, `svc_aaple_sarkar_income_cert`, `svc_uidai_aadhaar_update`) as `WORKFLOW_READY`?** `[ YES / NO ]`
- **Your `reviewer_id`:** `________________`
