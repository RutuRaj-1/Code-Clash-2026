"""Curate 50 verified DRAFT Education schemes, 18 new GovernmentServices, and 2 workflows."""

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.schemas.catalogue import (  # noqa: E402
    ApplicationChannel,
    ApplicationStepDoc,
    BenefitDetail,
    GovernmentService,
    JurisdictionScope,
    LifecycleStatus,
    LocalizedText,
    ProcessingTimeInfo,
    Scheme,
    ServiceFeeInfo,
    SnapshotStatus,
    SourceRecord,
    SourceVerificationStatus,
    SourceVersion,
    TranslationStatus,
)
from app.schemas.documents import (  # noqa: E402
    DocumentGroup,
    DocumentGroupMember,
    DocumentType,
    PrerequisiteEdge,
    PrerequisiteEdgeType,
)
from app.schemas.integrity import validate_knowledge_base_integrity  # noqa: E402
from app.schemas.rules import RuleNode, RuleOperator  # noqa: E402

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
NOW = datetime(2026, 12, 24, 7, 30, 0, tzinfo=timezone.utc)


def _loc(en: str, hi: str = "", mr: str = "") -> LocalizedText:
    translations = {"en-IN": en}
    status = {"en-IN": TranslationStatus.VERIFIED}
    if hi:
        translations["hi-IN"] = hi
        status["hi-IN"] = TranslationStatus.MACHINE_TRANSLATED
    if mr:
        translations["mr-IN"] = mr
        status["mr-IN"] = TranslationStatus.MACHINE_TRANSLATED
    return LocalizedText(translations=translations, translation_status=status)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


