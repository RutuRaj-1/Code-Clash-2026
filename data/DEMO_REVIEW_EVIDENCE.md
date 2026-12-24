# JANSETU AI 2.0 — Prioritized Demo Workflow Evidence for Human Review

This dossier presents field-level evidence for **3 priority demonstration workflows** (all 3 verified HTTP 200 against official government portals during Prompt 13 live checks) so an authorized human reviewer can explicitly approve them prior to transactional publication into `codeclash-rvb-2026`.

> **Governance Gate:** None of these records are published yet (`0 / 350` schemes, `0 / 100` services). Publication requires explicit human approval via `CataloguePublicationService`.

## 1. `sch_sw_shravan_bal` — Shravan Bal Seva Rajya Nivruttivetan Yojana (Maharashtra)
- **Sector:** `social_welfare`
- **Official Source:** `https://sjsa.maharashtra.gov.in/` (Social Justice & Special Assistance Dept, Govt of Maharashtra — HTTP 200 verified)
- **Verified Rules (`rule_shravan_bal_elig`):**
  - `residency_state == "MH"`
  - `age >= 65`
  - `annual_household_income_inr <= 21000`
- **Benefit:** Monthly pension INR `1,500` (`cash_transfer`)
- **Prerequisite Services (`data/services/`):** Income Certificate, Age/Domicile Proof, Bank Account Seeding

## 2. `sch_fb_pm_jan_dhan` — Pradhan Mantri Jan Dhan Yojana (PMJDY)
- **Sector:** `finance_banking`
- **Official Source:** `https://pmjdy.gov.in/` (Dept of Financial Services, Govt of India — HTTP 200 verified)
- **Verified Rules (`rule_pm_jan_dhan_elig`):**
  - `nationality == "IN"`
  - `age >= 10` (minors 10+ with guardian/basic BSBDA rules)
- **Benefit:** Zero-balance Basic Savings Bank Deposit Account (BSBDA), RuPay Debit Card with INR `2,00,000` accidental cover (accounts opened post 28.08.2018), up to INR `10,000` overdraft for eligible households (informational only; bank approval applies)
- **Prerequisite Services:** Officially Valid Document (OVD) / e-KYC

## 3. `sch_hc_pmjay` — Ayushman Bharat Pradhan Mantri Jan Arogya Yojana (AB PM-JAY)
- **Sector:** `healthcare_insurance`
- **Official Source:** `https://beneficiary.nha.gov.in/` (National Health Authority, Govt of India — HTTP 200 verified)
- **Verified Rules (`rule_pmjay_elig`):**
  - SECC-2011 / state-linked eligibility OR `age >= 70` (Ayushman Vaya Vandana senior citizen extension)
- **Benefit:** Cashless secondary & tertiary hospitalization cover up to INR `5,00,000` per family per year at empanelled hospitals (informational only; no diagnosis or guaranteed claim approval)
- **Prerequisite Services:** Ayushman Card e-KYC & Family ID Verification
