# JANSETU AI 2.0 — Consolidated Knowledge Base Report

**Generated:** 2026-12-24  
**Status:** `DRAFT` (All `350` schemes and `100` services remain in `DRAFT` pending explicit human reviewer approval; zero fabricated approvals)

## 1. Executive Summary

| Metric | Curated Count | Target | Audit Result |
|---|---:|---:|---|
| Government Schemes | 350 | 350 | `0` shortfall, `0` duplicates |
| Sectors Covered | 7 | 7 | `50` schemes per sector |
| Distinct Government Services | 100 | 100 | `0` shortfall, `0` duplicates |
| Detailed Workflow Bundles | 14 | 14 | `2` per sector |
| Official Source Records | 450 | — | `450` immutable `SourceVersion`s |
| Document Types / Groups | 38 / 23 | — | All foreign-key refs valid |
| Prerequisite Dependency Edges | 41 | — | `0` cycles detected |
| Synthetic Records in Production Data | 0 | 0 | `is_synthetic=false` across `data/` |

## 2. Sector-Wise Scheme Coverage

| Sector ID | Sector Name | Curated (`DRAFT`) | Target | Detailed Workflows (2 per sector) |
|---|---|---:|---:|---|
| `social_welfare` | Social Welfare & Senior Citizen Support | 50 | 50 | `sch_sw_shravan_bal`, `sch_sw_sanjay_gandhi_niradhar` |
| `energy_ev` | Energy & Electric Mobility | 50 | 50 | `sch_ev_pm_surya_ghar`, `sch_ev_pm_e_drive` |
| `finance_banking` | Finance, Banking & Credit | 50 | 50 | `sch_fb_pm_jan_dhan`, `sch_fb_pm_mudra` |
| `education` | Education & Scholarships | 50 | 50 | `sch_edu_mahadbt_rcsm`, `sch_edu_pm_usp_csss` |
| `women_empowerment` | Women & Child Empowerment | 50 | 50 | `sch_we_ladki_bahin`, `sch_we_pmmvy` |
| `agriculture_rural` | Agriculture & Rural Development | 50 | 50 | `sch_ag_pm_kisan`, `sch_ag_rwbcis_pmfby` |
| `healthcare_insurance` | Healthcare & Public Insurance | 50 | 50 | `sch_hc_pmjay`, `sch_hc_mh_cmrf` |

## 3. 100-Service Catalogue Breakdown

- **Social Welfare & Identity Prerequisites (4):** Aaple Sarkar Income, Domicile, UDID Card, UIDAI Aadhaar Update.
- **Energy & EV Services (4):** MSEDCL Net Metering, Vahan EV Registration, MSEDCL Agri Solar Pump, PMUY LPG e-KYC.
- **Finance & Banking Services (4):** Udyam Registration, PAN Card, JanSamarth Credit Portal, CKYC/Bank e-KYC.
- **Education & Skill Services (18):** NSP OTR, MahaDBT Profile, Caste, Caste Validity, NCL, EWS, NPCI Mapper, DigiLocker Marksheet, APAAR ID, CET Cell CAP, Gap Affidavit, Institute Bonafide, MSBSHSE Migration, NAD/ABC, SIDH, NATS/NAPS, PM-Vidyalaxmi, Minority Self-Declaration.
- **Women Empowerment Services (10):** Ladki Bahin Portal, PMMVY Anganwadi MCP, Marriage Reg, Birth Cert CRS, Widow/Destitute Verification, UMED SHG Reg, Sakhi OSC, Helpline 181, MAVIM CMRC, SHe-Box.
- **Agriculture & Rural Services (20):** Mahabhulekh 7/12, e-Mutation Ferfar, SVAMITVA Property Card, Bhu-Naksha, AgriStack Farmer ID, MahaDBT Farmer, PM-KISAN eKYC, e-NAM Mandi, e-Pik Pahani, PMFBY Loss Intimation, FPO Reg, Soil Health Card, Water Testing, Input Dealer Licence, Nursery Accreditation, PGS-India Organic, Seed Testing, MGNREGA Job Card, Bharat Pashudhan, ReALCraft Fisheries.
- **Healthcare & Public Health Services (20):** ABHA ID, PM-JAY/Vaya Vandana Card, MJPJAY Aarogyamitra, ESIC e-Pehchan, PM-JAY Hospital Finder, ORS OPD, Jan Aushadhi Locator, e-RaktKosh, U-WIN Vaccination, Ni-kshay TB, ABDM PHR Locker, CMRF MH Portal, RAN Hospital Referral, Medical Fitness Cert, Birth/Death MCCD Slip, Tele-MANAS 14416, eSanjeevani OPD, Dial-108 Ambulance, NOTTO Donor Pledge, ZTCC Transplant Registry.
- **General Citizen & Civil Services (20):** Passport Seva, Voter ID EPIC, Driving Licence Sarathi, Senior Citizen Card MH, Death Cert CRS, Legal Heir/Varas MH, Gazette Name Change MH, Solvency Cert MH, Namuna 8 Extract, Rent Agreement e-Reg IGR, IGR Index-II Search, Vahan RC Transfer, Ration Card RCMS Update, Municipal Water Connection, Mahaswayam Employment, Police Clearance PCC, CPGRAMS Grievance, Aaple Sarkar Grievance, RTI Online, Maharashtra RTS Appeal.

## 4. Live Official-Source Verification Summary (14 Priority Workflows)

Non-bypassing live HTTP verification (`scripts/verify_live_sources.py`) against the 14 priority workflow portals:
- **`fetched` (HTTP 200 with live SHA-256):** `7` (`pmfby.gov.in`, `scholarships.gov.in`, `pmjdy.gov.in`, `beneficiary.nha.gov.in`, `sjsa.maharashtra.gov.in` × 2, `pmmvy.wcd.gov.in`)
- **`blocked_captcha` (never bypassed):** `1` (`mahadbt.maharashtra.gov.in`)
- **`inaccessible` (403/timeout/connect error):** `6` (`pmkisan.gov.in`, `pmsuryaghar.gov.in`, `pmedrive.heavyindustries.gov.in`, `mudra.org.in`, `cmrf.maharashtra.gov.in`, `ladakibahin.maharashtra.gov.in`)
- **Remaining 436 sources:** Retained in `verification_status=PENDING` (`curated_checksum_pending_live_snapshot`) for human review and scheduled re-verification.