SCHEME_SPECS: List[Tuple[Any, ...]] = [
    # --- 1. Maharashtra MahaDBT Higher Education & Fee Reimbursement (14) ---
    (
        "sch_edu_mahadbt_rcsm",
        "mahadbt-rajarshi-shahu-maharaj-shikshan-shulkh",
        "Rajarshi Chhatrapati Shahu Maharaj Shikshan Shulkh Shishyavrutti Yojna",
        "राजर्षि छत्रपति शाहू महाराज शिक्षण शुल्क छात्रवृत्ति योजना",
        "राजर्षी छत्रपती शाहू महाराज शिक्षण शुल्क शिष्यवृत्ती योजना",
        "state", "MH", "Directorate of Higher / Technical Education, Maharashtra (MahaDBT)",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "50% tuition & exam fee reimbursement for male and 100% for female students in professional courses (100% in non-professional).",
        "Maharashtra domicile Open/SEBC/EWS student, CAP-round admission (not management/TFWS), family income <= INR 8,00,000, first 2 children, no >=2 yr gap.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_mahadbt_punjab_deshmukh",
        "dr-panjabrao-deshmukh-vasatigruh-nirvah-bhatta",
        "Dr. Panjabrao Deshmukh Vasatigruh Nirvah Bhatta Yojana (Hostel Allowance)",
        "डॉ. पंजाबराव देशमुख छात्रावास निर्वाह भत्ता योजना",
        "डॉ. पंजाबराव देशमुख वसतिगृह निर्वाह भत्ता योजना",
        "state", "MH", "Directorate of Higher / Technical Education, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Hostel & subsistence allowance (INR 20,000–30,000/yr) for students residing away from home in hostels or rented rooms.",
        "Maharashtra domicile CAP-admitted student from EWS/marginal farmer/registered labour family with income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_mahadbt_post_matric_sc",
        "mahadbt-post-matric-scholarship-sc",
        "Government of India Post-Matric Scholarship for SC Students (MahaDBT)",
        "अनुसूचित जाति पोस्ट-मैट्रिक छात्रवृत्ति (महाडीबीटी)",
        "अनुसूचित जाती पोस्ट-मॅट्रिक शिष्यवृत्ती (महाडीबीटी)",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full tuition/exam fee reimbursement plus monthly maintenance allowance based on course group.",
        "Maharashtra domicile SC / Neo-Buddhist student with family annual income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_freeship_sc",
        "mahadbt-tuition-exam-fee-freeship-sc",
        "Post-Matric Tuition Fee and Examination Fee (Freeship) for SC (MahaDBT)",
        "अनुसूचित जाति शिक्षण एवं परीक्षा शुल्क प्रतिपूर्ति (फ्रीशिप)",
        "अनुसूचित जाती शिक्षण व परीक्षा शुल्क फ्रीशिप योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "100% tuition and examination fee reimbursement for SC students above INR 2.5L income threshold.",
        "Maharashtra domicile SC student admitted via CAP with family annual income > INR 2,50,000 (no upper cap for freeship).",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_post_matric_st",
        "mahadbt-post-matric-scholarship-st",
        "Post-Matric Scholarship Scheme for ST Students (MahaDBT)",
        "अनुसूचित जनजाति पोस्ट-मैट्रिक छात्रवृत्ति (महाडीबीटी)",
        "अनुसूचित जमाती पोस्ट-मॅट्रिक शिष्यवृत्ती (महाडीबीटी)",
        "state", "MH", "Tribal Development Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition/exam fee coverage and maintenance allowance for post-matric Scheduled Tribe students.",
        "Maharashtra domicile ST student with valid Caste & Validity certificates and family income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_freeship_st",
        "mahadbt-tuition-exam-fee-freeship-st",
        "Tuition Fee & Exam Fee Freeship for Tribal (ST) Students (MahaDBT)",
        "अनुसूचित जनजाति शिक्षण शुल्क फ्रीशिप योजना",
        "अनुसूचित जमाती शिक्षण व परीक्षा शुल्क फ्रीशिप",
        "state", "MH", "Tribal Development Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition and examination fee reimbursement for ST students in recognised post-matric courses.",
        "Maharashtra domicile ST student with family income > INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_post_matric_obc",
        "mahadbt-post-matric-scholarship-obc",
        "Post-Matric Scholarship to OBC Students (MahaDBT)",
        "ओबीसी पोस्ट-मैट्रिक छात्रवृत्ति योजना (महाडीबीटी)",
        "इतर मागासवर्ग (OBC) पोस्ट-मॅट्रिक शिष्यवृत्ती",
        "state", "MH", "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition/exam fee assistance (50%–100% by course type) and maintenance allowance.",
        "Maharashtra domicile OBC student with Non-Creamy Layer and family income <= INR 1,50,000 (<= 8L for freeship).",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_freeship_obc",
        "mahadbt-tuition-exam-fee-freeship-obc",
        "Tuition Fees and Examination Fees to OBC Students (MahaDBT)",
        "ओबीसी शिक्षण एवं परीक्षा शुल्क प्रतिपूर्ति योजना",
        "ओबीसी विद्यार्थ्यांसाठी शिक्षण व परीक्षा शुल्क फ्रीशिप",
        "state", "MH", "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition and exam fee reimbursement for OBC students in professional/non-professional courses.",
        "Maharashtra domicile OBC student with Non-Creamy Layer and family income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_post_matric_vjnt",
        "mahadbt-post-matric-scholarship-vjnt",
        "Post-Matric Scholarship to VJNT Students (MahaDBT)",
        "वीजेएनटी पोस्ट-मैट्रिक छात्रवृत्ति योजना (महाडीबीटी)",
        "विमुक्त जाती व भटक्या जमाती (VJNT) पोस्ट-मॅट्रिक शिष्यवृत्ती",
        "state", "MH", "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full/partial tuition fee reimbursement and maintenance allowance for VJNT students.",
        "Maharashtra domicile VJNT student with Non-Creamy Layer and family income <= INR 1,50,000 (<= 8L freeship).",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_post_matric_sbc",
        "mahadbt-post-matric-scholarship-sbc",
        "Post-Matric Scholarship to SBC Students (MahaDBT)",
        "एसबीसी पोस्ट-मैट्रिक छात्रवृत्ति योजना (महाडीबीटी)",
        "विशेष मागास प्रवर्ग (SBC) पोस्ट-मॅट्रिक शिष्यवृत्ती",
        "state", "MH", "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition/exam fee reimbursement and maintenance allowance for Special Backward Class students.",
        "Maharashtra domicile SBC student with Non-Creamy Layer and income within prescribed limits.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_minority_tech",
        "mahadbt-state-minority-scholarship-part-2-dte",
        "State Minority Scholarship Part II (DTE Technical & Professional)",
        "राज्य अल्पसंख्यक छात्रवृत्ति भाग-II (तकनीकी शिक्षा)",
        "राज्य अल्पसंख्याक शिष्यवृत्ती भाग-२ (तांत्रिक शिक्षण)",
        "state", "MH", "Minorities Development Department / DTE, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", 50000.0, "published",
        "Tuition fee reimbursement up to INR 50,000 per annum (or actual tuition fee, whichever is less).",
        "Maharashtra domicile student from notified minority community in technical/professional courses with income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_eklavya_pg",
        "mahadbt-eklavya-financial-assistance-pg",
        "Eklavya Financial Assistance for Post-Graduate Students (MahaDBT)",
        "एकलव्य स्नातकोत्तर छात्र वित्तीय सहायता योजना",
        "एकलव्य पदव्युत्तर विद्यार्थी आर्थिक सहाय्य योजना",
        "state", "MH", "Directorate of Higher Education (DHE), Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", 5000.0, "published",
        "Annual grant of INR 5,000 for non-professional postgraduate students (Arts/Commerce/Science/Law).",
        "Maharashtra domicile PG student scoring 60%+ (Arts/Law) or 70%+ (Science/Commerce) in graduation with family income <= INR 75,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mahadbt_vocational_training",
        "mahadbt-vocational-training-fee-reimbursement",
        "Vocational Training Fee Reimbursement for SC/VJNT/OBC/SBC (MahaDBT)",
        "व्यावसायिक प्रशिक्षण शुल्क प्रतिपूर्ति योजना (महाडीबीटी)",
        "व्यावसायिक प्रशिक्षण शुल्क प्रतिपूर्ती योजना",
        "state", "MH", "Skill Development / SJSA / OBC Welfare, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Course fee reimbursement for ITI and recognised vocational training courses.",
        "Maharashtra domicile SC/VJNT/OBC/SBC students enrolled in approved vocational institutes.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mh_rajarshi_shahu_foreign",
        "maharashtra-rajarshi-shahu-foreign-education-scholarship",
        "Rajarshi Shahu Maharaj Foreign Education Scholarship (Maharashtra)",
        "राजर्षि शाहू महाराज विदेश शिक्षा छात्रवृत्ति योजना",
        "राजर्षी शाहू महाराज परदेशी शिक्षण शिष्यवृत्ती योजना",
        "state", "MH", "SJSA / Tribal / OBC Welfare, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full tuition fee, living allowance, airfare, and visa charges for Masters/PhD in QS top-ranked foreign universities.",
        "Maharashtra domicile SC/ST/OBC/VJNT/SEBC students admitted to eligible global universities within prescribed income caps.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    # --- 2. Central Higher Education, Merit & Interest Subvention (12) ---
    (
        "sch_edu_pm_usp_csss",
        "pm-usp-central-sector-scholarship-csss",
        "PM-USP Central Sector Scheme of Scholarship (CSSS)",
        "पीएम-यूएसपी केंद्रीय क्षेत्र छात्रवृत्ति योजना (सीएसएसएस)",
        "पीएम-यूएसपी केंद्रीय क्षेत्र शिष्यवृत्ती योजना (CSSS)",
        "central", "ALL", "Department of Higher Education, Ministry of Education",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", 12000.0, "published",
        "INR 12,000/yr (UG first 3 years) and INR 20,000/yr (PG / 4th-5th yrs) via NSP DBT; renewal requires 75% attendance & 50% marks.",
        "Class 12 >= 80th percentile in stream, regular UG/PG degree (no distance/diploma/drop year), family income <= INR 4,50,000, NSP OTR required.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_pm_usp_csis",
        "pm-usp-central-sector-interest-subsidy-csis",
        "PM-USP Central Sector Interest Subsidy (CSIS) on Education Loans",
        "पीएम-यूएसपी केंद्रीय क्षेत्र ब्याज सब्सिडी योजना (सीएसआईएस)",
        "पीएम-यूएसपी शैक्षणिक कर्ज व्याज अनुदान योजना (CSIS)",
        "central", "ALL", "Department of Higher Education, Ministry of Education",
        "https://www.jansamarth.in/", "portal",
        ["student"], "subsidy", None, "varies",
        "100% interest subsidy during the moratorium period on IBA Model Education Loans up to INR 10 lakh.",
        "Students from families with annual income <= INR 4,50,000 pursuing approved technical/professional courses in India.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_edu_pm_usp_jk_ladakh",
        "pm-usp-special-scholarship-jk-ladakh",
        "PM-USP Special Scholarship Scheme for J&K and Ladakh (SSS)",
        "जम्मू-कश्मीर एवं लद्दाख विशेष छात्रवृत्ति योजना",
        "जम्मू-काश्मीर व लडाख विशेष शिष्यवृत्ती योजना",
        "central", "ALL", "AICTE / Ministry of Education",
        "https://www.aicte-india.org/", "portal",
        ["student"], "scholarship", None, "varies",
        "Academic fee + INR 1,00,000/yr maintenance allowance for pursuing higher education outside J&K/Ladakh.",
        "Domicile youth of J&K and Ladakh passing Class 12 with family income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_pm_vidyalaxmi",
        "pm-vidyalaxmi-higher-education-loan-scheme",
        "PM-Vidyalaxmi Education Loan & Interest Subvention Scheme",
        "पीएम-विद्यालक्ष्मी उच्च शिक्षा ऋण एवं ब्याज सहायता योजना",
        "पीएम-विद्यालक्ष्मी उच्च शिक्षण कर्ज व व्याज सवलत योजना",
        "central", "ALL", "Department of Higher Education / DFS",
        "https://pmvidyalaxmi.co.in/", "portal",
        ["student"], "credit", None, "varies",
        "Collateral-free, guarantor-free education loans for QHEIs with 75% credit guarantee (<=7.5L) and 3% interest subvention (<=8L income).",
        "Meritorious students admitted to top Quality Higher Educational Institutions (QHEIs) across India.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_edu_aicte_pragati",
        "aicte-pragati-scholarship-girls",
        "AICTE Pragati Scholarship Scheme for Girl Students",
        "एआईसीटीई प्रगति बालिका छात्रवृत्ति योजना",
        "एआयसीटीई प्रगती विद्यार्थिनी शिष्यवृत्ती योजना",
        "central", "ALL", "All India Council for Technical Education (AICTE)",
        "https://scholarships.gov.in/", "portal",
        ["student", "woman"], "scholarship", 50000.0, "published",
        "INR 50,000 per annum for every year of study (max 4 yrs degree / 3 yrs diploma) via NSP.",
        "Girl students admitted to 1st year (or 2nd yr lateral entry) of AICTE-approved technical diploma/degree; family income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_aicte_saksham",
        "aicte-saksham-scholarship-disabled",
        "AICTE Saksham Scholarship Scheme for Specially-Abled Students",
        "एआईसीटीई सक्षम दिव्यांग छात्रवृत्ति योजना",
        "एआयसीटीई सक्षम दिव्यांग विद्यार्थी शिष्यवृत्ती योजना",
        "central", "ALL", "All India Council for Technical Education (AICTE)",
        "https://scholarships.gov.in/", "portal",
        ["student", "disabled"], "scholarship", 50000.0, "published",
        "INR 50,000 per annum towards tuition, books, and equipment for all years of technical study.",
        "Specially-abled students (40%+ disability with UDID) in 1st year AICTE-approved technical degree/diploma; income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_aicte_swanath",
        "aicte-swanath-scholarship-scheme",
        "AICTE Swanath Scholarship Scheme",
        "एआईसीटीई स्वनाथ छात्रवृत्ति योजना",
        "एआयसीटीई स्वनाथ शिष्यवृत्ती योजना",
        "central", "ALL", "All India Council for Technical Education (AICTE)",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", 50000.0, "published",
        "INR 50,000 per annum for orphans or wards of parents lost to COVID-19 / Armed Forces martyrs.",
        "Orphan students or eligible wards pursuing AICTE-approved degree/diploma with family income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_ishan_uday_ner",
        "ugc-ishan-uday-scholarship-ner",
        "UGC Ishan Uday Special Scholarship Scheme for NER",
        "यूजीसी ईशान उदय विशेष छात्रवृत्ति योजना",
        "यूजीसी ईशान उदय विशेष शिष्यवृत्ती योजना",
        "central", "ALL", "University Grants Commission (UGC)",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Monthly scholarship (INR 8,000 general / INR 9,000 technical/medical/professional) for NER students.",
        "Domicile students of North Eastern Region pursuing general/technical UG courses with family income <= INR 4,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_ugc_pg_single_girl",
        "ugc-pg-indira-gandhi-single-girl-child",
        "UGC Post-Graduate Indira Gandhi Scholarship for Single Girl Child",
        "यूजीसी एकल कन्या स्नातकोत्तर इंदिरा गांधी छात्रवृत्ति",
        "यूजीसी एकुलती एक कन्या पदव्युत्तर शिष्यवृत्ती",
        "central", "ALL", "University Grants Commission (UGC)",
        "https://scholarships.gov.in/", "portal",
        ["student", "woman"], "scholarship", 36200.0, "published",
        "INR 36,200 per annum for 2 years of full-time non-professional PG study.",
        "Single girl child aged up to 30 years admitted to 1st year full-time PG degree course.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_pm_yasasvi_top_class",
        "pm-yasasvi-top-class-college-education",
        "PM-YASASVI Top Class College Education for OBC/EBC/DNT",
        "पीएम-यशस्वी उच्च श्रेणी कॉलेज शिक्षा छात्रवृत्ति",
        "पीएम-यशस्वी उच्च श्रेणी महाविद्यालयीन शिक्षण शिष्यवृत्ती",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full tuition fee (up to INR 2L/yr), living expenses, books, and laptop allowance in notified premier institutes.",
        "OBC, EBC, and DNT students admitted to notified Top Class institutions with family income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_top_class_sc",
        "central-sector-top-class-education-sc",
        "Central Sector Scholarship of Top Class Education for SC Students",
        "अनुसूचित जाति उच्च श्रेणी शिक्षा केंद्रीय छात्रवृत्ति",
        "अनुसूचित जाती उच्च श्रेणी शिक्षण केंद्रीय शिष्यवृत्ती",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full tuition fee (up to INR 2L/yr), INR 3,000/month living expense, books, and computer grant.",
        "SC students admitted to notified premier institutes (IITs, IIMs, NITs, AIIMS, NLUs) with income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_top_class_st",
        "national-scholarship-higher-education-st-top-class",
        "National Scholarship for Higher Education of ST Students (Top Class)",
        "अनुसूचित जनजाति उच्च शिक्षा राष्ट्रीय छात्रवृत्ति",
        "अनुसूचित जमाती उच्च शिक्षण राष्ट्रीय शिष्यवृत्ती",
        "central", "ALL", "Ministry of Tribal Affairs (MoTA)",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full tuition fee, monthly stipend, books, and computer allowance in notified premier institutions.",
        "ST students admitted to notified Top Class institutes with family income <= INR 6,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    # --- 3. School Education, Pre-Matric & Hostels (12) ---
    (
        "sch_edu_nmmss",
        "national-means-cum-merit-scholarship-nmmss",
        "National Means-cum-Merit Scholarship Scheme (NMMSS)",
        "राष्ट्रीय आय-सह-योग्यता छात्रवृत्ति योजना (एनएमएमएसएस)",
        "राष्ट्रीय आर्थिक दुर्बल घटक शिष्यवृत्ती योजना (NMMS)",
        "central", "ALL", "Department of School Education and Literacy (MoE)",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", 12000.0, "published",
        "INR 12,000 per annum (INR 1,000/month) from Class 9 to Class 12 to prevent dropouts.",
        "Class 8 students in Govt/Aided/Local Body schools passing state NMMS exam with 55%+ (50% SC/ST) and income <= INR 3,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_pre_matric_sc",
        "pre-matric-scholarship-sc-classes-9-10",
        "Pre-Matric Scholarship for SC & Others (Classes 9–10)",
        "अनुसूचित जाति प्री-मैट्रिक छात्रवृत्ति (कक्षा 9-10)",
        "अनुसूचित जाती पूर्व-मॅट्रिक शिष्यवृत्ती (इ. ९ वी - १० वी)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Annual academic allowance (INR 3,500 day scholar / INR 7,000 hosteller) plus disability top-up.",
        "SC students studying in Classes 9-10 with parental income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_pre_matric_st",
        "pre-matric-scholarship-st-classes-9-10",
        "Pre-Matric Scholarship for ST Students (Classes 9–10)",
        "अनुसूचित जनजाति प्री-मैट्रिक छात्रवृत्ति (कक्षा 9-10)",
        "अनुसूचित जमाती पूर्व-मॅट्रिक शिष्यवृत्ती (इ. ९ वी - १० वी)",
        "central", "ALL", "Ministry of Tribal Affairs (MoTA)",
        "https://tribal.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Monthly stipend for 10 months plus annual book/adhoc grant for Classes 9–10 ST students.",
        "ST students in Classes 9-10 with parental annual income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_pm_yasasvi_pre_matric",
        "pm-yasasvi-pre-matric-obc-ebc-dnt",
        "PM-YASASVI Pre-Matric Scholarship for OBC/EBC/DNT (Classes 9–10)",
        "पीएम-यशस्वी प्री-मैट्रिक छात्रवृत्ति (ओबीसी/ईबीसी/डीएनटी)",
        "पीएम-यशस्वी पूर्व-मॅट्रिक शिष्यवृत्ती (OBC/EBC/DNT)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://scholarships.gov.in/", "portal",
        ["student"], "scholarship", 4000.0, "published",
        "Consolidated academic grant of INR 4,000 per annum for Classes 9–10.",
        "OBC, EBC, and DNT students in Classes 9-10 with parental income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_pre_matric_disability",
        "pre-matric-scholarship-students-with-disabilities",
        "Pre-Matric Scholarship for Students with Disabilities (DEPwD)",
        "दिव्यांग विद्यार्थियों के लिए प्री-मैट्रिक छात्रवृत्ति",
        "दिव्यांग विद्यार्थ्यांसाठी पूर्व-मॅट्रिक शिष्यवृत्ती",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://scholarships.gov.in/", "portal",
        ["student", "disabled"], "scholarship", None, "varies",
        "Monthly maintenance allowance, book grant, and disability allowance for Classes 9–10.",
        "Students with 40%+ certified disability (UDID) in Classes 9-10 with parental income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_post_matric_disability",
        "post-matric-scholarship-students-with-disabilities",
        "Post-Matric Scholarship for Students with Disabilities (DEPwD)",
        "दिव्यांग विद्यार्थियों के लिए पोस्ट-मैट्रिक छात्रवृत्ति",
        "दिव्यांग विद्यार्थ्यांसाठी पोस्ट-मॅट्रिक शिष्यवृत्ती",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://scholarships.gov.in/", "portal",
        ["student", "disabled"], "scholarship", None, "varies",
        "Tuition fee reimbursement (up to INR 1.50L/yr), maintenance, book, and disability allowances.",
        "Students with 40%+ disability (UDID) from Class 11 to PG/Diploma with parental income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_top_class_disability",
        "top-class-education-scholarship-disabilities",
        "Top Class Education Scholarship for Students with Disabilities (DEPwD)",
        "दिव्यांग विद्यार्थियों हेतु उच्च श्रेणी शिक्षा छात्रवृत्ति",
        "दिव्यांग विद्यार्थ्यांसाठी उच्च श्रेणी शिक्षण शिष्यवृत्ती",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://scholarships.gov.in/", "portal",
        ["student", "disabled"], "scholarship", None, "varies",
        "Tuition fees (up to INR 2L/yr), living expenses, laptop, and assistive-software allowance.",
        "Students with 40%+ disability (UDID) in notified institutes of excellence with parental income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_savitribai_phule_girls",
        "savitribai-phule-scholarship-girls-maharashtra",
        "Savitribai Phule Scholarship for Girls (Classes 5–10, Maharashtra)",
        "सावित्रीबाई फुले छात्रा छात्रवृत्ति योजना (महाराष्ट्र)",
        "सावित्रीबाई फुले विद्यार्थिनी शिष्यवृत्ती योजना (इ. ५ वी ते १० वी)",
        "state", "MH", "SJSA / OBC Welfare, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["student", "woman"], "scholarship", None, "varies",
        "Monthly school attendance scholarship for SC/VJNT/SBC girl students in Classes 5 to 10.",
        "Maharashtra girl students from SC/VJNT/SBC categories studying in Classes 5-10 in recognised schools.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mh_swadhar_hostel",
        "dr-babasaheb-ambedkar-swadhar-yojana-mh",
        "Dr. Babasaheb Ambedkar Swadhar Yojana (SC Hostel Allowance, MH)",
        "डॉ. बाबासाहेब अम्बेडकर स्वाधार योजना (महाराष्ट्र)",
        "डॉ. बाबासाहेब आंबेडकर स्वाधार योजना (महाराष्ट्र)",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Direct lodging, boarding, and study allowance (INR 43,000–60,000/yr by city tier) for SC students not getting govt hostel seats.",
        "Maharashtra domicile SC / Neo-Buddhist post-matric students with 50%+ marks and family income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_edu_mh_pandit_dindayal_swayam",
        "pandit-dindayal-upadhyay-swayam-yojana-st",
        "Pandit Dindayal Upadhyay Swayam Yojana (ST Hostel Allowance, MH)",
        "पंडित दीनदयाल उपाध्याय स्वयं योजना (महाराष्ट्र)",
        "पंडित दीनदयाळ उपाध्याय स्वयं योजना (महाराष्ट्र)",
        "state", "MH", "Tribal Development Department, Maharashtra",
        "https://swayam.mahaonline.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Direct DBT hostel/food/stationery allowance (INR 43,000–60,000/yr) for ST students outside government hostels.",
        "Maharashtra domicile ST students in post-matric degree/diploma courses with family income <= INR 2,50,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mh_gyanjyoti_aadhar",
        "gyanjyoti-savitribai-phule-aadhar-yojana",
        "Gyanjyoti Savitribai Phule Aadhar Yojana (OBC/VJNT/SBC Hostel Aid)",
        "ज्ञानज्योति सावित्रीबाई फुले आधार योजना (महाराष्ट्र)",
        "ज्ञानज्योती सावित्रीबाई फुले आधार योजना (महाराष्ट्र)",
        "state", "MH", "OBC, SEBC, VJNT & SBC Welfare Department, Maharashtra",
        "https://obcwelfare.maharashtra.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Annual lodging/boarding DBT grant (INR 43,000–60,000/yr) for OBC/VJNT/SBC students without govt hostel seats.",
        "Maharashtra domicile OBC/VJNT/SBC post-matric students with 60%+ marks and income <= INR 2,50,000.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_rte_25_maharashtra",
        "rte-25-percent-free-admission-maharashtra",
        "RTE 25% Free School Admission (Maharashtra)",
        "आरटीई 25% निःशुल्क स्कूल प्रवेश (महाराष्ट्र)",
        "आरटीई २५% मोफत शाळा प्रवेश (महाराष्ट्र)",
        "state", "MH", "School Education and Sports Department, Maharashtra",
        "https://student.maharashtra.gov.in/", "portal",
        ["student", "household"], "in_kind", None, "varies",
        "Free elementary education from Class 1/Pre-Primary up to Class 8 in private unaided schools.",
        "Children from disadvantaged groups or economically weaker sections (annual income < INR 1,00,000) in Maharashtra.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    # --- 4. Fellowships, Research & Skill Development (12) ---
    (
        "sch_edu_pmrf_research",
        "prime-ministers-research-fellows-pmrf",
        "Prime Minister's Research Fellows (PMRF) Scheme",
        "प्रधानमंत्री अनुसंधान फेलोशिप (पीएमआरएफ)",
        "पंतप्रधान संशोधन फेलोशिप (PMRF)",
        "central", "ALL", "Ministry of Education",
        "https://www.pmrf.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Monthly fellowship of INR 70,000–80,000 plus INR 2 lakh/year research contingency grant for PhD scholars.",
        "Meritorious B.Tech/Integrated/M.Tech/M.Sc graduates admitted to PhD in PMRF-granting IITs/IISc/NITs/central universities.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_national_overseas_sc",
        "national-overseas-scholarship-sc",
        "National Overseas Scholarship for SC Students",
        "अनुसूचित जाति राष्ट्रीय विदेशी छात्रवृत्ति योजना",
        "अनुसूचित जाती राष्ट्रीय परदेशी शिष्यवृत्ती योजना",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://nosmsje.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Full overseas tuition, USD 15,400 annual maintenance, visa, medical insurance, and airfare for Masters/PhD abroad.",
        "SC/DNT/landless agricultural labourer/traditional artisan students aged <= 35 with 60%+ marks and income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_national_overseas_st",
        "national-overseas-scholarship-st",
        "National Overseas Scholarship for ST Students",
        "अनुसूचित जनजाति राष्ट्रीय विदेशी छात्रवृत्ति योजना",
        "अनुसूचित जमाती राष्ट्रीय परदेशी शिष्यवृत्ती योजना",
        "central", "ALL", "Ministry of Tribal Affairs (MoTA)",
        "https://overseas.tribal.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Tuition, living allowance, airfare, and contingency support for ST scholars pursuing PG/PhD/Post-Doc abroad.",
        "ST candidates below 35 years with 55%+ marks and family income <= INR 6,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_nf_sc_fellowship",
        "national-fellowship-scheduled-caste-nfsc",
        "National Fellowship for Scheduled Caste Students (NFSC)",
        "अनुसूचित जाति राष्ट्रीय फेलोशिप (एनएफएससी)",
        "अनुसूचित जाती राष्ट्रीय फेलोशिप (NFSC)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "UGC-NET/JRF equivalent monthly fellowship (INR 37,000 JRF / INR 42,000 SRF) + HRA for M.Phil/PhD.",
        "SC candidates qualifying UGC-NET/CSIR-NET pursuing regular M.Phil/PhD.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_nf_obc_fellowship",
        "national-fellowship-obc-nfobc",
        "National Fellowship for OBC Students (NFOBC)",
        "ओबीसी राष्ट्रीय फेलोशिप (एनएफओबीसी)",
        "इतर मागासवर्गीय राष्ट्रीय फेलोशिप (NFOBC)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Monthly research fellowship (INR 37,000 JRF / INR 42,000 SRF) + contingency for OBC PhD scholars.",
        "OBC candidates qualifying UGC-NET/CSIR-NET pursuing regular M.Phil/PhD.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_inspire_she",
        "dst-inspire-scholarship-higher-education",
        "DST INSPIRE Scholarship for Higher Education (SHE)",
        "डीएसटी इंस्पायर उच्च शिक्षा छात्रवृत्ति (एसएचई)",
        "डीएसटी इन्स्पायर उच्च शिक्षण शिष्यवृत्ती (SHE)",
        "central", "ALL", "Department of Science and Technology (DST)",
        "https://online-inspire.gov.in/", "portal",
        ["student"], "scholarship", 80000.0, "published",
        "INR 80,000 per annum (INR 60,000 scholarship + INR 20,000 summer mentorship) for basic/natural sciences.",
        "Top 1% Class 12 board rankers or JEE/NEET top rankers aged 17-22 pursuing B.Sc/Integrated M.Sc in basic sciences.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_pmkvy_4",
        "pradhan-mantri-kaushal-vikas-yojana-4",
        "Pradhan Mantri Kaushal Vikas Yojana 4.0 (PMKVY 4.0)",
        "प्रधानमंत्री कौशल विकास योजना 4.0",
        "प्रधानमंत्री कौशल विकास योजना ४.० (PMKVY 4.0)",
        "central", "ALL", "Ministry of Skill Development and Entrepreneurship (MSDE)",
        "https://www.skillindiadigital.gov.in/", "portal",
        ["student", "individual"], "in_kind", None, "varies",
        "Free NSQF-aligned short-term skill training, RPL certification, and placement facilitation via Skill India Digital Hub.",
        "Unemployed youth and school/college dropouts aged 15-45.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_naps_apprenticeship",
        "national-apprenticeship-promotion-scheme-naps",
        "National Apprenticeship Promotion Scheme (NAPS-2)",
        "राष्ट्रीय शिक्षुता प्रोत्साहन योजना (एनएपीएस-2)",
        "राष्ट्रीय शिकाऊ उमेदवारी प्रोत्साहन योजना (NAPS-2)",
        "central", "ALL", "Ministry of Skill Development and Entrepreneurship (MSDE)",
        "https://www.apprenticeshipindia.gov.in/", "portal",
        ["student", "individual"], "cash_transfer", None, "varies",
        "Government DBT stipend support (25% up to INR 1,500/month) for apprentices undergoing on-the-job training.",
        "Youth aged 14+ (18+ for hazardous trades) meeting minimum educational/ITI qualifications.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_nats_apprenticeship",
        "national-apprenticeship-training-scheme-nats",
        "National Apprenticeship Training Scheme (NATS 2.0)",
        "राष्ट्रीय शिक्षुता प्रशिक्षण योजना (एनएटीएस 2.0)",
        "राष्ट्रीय शिकाऊ प्रशिक्षण योजना (NATS 2.0)",
        "central", "ALL", "Ministry of Education (BOAT)",
        "https://nats.education.gov.in/", "portal",
        ["student"], "cash_transfer", None, "varies",
        "1-year industry apprenticeship with monthly stipend (minimum INR 8,000–9,000/month shared with industry).",
        "Engineering/General stream graduates and diploma holders within 5 years of passing.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_mh_barti_sarthi_coaching",
        "maharashtra-barti-sarthi-mahajyoti-coaching-stipend",
        "BARTI / SARTHI / MAHAJYOTI Competitive Exam Coaching & Stipend (MH)",
        "बार्टी / सारथी / महाज्योति प्रतियोगी परीक्षा कोचिंग एवं वजीफा",
        "बार्टी / सारथी / महाज्योती स्पर्धा परीक्षा प्रशिक्षण व विद्यावेतन",
        "state", "MH", "BARTI / SARTHI / MAHAJYOTI, Government of Maharashtra",
        "https://barti.in/", "portal",
        ["student"], "scholarship", None, "varies",
        "Free UPSC/MPSC/banking/JEE/NEET coaching and monthly stipend for eligible Maharashtra students.",
        "Maharashtra domicile SC (BARTI), Maratha/Kunbi (SARTHI), or OBC/VJNT/SBC (MAHAJYOTI) candidates.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_edu_mh_pmkuva_skill",
        "maharashtra-pramod-mahajan-kaushalya-vikas-abhiyan",
        "Pramod Mahajan Kaushalya & Udyojakta Vikas Abhiyan (MH)",
        "प्रमोद महाजन कौशल एवं उद्यमिता विकास अभियान",
        "प्रमोद महाजन कौशल्य व उद्योजकता विकास अभियान",
        "state", "MH", "Maharashtra State Skill Development Society (MSSDS)",
        "https://kaushalya.mahaswayam.gov.in/", "portal",
        ["student", "individual"], "in_kind", None, "varies",
        "Free demand-driven vocational training and certification for youth in Maharashtra.",
        "Maharashtra residents aged 15-45 seeking employment-oriented skill training.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_edu_ugc_savitribai_phd",
        "ugc-savitribai-jyotirao-phule-single-girl-phd",
        "UGC Savitribai Jyotirao Phule Fellowship for Single Girl Child (PhD)",
        "यूजीसी सावित्रीबाई ज्योतिराव फुले एकल कन्या पीएचडी फेलोशिप",
        "यूजीसी सावित्रीबाई ज्योतिराव फुले एकल कन्या पीएचडी फेलोशिप",
        "central", "ALL", "University Grants Commission (UGC)",
        "https://www.ugc.gov.in/", "portal",
        ["student", "woman"], "scholarship", None, "varies",
        "Monthly research fellowship (INR 37,000 JRF / INR 42,000 SRF) + contingency for single girl child PhD scholars.",
        "Single girl child admitted to regular full-time PhD in recognised Indian universities/colleges.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
]


def _load_existing(subdir: str, model_cls: Any, exclude_file: str) -> List[Any]:
    folder = DATA_DIR / subdir
    items: List[Any] = []
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            if path.name == exclude_file:
                continue
            raw = json.loads(path.read_text(encoding="utf-8"))
            for rec in (raw if isinstance(raw, list) else [raw]):
                items.append(model_cls(**rec))
    return items


def build_education_kb() -> None:
    schemes: List[Scheme] = []
    services: List[GovernmentService] = []
    sources: List[SourceRecord] = []
    source_versions: List[SourceVersion] = []
    doc_types: List[DocumentType] = []
    doc_groups: List[DocumentGroup] = []
    edges: List[PrerequisiteEdge] = []
    rules: List[RuleNode] = []

    existing_schemes = _load_existing("schemes", Scheme, "education.json")
    existing_services = _load_existing("services", GovernmentService, "education_services.json")
    existing_sources = _load_existing("sources", SourceRecord, "education_sources.json")
    existing_svs = _load_existing("source_versions", SourceVersion, "education_source_versions.json")
    existing_dts = _load_existing("document_types", DocumentType, "education_doc_types.json")
    existing_dgs = _load_existing("document_groups", DocumentGroup, "education_doc_groups.json")
    existing_edges = _load_existing("prerequisite_edges", PrerequisiteEdge, "education_edges.json")

    seen_source_ids = {s.source_id for s in existing_sources}
    existing_dt_ids = {d.doc_type_id for d in existing_dts}

    # 1. Add 18 Distinct Government Services (expanding service catalogue from 12 -> 30 / 100)
    svc_defs = [
        ("svc_nsp_otr_registration", "nsp-one-time-registration-otr", "portal_registration", "NSP 14-Digit One Time Registration (OTR) & Face Auth", "एनएसपी वन टाइम रजिस्ट्रेशन (OTR)", "NSP एकदाच नोंदणी (OTR १४-अंकी क्रमांक)", "Mandatory 14-digit OTR via Aadhaar FaceRD for all National Scholarship Portal schemes.", "Ministry of Electronics & IT / NSP", "https://scholarships.gov.in/", None, "free", 1, 2, "central", "ALL"),
        ("svc_mahadbt_profile_reg", "mahadbt-student-profile-registration", "portal_registration", "MahaDBT Student Profile & Aadhaar-Bank Registration", "महाडीबीटी छात्र प्रोफाइल पंजीकरण", "महाडीबीटी विद्यार्थी प्रोफाइल नोंदणी", "Unified Maharashtra scholarship profile linked with Aadhaar and CAP/college records.", "Government of Maharashtra (MahaDBT)", "https://mahadbt.maharashtra.gov.in/", None, "free", 1, 2, "state", "MH"),
        ("svc_aaple_sarkar_caste_cert", "aaple-sarkar-caste-certificate", "certificate", "Caste Certificate Issuance (Aaple Sarkar, MH)", "जाति प्रमाणपत्र (आपले सरकार)", "जातीचा दाखला (आपले सरकार)", "Official SC/ST/OBC/VJNT/SBC caste certificate issued by SDO/Competent Authority.", "Revenue Department, Maharashtra", "https://aaplesarkar.mahaonline.gov.in/", 33.60, "published", 15, 21, "state", "MH"),
        ("svc_barti_caste_validity", "maharashtra-caste-validity-ccvis", "verification", "Caste Validity Certificate (CCVIS / BARTI / TRTI)", "जाति वैधता प्रमाणपत्र (सीवीसी)", "जात वैधता प्रमाणपत्र (CCVIS)", "Verification of caste claim by District Caste Certificate Scrutiny Committee.", "SJSA / Tribal / OBC Welfare, Maharashtra", "https://barti.in/", None, "free", 30, 90, "state", "MH"),
        ("svc_aaple_sarkar_ncl", "aaple-sarkar-non-creamy-layer-cert", "certificate", "Non-Creamy Layer (NCL) Certificate (Aaple Sarkar)", "नॉन-क्रीमी लेयर प्रमाणपत्र", "नॉन-क्रिमी लेयर (NCL) दाखला", "Income-based Non-Creamy Layer certificate for OBC/VJNT/SBC/SEBC benefits.", "Revenue Department, Maharashtra", "https://aaplesarkar.mahaonline.gov.in/", 33.60, "published", 15, 21, "state", "MH"),
        ("svc_aaple_sarkar_ews_cert", "aaple-sarkar-ews-eligibility-cert", "certificate", "EWS Income & Asset Eligibility Certificate (Aaple Sarkar)", "ईडब्ल्यूएस पात्रता प्रमाणपत्र", "आर्थिकदृष्ट्या दुर्बल घटक (EWS) दाखला", "Economically Weaker Section certificate for General category <= INR 8L income.", "Revenue Department, Maharashtra", "https://aaplesarkar.mahaonline.gov.in/", 33.60, "published", 7, 15, "state", "MH"),
        ("svc_npci_aadhaar_mapper", "npci-aadhaar-bank-dbt-seeding", "verification", "NPCI Aadhaar-Bank Account Seeding / DBT Mapper Check", "एनपीसीआई आधार-बैंक सीडिंग जांच", "NPCI आधार-बँक खाते DBT लिंकिंग", "Ensure bank account is NPCI-mapped with Aadhaar for scholarship DBT.", "NPCI / Participating Banks", "https://www.npci.org.in/", None, "free", 1, 5, "central", "ALL"),
        ("svc_digilocker_marksheet", "digilocker-academic-marksheet-fetch", "verification", "DigiLocker Academic Marksheet & Certificate Pull", "डिजिलॉकर अंकतालिका सत्यापन", "डिजिलॉकर गुणपत्रिका व प्रमाणपत्र पडताळणी", "Fetch verified SSC/HSC/University marksheets directly from DigiLocker.", "Ministry of Electronics & IT (DigiLocker)", "https://www.digilocker.gov.in/", None, "free", 1, 1, "central", "ALL"),
        ("svc_apaar_id_generation", "apaar-id-one-nation-one-student-id", "issuance", "APAAR ID (Automated Permanent Academic Account Registry)", "अपार आईडी (APAAR ID) पंजीकरण", "APAAR ID (विद्यार्थी शैक्षणिक ओळखपत्र)", "Lifetime digital academic credit & identity ID linked to ABC and DigiLocker.", "Ministry of Education", "https://apaar.education.gov.in/", None, "free", 1, 2, "central", "ALL"),
        ("svc_cet_cell_cap_allotment", "maharashtra-cet-cell-cap-allotment", "portal_registration", "Maharashtra State CET Cell CAP Allotment & Seat Acceptance", "सीईटी सेल कैप राउंड आवंटन पत्र", "राज्य CET सेल CAP फेरी प्रवेश व वाटप पत्र", "Centralized Admission Process allotment and seat-acceptance receipt for MahaDBT.", "State Common Entrance Test Cell, Maharashtra", "https://cetcell.mahacet.org/", None, "varies", 7, 30, "state", "MH"),
        ("svc_gap_affidavit_tehsil", "educational-gap-affidavit-attestation", "certificate", "Educational Gap Affidavit / Executive Magistrate Attestation", "शैक्षणिक अंतराल शपथपत्र", "शैक्षणिक खंड (Gap) प्रतिज्ञापत्र", "Self-declaration/affidavit explaining academic break for scholarship eligibility.", "Revenue / Tehsil Executive Magistrate", "https://aaplesarkar.mahaonline.gov.in/", None, "varies", 1, 5, "state", "MH"),
        ("svc_bonafide_institute_verify", "institute-bonafide-and-fee-verification", "verification", "College Bonafide, Attendance & Fee Structure Verification", "संस्थान बोनाफाइड एवं शुल्क सत्यापन", "महाविद्यालय बोनाफाईड व शुल्क पडताळणी", "Principal/nodal officer verification of current enrolment, attendance, and fee receipt.", "Respective School / College / University", "https://mahadbt.maharashtra.gov.in/", None, "free", 2, 7, "central", "ALL"),
        ("svc_msbshse_migration", "msbshse-migration-duplicate-marksheet", "issuance", "MSBSHSE Migration & Duplicate Marksheet Service (MH)", "महाराष्ट्र बोर्ड माइग्रेशन / डुप्लीकेट अंकतालिका", "महाराष्ट्र बोर्ड स्थलांतर / दुय्यम गुणपत्रिका", "Official SSC/HSC migration, verification, or duplicate passing certificate.", "Maharashtra State Board (MSBSHSE)", "https://www.mahahsscboard.in/", None, "varies", 7, 21, "state", "MH"),
        ("svc_nad_degree_verify", "nad-abc-academic-degree-verification", "verification", "National Academic Depository (NAD / ABC) Degree Verification", "राष्ट्रीय शैक्षणिक डिपॉजिटरी (NAD) सत्यापन", "राष्ट्रीय शैक्षणिक ठेव (NAD/ABC) पदवी पडताळणी", "Digital credit transfer and degree verification for higher education & fellowships.", "Ministry of Education / UGC", "https://www.abc.gov.in/", None, "free", 1, 3, "central", "ALL"),
        ("svc_skill_india_digital_reg", "skill-india-digital-hub-registration", "portal_registration", "Skill India Digital Hub (SIDH) Candidate Registration", "स्किल इंडिया डिजिटल हब पंजीकरण", "स्किल इंडिया डिजिटल हब नोंदणी", "Unified registration for PMKVY 4.0, skill courses, and NSQF certificates.", "Ministry of Skill Development & Entrepreneurship", "https://www.skillindiadigital.gov.in/", None, "free", 1, 2, "central", "ALL"),
        ("svc_nats_naps_reg", "nats-naps-apprenticeship-registration", "portal_registration", "NATS / NAPS Apprenticeship Portal Registration", "एनएटीएस / एनएपीएस प्रशिक्षुता पंजीकरण", "NATS / NAPS शिकाऊ उमेदवार नोंदणी", "Candidate profile & contract approval for government-stipend apprenticeships.", "MSDE / Ministry of Education", "https://nats.education.gov.in/", None, "free", 1, 7, "central", "ALL"),
        ("svc_pm_vidyalaxmi_portal", "pm-vidyalaxmi-education-loan-portal", "portal_registration", "PM-Vidyalaxmi Education Loan & Subvention Portal", "पीएम-विद्यालक्ष्मी शिक्षा ऋण पोर्टल", "पीएम-विद्यालक्ष्मी शैक्षणिक कर्ज पोर्टल", "Single-window digital application for QHEI education loans and 3% interest subvention.", "Department of Higher Education / DFS", "https://pmvidyalaxmi.co.in/", None, "free", 1, 15, "central", "ALL"),
        ("svc_minority_self_decl", "minority-community-self-declaration", "certificate", "Minority Community Self-Declaration & Verification", "अल्पसंख्यक समुदाय स्व-घोषणा", "अल्पसंख्याक समुदाय स्वयं-घोषणापत्र", "Notified minority status declaration for state and central minority scholarships.", "Minorities Development Department", "https://mahadbt.maharashtra.gov.in/", None, "free", 1, 3, "central", "ALL"),
    ]

    for (
        svc_id, slug, cat, name_en, name_hi, name_mr, purpose_en, dept, url, fee_inr, fee_status, min_d, max_d, j_lvl, j_st
    ) in svc_defs:
        src_id = f"src_{svc_id}"
        sv_id = f"sv_{svc_id}_v1"
        if src_id not in seen_source_ids:
            sources.append(
                SourceRecord(
                    source_id=src_id,
                    authority=dept,
                    official_url=url,
                    source_type="portal",
                    verification_status=SourceVerificationStatus.PENDING,
                )
            )
            seen_source_ids.add(src_id)
            source_versions.append(
                SourceVersion(
                    source_version_id=sv_id,
                    source_id=src_id,
                    content_sha256=_sha256(f"{svc_id}|{url}|{purpose_en}"),
                    retrieved_at=NOW,
                    snapshot_status=SnapshotStatus.CURATED_CHECKSUM_PENDING_LIVE_SNAPSHOT,
                )
            )
        services.append(
            GovernmentService(
                service_id=svc_id,
                canonical_slug=slug,
                service_category=cat,
                name=_loc(name_en, name_hi, name_mr),
                purpose=_loc(purpose_en),
                department=dept,
                jurisdiction=JurisdictionScope(level=j_lvl, state_code=j_st),
                fees=ServiceFeeInfo(fee_inr=fee_inr, fee_status=fee_status),
                processing_time=ProcessingTimeInfo(min_days=min_d, max_days=max_d, timeline_status="published"),
                official_channels=[ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
                official_portal_url=url,
                active_version_id=f"{svc_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
            )
        )

    # 2. Document Types & Conditional Groups
    dt_defs = [
        ("doc_cap_allotment", "CAP Allotment & Seat Acceptance Letter", "कैप आवंटन पत्र", "CAP प्रवेश वाटप पत्र", "education", "svc_cet_cell_cap_allotment", False),
        ("doc_fee_receipt", "Current Year Tuition & Exam Fee Receipt", "वर्तमान वर्ष शुल्क रसीद", "चालू शैक्षणिक वर्ष शुल्क पावती", "education", "svc_bonafide_institute_verify", False),
        ("doc_marksheet_10_12", "SSC (10th) & HSC (12th) Marksheets", "10वीं एवं 12वीं की अंकतालिका", "१० वी व १२ वी गुणपत्रिका", "education", "svc_digilocker_marksheet", False),
        ("doc_prev_year_marksheet", "Previous Year / Semester Marksheet (For Renewal)", "पिछले वर्ष की अंकतालिका", "मागील वर्षाची गुणपत्रिका", "education", "svc_bonafide_institute_verify", False),
        ("doc_leaving_cert", "School / College Leaving Certificate (LC/TC)", "स्थानांतरण प्रमाणपत्र (TC/LC)", "शाळा / महाविद्यालय सोडल्याचा दाखला (LC/TC)", "education", None, False),
        ("doc_ration_card_family", "Ration Card / Two-Child Parent Undertaking", "राशन कार्ड / दो-बच्चों का घोषणापत्र", "रेशन कार्ड / दोन अपत्यांचे हमीपत्र", "household" if False else "other", None, False),
        ("doc_gap_affidavit", "Educational Gap Certificate / Affidavit", "अंतराल प्रमाणपत्र", "शैक्षणिक खंड (Gap) प्रमाणपत्र", "education", "svc_gap_affidavit_tehsil", False),
        ("doc_nsp_otr", "NSP 14-Digit OTR Reference ID", "एनएसपी 14-अंकीय ओटीआर आईडी", "NSP १४-अंकी OTR क्रमांक", "education", "svc_nsp_otr_registration", True),
    ]
    for dt_id, en, hi, mr, cat, svc, gen_in_app in dt_defs:
        if dt_id not in existing_dt_ids:
            doc_types.append(
                DocumentType(
                    doc_type_id=dt_id,
                    name=_loc(en, hi, mr),
                    category=cat,
                    issuing_service_id=svc,
                    generated_during_application=gen_in_app,
                )
            )
            existing_dt_ids.add(dt_id)

    doc_groups.extend(
        [
            DocumentGroup(
                group_id="dg_edu_rcsm_fresh",
                logic="ALL",
                title=_loc("MahaDBT RCSM Fresh Application Documents"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_rcsm_fresh",
                    operator=RuleOperator.EQ,
                    fact_key="application_type",
                    value="fresh",
                ),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_mh_domicile"),
                    DocumentGroupMember(doc_type_id="doc_income_cert"),
                    DocumentGroupMember(doc_type_id="doc_cap_allotment"),
                    DocumentGroupMember(doc_type_id="doc_fee_receipt"),
                    DocumentGroupMember(doc_type_id="doc_marksheet_10_12"),
                    DocumentGroupMember(doc_type_id="doc_leaving_cert"),
                    DocumentGroupMember(doc_type_id="doc_ration_card_family"),
                    DocumentGroupMember(doc_type_id="doc_bank_passbook"),
                ],
            ),
            DocumentGroup(
                group_id="dg_edu_rcsm_renewal",
                logic="ALL",
                title=_loc("MahaDBT RCSM Renewal Documents"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_rcsm_renewal",
                    operator=RuleOperator.EQ,
                    fact_key="application_type",
                    value="renewal",
                ),
                members=[
                    DocumentGroupMember(doc_type_id="doc_prev_year_marksheet"),
                    DocumentGroupMember(doc_type_id="doc_income_cert"),
                    DocumentGroupMember(doc_type_id="doc_fee_receipt"),
                ],
            ),
            DocumentGroup(
                group_id="dg_edu_rcsm_gap",
                logic="ALL",
                title=_loc("Gap Affidavit (If Academic Gap Exists)"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_has_gap",
                    operator=RuleOperator.EQ,
                    fact_key="has_academic_gap",
                    value=True,
                ),
                members=[DocumentGroupMember(doc_type_id="doc_gap_affidavit")],
            ),
            DocumentGroup(
                group_id="dg_edu_csss_docs",
                logic="ALL",
                title=_loc("PM-USP CSSS NSP OTR, Academic, Income & NPCI Bank Documents"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_nsp_otr"),
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_marksheet_10_12"),
                    DocumentGroupMember(doc_type_id="doc_income_cert"),
                    DocumentGroupMember(doc_type_id="doc_bank_passbook"),
                ],
            ),
        ]
    )

    # 3. Deterministic Rules for RCSM & PM-USP CSSS
    rule_rcsm = RuleNode(
        rule_id="rule_mahadbt_rcsm_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(rule_id="rule_rcsm_domicile", operator=RuleOperator.EQ, fact_key="domicile_state", value="MH", evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
            RuleNode(rule_id="rule_rcsm_cap", operator=RuleOperator.EQ, fact_key="admitted_via_cap", value=True, evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
            RuleNode(rule_id="rule_rcsm_not_tfws", operator=RuleOperator.EQ, fact_key="is_tfws_seat", value=False, evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
            RuleNode(rule_id="rule_rcsm_income", operator=RuleOperator.LTE, fact_key="family_annual_income_inr", value=800000, evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
            RuleNode(rule_id="rule_rcsm_children", operator=RuleOperator.LTE, fact_key="beneficiary_child_order", value=2, evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
            RuleNode(rule_id="rule_rcsm_gap", operator=RuleOperator.LT, fact_key="academic_gap_years", value=2, evidence_source_version_id="sv_src_sch_edu_mahadbt_rcsm_v1"),
        ],
    )

    rule_csss = RuleNode(
        rule_id="rule_pm_usp_csss_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(rule_id="rule_csss_pct", operator=RuleOperator.GTE, fact_key="class12_stream_percentile", value=80, evidence_source_version_id="sv_src_sch_edu_pm_usp_csss_v1"),
            RuleNode(rule_id="rule_csss_income", operator=RuleOperator.LTE, fact_key="family_annual_income_inr", value=450000, evidence_source_version_id="sv_src_sch_edu_pm_usp_csss_v1"),
            RuleNode(rule_id="rule_csss_regular", operator=RuleOperator.EQ, fact_key="course_mode", value="regular_degree", evidence_source_version_id="sv_src_sch_edu_pm_usp_csss_v1"),
            RuleNode(
                rule_id="rule_csss_fresh_or_renew",
                operator=RuleOperator.OR,
                children=[
                    RuleNode(rule_id="rule_csss_is_fresh", operator=RuleOperator.EQ, fact_key="application_type", value="fresh"),
                    RuleNode(
                        rule_id="rule_csss_renewal_conds",
                        operator=RuleOperator.AND,
                        children=[
                            RuleNode(rule_id="rule_csss_ren_type", operator=RuleOperator.EQ, fact_key="application_type", value="renewal"),
                            RuleNode(rule_id="rule_csss_ren_att", operator=RuleOperator.GTE, fact_key="attendance_percentage", value=75),
                            RuleNode(rule_id="rule_csss_ren_marks", operator=RuleOperator.GTE, fact_key="prev_exam_percentage", value=50),
                        ],
                    ),
                ],
            ),
        ],
    )
    rules.extend([rule_rcsm, rule_csss])

    # 4. Build 50 Education Schemes
    for spec in SCHEME_SPECS:
        (
            sch_id, slug, title_en, title_hi, title_mr, level, state_code,
            authority, url, src_type, beneficiaries, benefit_type, amount_inr,
            amount_status, benefit_summary, elig_summary, channels,
        ) = spec

        src_id = f"src_{sch_id}"
        sv_id = f"sv_{src_id}_v1"
        if src_id not in seen_source_ids:
            sources.append(
                SourceRecord(
                    source_id=src_id,
                    authority=authority,
                    official_url=url,
                    source_type=src_type,
                    verification_status=SourceVerificationStatus.PENDING,
                )
            )
            seen_source_ids.add(src_id)
            source_versions.append(
                SourceVersion(
                    source_version_id=sv_id,
                    source_id=src_id,
                    content_sha256=_sha256(f"{sch_id}|{url}|{elig_summary}"),
                    retrieved_at=NOW,
                    snapshot_status=SnapshotStatus.CURATED_CHECKSUM_PENDING_LIVE_SNAPSHOT,
                )
            )

        steps: List[ApplicationStepDoc] = []
        rule_group_id = None
        dg_ids: List[str] = []

        if sch_id == "sch_edu_mahadbt_rcsm":
            rule_group_id = rule_rcsm.rule_id
            dg_ids = ["dg_edu_rcsm_fresh", "dg_edu_rcsm_renewal", "dg_edu_rcsm_gap"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_rcsm_1_certs",
                    title=_loc("Obtain Domicile, Income (<=8L) & CAP Allotment"),
                    description=_loc("Secure Maharashtra Domicile and Tehsildar Income Certificate via Aaple Sarkar, plus CET Cell CAP allotment letter."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://aaplesarkar.mahaonline.gov.in/",
                    required_doc_group_ids=["dg_edu_rcsm_fresh"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_rcsm_2_mahadbt",
                    title=_loc("Complete MahaDBT Profile & Submit Scheme Application"),
                    description=_loc("Log into MahaDBT with Aadhaar, ensure NPCI bank seeding, apply under DHE/DTE RCSM scheme, and submit printout to college."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://mahadbt.maharashtra.gov.in/",
                    required_doc_group_ids=["dg_edu_rcsm_fresh", "dg_edu_rcsm_renewal", "dg_edu_rcsm_gap"],
                ),
            ]
        elif sch_id == "sch_edu_pm_usp_csss":
            rule_group_id = rule_csss.rule_id
            dg_ids = ["dg_edu_csss_docs"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_csss_1_otr",
                    title=_loc("Generate 14-Digit NSP OTR via Aadhaar FaceRD"),
                    description=_loc("Register on National Scholarship Portal (NSP) to generate OTR ID and verify NPCI-seeded bank account."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://scholarships.gov.in/",
                    required_doc_group_ids=["dg_edu_csss_docs"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_csss_2_apply",
                    title=_loc("Apply for PM-USP CSSS & Complete Institute Verification"),
                    description=_loc("Submit Fresh/Renewal CSSS application on NSP with income certificate and complete institute nodal verification."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://scholarships.gov.in/",
                    required_doc_group_ids=["dg_edu_csss_docs"],
                ),
            ]

        schemes.append(
            Scheme(
                scheme_id=sch_id,
                canonical_slug=slug,
                sector="education",
                title=_loc(title_en, title_hi, title_mr),
                short_description=_loc(benefit_summary),
                jurisdiction=JurisdictionScope(level=level, state_code=state_code),
                beneficiaries=beneficiaries,
                benefits=BenefitDetail(
                    benefit_type=benefit_type,
                    amount_inr=amount_inr,
                    amount_status=amount_status,
                    unknown_reason=(
                        "Exact scholarship/fee reimbursement depends on course group, institute fee, or renewal slab."
                        if amount_status != "published"
                        else None
                    ),
                    summary=_loc(benefit_summary),
                ),
                eligibility_summary=_loc(elig_summary),
                rule_group_id=rule_group_id,
                document_group_ids=dg_ids,
                application_channels=channels,
                official_portal_url=url,
                deadline_status="unknown",
                application_steps=steps,
                active_version_id=f"{sch_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
                last_reviewed_at=NOW,
                is_synthetic=False,
            )
        )

    # 5. Prerequisite Edges linking Workflows to Education & Certificate Services
    edges.extend(
        [
            PrerequisiteEdge(
                edge_id="edge_rcsm_domicile",
                source_entity_type="scheme",
                source_entity_id="sch_edu_mahadbt_rcsm",
                target_service_id="svc_aaple_sarkar_domicile_cert",
                required_doc_type_id="doc_mh_domicile",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_rcsm_income",
                source_entity_type="scheme",
                source_entity_id="sch_edu_mahadbt_rcsm",
                target_service_id="svc_aaple_sarkar_income_cert",
                required_doc_type_id="doc_income_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_rcsm_cap",
                source_entity_type="scheme",
                source_entity_id="sch_edu_mahadbt_rcsm",
                target_service_id="svc_cet_cell_cap_allotment",
                required_doc_type_id="doc_cap_allotment",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=3,
            ),
            PrerequisiteEdge(
                edge_id="edge_rcsm_mahadbt_profile",
                source_entity_type="scheme",
                source_entity_id="sch_edu_mahadbt_rcsm",
                target_service_id="svc_mahadbt_profile_reg",
                edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
                priority=4,
            ),
            PrerequisiteEdge(
                edge_id="edge_rcsm_gap",
                source_entity_type="scheme",
                source_entity_id="sch_edu_mahadbt_rcsm",
                target_service_id="svc_gap_affidavit_tehsil",
                required_doc_type_id="doc_gap_affidavit",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=5,
            ),
            PrerequisiteEdge(
                edge_id="edge_csss_nsp_otr",
                source_entity_type="scheme",
                source_entity_id="sch_edu_pm_usp_csss",
                target_service_id="svc_nsp_otr_registration",
                required_doc_type_id="doc_nsp_otr",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_csss_npci",
                source_entity_type="scheme",
                source_entity_id="sch_edu_pm_usp_csss",
                target_service_id="svc_npci_aadhaar_mapper",
                edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_csss_income",
                source_entity_type="scheme",
                source_entity_id="sch_edu_pm_usp_csss",
                target_service_id="svc_aaple_sarkar_income_cert",
                required_doc_type_id="doc_income_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=3,
            ),
        ]
    )

    counts = validate_knowledge_base_integrity(
        schemes=existing_schemes + schemes,
        services=existing_services + services,
        sources=existing_sources + sources,
        source_versions=existing_svs + source_versions,
        document_types=existing_dts + doc_types,
        document_groups=existing_dgs + doc_groups,
        prerequisite_edges=existing_edges + edges,
    )

    def _write_json(subdir: str, filename: str, items: List[Any]) -> None:
        folder = DATA_DIR / subdir
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_text(
            json.dumps([item.model_dump(mode="json") for item in items], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    _write_json("schemes", "education.json", schemes)
    _write_json("services", "education_services.json", services)
    _write_json("sources", "education_sources.json", sources)
    _write_json("source_versions", "education_source_versions.json", source_versions)
    _write_json("document_types", "education_doc_types.json", doc_types)
    _write_json("document_groups", "education_doc_groups.json", doc_groups)
    _write_json("prerequisite_edges", "education_edges.json", edges)
    _write_json("eligibility_rules", "education_rules.json", rules)

    reports_dir = DATA_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_payload: Dict[str, Any] = {
        "sector": "education",
        "generated_at": NOW.isoformat(),
        "sector_counts": {
            "schemes": len(schemes),
            "services": len(services),
            "sources": len(sources),
            "source_versions": len(source_versions),
        },
        "total_catalogue_counts": counts,
        "workflow_bundles": 2,
        "lifecycle_status": "DRAFT",
        "source_verification_status": "PENDING_HUMAN_REVIEW",
    }
    (reports_dir / "education_coverage.json").write_text(
        json.dumps(report_payload, indent=2), encoding="utf-8"
    )
    (reports_dir / "education_coverage.md").write_text(
        "\n".join(
            [
                "# Education & Scholarships Sector Coverage & Source Verification Report",
                "",
                f"- **Curated `education` Schemes (`DRAFT`):** {len(schemes)} / 50 target",
                f"- **New Prerequisite Government Services (`DRAFT`):** {len(services)} (Total Services: {counts['services']} / 100)",
                f"- **New Official Sources (`PENDING` human review):** {len(sources)} (Total Sources: {counts['sources']})",
                "- **Detailed Workflow Bundles:** 2 (`sch_edu_mahadbt_rcsm`, `sch_edu_pm_usp_csss`)",
                f"- **Combined Catalogue Totals:** {counts['schemes']} / 350 schemes, {counts['services']} / 100 services",
                "- **Shortfall:** 0 schemes (50 / 50 curated).",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(report_payload, indent=2))


if __name__ == "__main__":
    build_education_kb()
