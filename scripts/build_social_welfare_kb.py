"""Curate 50 verified DRAFT Social Welfare schemes and 2 workflow bundles for JANSETU AI 2.0."""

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
NOW = datetime(2026, 12, 24, 6, 0, 0, tzinfo=timezone.utc)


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


# 50 distinct, currently active Central & Maharashtra Social Welfare schemes
# Tuple: (scheme_id, slug, title_en, title_hi, title_mr, level, state, authority, url, source_type, beneficiaries, benefit_type, amount_inr, amount_status, benefit_summary, elig_summary, channels)
SCHEME_SPECS: List[Tuple[Any, ...]] = [
    # --- 1. Senior Citizens & Pensions (10) ---
    (
        "sch_sw_shravan_bal",
        "shravan-bal-seva-rajya-nivruttivetan-yojana",
        "Shravan Bal Seva Rajya Nivruttivetan Yojana",
        "श्रवण बाल सेवा राज्य निवृत्तिवेतन योजना",
        "श्रवण बाळ सेवा राज्य निवृत्तीवेतन योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["senior_citizen"], "cash_transfer", 1500.0, "published",
        "Monthly state pension of INR 1,500 transferred via DBT to destitute senior citizens in Maharashtra.",
        "Maharashtra resident aged 65+ belonging to BPL or annual family income up to INR 21,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_ignoaps",
        "indira-gandhi-national-old-age-pension-scheme",
        "Indira Gandhi National Old Age Pension Scheme (IGNOAPS)",
        "इंदिरा गांधी राष्ट्रीय वृद्धावस्था पेंशन योजना",
        "इंदिरा गांधी राष्ट्रीय वृद्धापकाळ निवृत्तीवेतन योजना",
        "central", "ALL", "Ministry of Rural Development (NSAP)",
        "https://nsap.nic.in/", "portal",
        ["senior_citizen"], "cash_transfer", None, "varies",
        "Monthly central pension under NSAP (INR 200-500 central share plus state top-up).",
        "Indian citizen aged 60+ belonging to a Below Poverty Line (BPL) household.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_atal_pension",
        "atal-pension-yojana",
        "Atal Pension Yojana (APY)",
        "अटल पेंशन योजना",
        "अटल पेन्शन योजना",
        "central", "ALL", "Pension Fund Regulatory and Development Authority (PFRDA)",
        "https://npscra.nsdl.co.in/scheme-details.php", "portal",
        ["individual", "senior_citizen"], "cash_transfer", None, "varies",
        "Guaranteed minimum monthly pension of INR 1,000 to INR 5,000 from age 60 based on contributions.",
        "Indian citizen aged 18-40 with a savings bank/post office account and not an income-tax payer.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_pm_sym",
        "pradhan-mantri-shram-yogi-maan-dhan",
        "Pradhan Mantri Shram Yogi Maan-dhan (PM-SYM)",
        "प्रधानमंत्री श्रम योगी मान-धन योजना",
        "प्रधानमंत्री श्रम योगी मान-धन योजना",
        "central", "ALL", "Ministry of Labour and Employment",
        "https://maandhan.in/", "portal",
        ["individual", "senior_citizen"], "cash_transfer", 3000.0, "published",
        "Assured monthly pension of INR 3,000 after age 60 with 50:50 matching government contribution.",
        "Unorganised worker aged 18-40 with monthly income up to INR 15,000, not covered under EPFO/ESIC/NPS.",
        [ApplicationChannel.CSC_ASSISTED, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_nps_traders",
        "national-pension-scheme-for-traders-and-self-employed",
        "National Pension Scheme for Traders and Self-Employed Persons",
        "व्यापारियों और स्व-रोजगार व्यक्तियों के लिए राष्ट्रीय पेंशन योजना",
        "व्यापारी आणि स्वयंरोजगार व्यक्तींसाठी राष्ट्रीय पेन्शन योजना",
        "central", "ALL", "Ministry of Labour and Employment",
        "https://maandhan.in/", "portal",
        ["business", "senior_citizen"], "cash_transfer", 3000.0, "published",
        "Minimum assured monthly pension of INR 3,000 after attaining age 60.",
        "Shopkeepers, retail traders, and self-employed persons aged 18-40 with annual turnover up to INR 1.5 crore.",
        [ApplicationChannel.CSC_ASSISTED, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_rashtriya_vayoshri",
        "rashtriya-vayoshri-yojana",
        "Rashtriya Vayoshri Yojana (RVY)",
        "राष्ट्रीय वयोश्री योजना",
        "राष्ट्रीय वयोश्री योजना",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["senior_citizen"], "in_kind", None, "varies",
        "Free physical aids and assisted-living devices (hearing aids, wheelchairs, spectacles, dentures).",
        "Senior citizens aged 60+ belonging to BPL category or monthly income up to INR 15,000 with age-related disabilities.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_atal_vayo_abhyuday",
        "atal-vayo-abhyuday-yojana-avyay",
        "Atal Vayo Abhyuday Yojana (AVYAY)",
        "अटल वयो अभ्युदय योजना",
        "अटल वयो अभ्युदय योजना",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["senior_citizen"], "in_kind", None, "varies",
        "Grant-in-aid for senior citizen homes, continuous care homes, and mobile medicare units.",
        "Indigent senior citizens aged 60+ seeking shelter, nutrition, and healthcare support via empanelled institutions.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mh_matoshri_vruddhashram",
        "maharashtra-matoshri-vruddhashram-yojana",
        "Maharashtra Matoshri Vruddhashram Grant-in-Aid Scheme",
        "महाराष्ट्र मातोश्री वृद्धाश्रम अनुदान योजना",
        "महाराष्ट्र मातोश्री वृद्धाश्रम अनुदान योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["senior_citizen"], "in_kind", None, "varies",
        "Residential shelter, meals, and basic care in state-supported old age homes across Maharashtra.",
        "Destitute senior citizens in Maharashtra without family support.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_sacred_portal",
        "sacred-senior-able-citizens-re-employment",
        "SACRED Portal (Senior Able Citizens for Re-Employment in Dignity)",
        "सेक्रेड पोर्टल (वरिष्ठ नागरिकों के पुनः रोजगार हेतु)",
        "सेक्रेड पोर्टल (ज्येष्ठ नागरिक पुनर्रोजगार)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://sacred.dosje.gov.in/", "portal",
        ["senior_citizen"], "unknown", None, "unknown",
        "Digital employment exchange connecting experienced senior citizens with private/social sector employers.",
        "Indian citizens aged 60+ seeking post-retirement employment or advisory roles.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_elderline_14567",
        "national-helpline-for-senior-citizens-elderline",
        "National Helpline for Senior Citizens (Elderline 14567)",
        "वरिष्ठ नागरिक राष्ट्रीय हेल्पलाइन (एल्डरलाइन 14567)",
        "ज्येष्ठ नागरिक राष्ट्रीय हेल्पलाईन (एल्डरलाईन १४५६७)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://elderline.dosje.gov.in/", "portal",
        ["senior_citizen"], "unknown", None, "unknown",
        "Free toll-free guidance, rescue, pension grievance, and legal assistance for senior citizens.",
        "Any senior citizen in India aged 60+ or caregiver seeking support.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    # --- 2. Persons with Disabilities (10) ---
    (
        "sch_sw_igndps",
        "indira-gandhi-national-disability-pension-scheme",
        "Indira Gandhi National Disability Pension Scheme (IGNDPS)",
        "इंदिरा गांधी राष्ट्रीय विकलांगता पेंशन योजना",
        "इंदिरा गांधी राष्ट्रीय दिव्यांग निवृत्तीवेतन योजना",
        "central", "ALL", "Ministry of Rural Development (NSAP)",
        "https://nsap.nic.in/", "portal",
        ["disabled"], "cash_transfer", None, "varies",
        "Monthly central pension under NSAP plus applicable state top-up for persons with severe/multiple disabilities.",
        "BPL citizen aged 18-79 with severe (80%+) or multiple disabilities.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_udid_card",
        "unique-disability-id-udid-project",
        "Unique Disability ID (UDID) & Disability Certification Scheme",
        "विशिष्ट दिव्यांगता पहचान पत्र (यूडीआईडी)",
        "युनिक डिसेबिलिटी आयडी (UDID) योजना",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://www.swavlambancard.gov.in/", "portal",
        ["disabled"], "unknown", None, "unknown",
        "National single-window digital disability certificate and UDID card for accessing welfare benefits.",
        "Indian citizens with any benchmark disability covered under the RPwD Act 2016.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_adip_aids",
        "adip-scheme-aids-and-assistive-devices",
        "ADIP Scheme (Assistance to Disabled Persons for Aids & Appliances)",
        "एडिप योजना (दिव्यांगजनों को सहायक उपकरण सहायता)",
        "अॅडिप योजना (दिव्यांग व्यक्तींना सहाय्यक उपकरणे)",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://depwd.gov.in/", "portal",
        ["disabled"], "in_kind", None, "varies",
        "Free or subsidised modern assistive devices (prosthetics, motorized tricycles, hearing aids, Braille kits).",
        "Indian citizen with 40%+ disability and monthly income up to INR 30,000.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_niramaya_health",
        "niramaya-health-insurance-scheme",
        "Niramaya Health Insurance Scheme (National Trust)",
        "निरामया स्वास्थ्य बीमा योजना",
        "निरामया आरोग्य विमा योजना",
        "central", "ALL", "The National Trust (DEPwD)",
        "https://thenationaltrust.gov.in/", "portal",
        ["disabled"], "insurance", 100000.0, "published",
        "Affordable health insurance cover up to INR 1,00,000 per annum without pre-insurance medical tests.",
        "Persons with Autism, Cerebral Palsy, Mental Retardation, or Multiple Disabilities with valid UDID/certificate.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_mh_divyang_msrtc",
        "maharashtra-divyang-msrtc-travel-concession",
        "Maharashtra Divyang MSRTC Concessional Bus Pass Scheme",
        "महाराष्ट्र दिव्यांग एसटी बस पास रियायत योजना",
        "महाराष्ट्र दिव्यांग एसटी बस प्रवास सवलत योजना",
        "state", "MH", "Divyang Kalyan Vibhag / MSRTC, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["disabled"], "subsidy", None, "varies",
        "Concessional state bus travel (75% concession for Divyangjan; companion concession for 65%+ disability).",
        "Maharashtra resident with 40%+ certified disability and valid UDID card.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_divyang_mahamandal_loan",
        "maharashtra-divyang-arthik-vikas-mahamandal-loan",
        "Maharashtra Divyang Finance & Development Corporation Self-Employment Loan",
        "महाराष्ट्र दिव्यांग वित्त व विकास महामंडल स्वरोजगार ऋण",
        "महाराष्ट्र दिव्यांग वित्त व विकास महामंडळ स्वयंरोजगार कर्ज",
        "state", "MH", "Maharashtra State Handicapped Finance & Development Corporation",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["disabled", "business"], "credit", None, "varies",
        "Subsidised self-employment business loans and seed capital for persons with disabilities.",
        "Maharashtra resident aged 18-50 with 40%+ disability and valid UDID.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    (
        "sch_sw_mh_divyang_marriage",
        "maharashtra-divyang-marriage-incentive-scheme",
        "Maharashtra Divyang Marriage Incentive Scheme",
        "महाराष्ट्र दिव्यांग विवाह प्रोत्साहन योजना",
        "महाराष्ट्र दिव्यांग विवाह प्रोत्साहन अनुदान योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["disabled", "household"], "cash_transfer", None, "varies",
        "One-time financial marriage assistance to promote social inclusion of persons with disabilities.",
        "Maharashtra resident couple where at least one spouse has 40%+ certified disability.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_ddrs_rehab",
        "deendayal-divyangjan-rehabilitation-scheme",
        "Deendayal Divyangjan Rehabilitation Scheme (DDRS)",
        "दीनदयाल दिव्यांगजन पुनर्वास योजना",
        "दीनदयाळ दिव्यांगजन पुनर्वसन योजना",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://depwd.gov.in/", "portal",
        ["disabled"], "in_kind", None, "varies",
        "Special education, vocational training, early intervention, and community rehabilitation services.",
        "Persons with disabilities accessing DEPwD-supported rehabilitation centres.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_sugamya_bharat",
        "accessible-india-campaign-sugamya-bharat",
        "Accessible India Campaign (Sugamya Bharat Abhiyan)",
        "सुगम्य भारत अभियान",
        "सुगम्य भारत अभियान",
        "central", "ALL", "Department of Empowerment of Persons with Disabilities (DEPwD)",
        "https://depwd.gov.in/", "portal",
        ["disabled"], "unknown", None, "unknown",
        "Accessibility audits, barrier-free public infrastructure, and Sugamya Bharat mobile grievance reporting.",
        "Persons with disabilities reporting public accessibility barriers or seeking accessible services.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_gharaunda_trust",
        "gharaunda-group-home-scheme",
        "Gharaunda (Group Home for Adults with Disabilities)",
        "घरौंदा (दिव्यांग वयस्कों हेतु समूह गृह योजना)",
        "घरौंदा (दिव्यांग प्रौढांसाठी समूह गृह योजना)",
        "central", "ALL", "The National Trust (DEPwD)",
        "https://thenationaltrust.gov.in/", "portal",
        ["disabled"], "in_kind", None, "varies",
        "Lifelong residential shelter, care, and vocational support for adults with developmental disabilities.",
        "Adults aged 18+ with Autism, Cerebral Palsy, Intellectual Disability, or Multiple Disabilities.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    # --- 3. Vulnerable Households, Destitutes & Bereaved Families (10) ---
    (
        "sch_sw_sanjay_gandhi_niradhar",
        "sanjay-gandhi-niradhar-anudan-yojana",
        "Sanjay Gandhi Niradhar Anudan Yojana (SGNAY)",
        "संजय गांधी निराधार अनुदान योजना",
        "संजय गांधी निराधार अनुदान योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["individual", "disabled", "woman"], "cash_transfer", 1500.0, "published",
        "Monthly financial assistance of INR 1,500 via DBT for destitute persons, widows, orphans, and disabled citizens.",
        "Maharashtra resident (18-65, or any age for orphan/disabled) with family income <= INR 21,000 (<= INR 50,000 for Divyang).",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_ignwps",
        "indira-gandhi-national-widow-pension-scheme",
        "Indira Gandhi National Widow Pension Scheme (IGNWPS)",
        "इंदिरा गांधी राष्ट्रीय विधवा पेंशन योजना",
        "इंदिरा गांधी राष्ट्रीय विधवा निवृत्तीवेतन योजना",
        "central", "ALL", "Ministry of Rural Development (NSAP)",
        "https://nsap.nic.in/", "portal",
        ["woman", "household"], "cash_transfer", None, "varies",
        "Monthly central pension under NSAP plus state top-up for BPL widows.",
        "Widows aged 40-79 belonging to a Below Poverty Line (BPL) household.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_nfbs",
        "national-family-benefit-scheme",
        "National Family Benefit Scheme (NFBS)",
        "राष्ट्रीय परिवार लाभ योजना",
        "राष्ट्रीय कुटुंब लाभ योजना",
        "central", "ALL", "Ministry of Rural Development (NSAP)",
        "https://nsap.nic.in/", "portal",
        ["household"], "cash_transfer", 20000.0, "published",
        "One-time lump-sum grant of INR 20,000 to a bereaved BPL household upon death of the primary breadwinner.",
        "BPL household where the deceased primary breadwinner was aged 18-59.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mh_bal_sangopan",
        "maharashtra-bal-sangopan-yojana",
        "Maharashtra Bal Sangopan Yojana",
        "महाराष्ट्र बाल संगोपन योजना",
        "महाराष्ट्र बाल संगोपन योजना",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://womenchild.maharashtra.gov.in/", "portal",
        ["household", "individual"], "cash_transfer", None, "varies",
        "Monthly non-institutional foster care financial grant for care and education of orphan or vulnerable children.",
        "Orphan, single-parent, or destitute children up to age 18 in Maharashtra cared for by relatives/guardians.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_pm_cares_children",
        "pm-cares-for-children-scheme",
        "PM CARES for Children Scheme",
        "पीएम केयर्स फॉर चिल्ड्रेन योजना",
        "पीएम केअर्स फॉर चिल्ड्रन योजना",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://pmcaresforchildren.in/", "portal",
        ["individual", "student"], "cash_transfer", None, "varies",
        "Corpus support up to age 23, monthly stipend from 18-23, education, and Ayushman health cover.",
        "Children who lost both parents, surviving parent, or legal guardian to COVID-19.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mission_vatsalya",
        "mission-vatsalya-child-protection",
        "Mission Vatsalya (Child Protection & Sponsorship)",
        "मिशन वात्सल्य (बाल संरक्षण एवं प्रायोजन)",
        "मिशन वात्सल्य (बाल संरक्षण आणि प्रायोजकत्व)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/", "portal",
        ["household", "individual"], "cash_transfer", 4000.0, "published",
        "Monthly sponsorship assistance up to INR 4,000 per child for family-based care and child protection.",
        "Children in need of care and protection from vulnerable/low-income families via District Child Protection Unit.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_smile_transgender",
        "smile-scheme-transgender-and-rehabilitation",
        "SMILE Scheme (Support for Marginalized Individuals for Livelihood & Enterprise)",
        "स्माइल योजना (हाशिये पर स्थित व्यक्तियों के लिए सहायता)",
        "स्माईल योजना (वंचित घटकांसाठी उपजीविका सहाय्य)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["individual"], "in_kind", None, "varies",
        "Shelter (Garima Greh), skill training, scholarships, and healthcare support for transgender persons and beggary rehabilitation.",
        "Transgender persons and individuals engaged in begging identified under SMILE.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_namaste_sanitation",
        "namaste-mechanised-sanitation-ecosystem",
        "NAMASTE Scheme (National Action for Mechanised Sanitation Ecosystem)",
        "नमस्ते योजना (सफाई कर्मचारी कल्याण एवं सुरक्षा)",
        "नमस्ते योजना (सफाई कामगार कल्याण आणि सुरक्षा)",
        "central", "ALL", "Ministry of Social Justice and Empowerment",
        "https://socialjustice.gov.in/", "portal",
        ["individual"], "subsidy", None, "varies",
        "Safety PPE kits, Ayushman health cover, and capital subsidy for mechanised sanitation equipment.",
        "Profiled sewer and septic tank workers (SSWs) and waste pickers.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_mh_kanyadaan_samuhik",
        "maharashtra-kanyadaan-samuhik-vivah-yojana",
        "Maharashtra Kanyadan Samuhik Vivah Yojana",
        "महाराष्ट्र कन्यादान सामूहिक विवाह योजना",
        "महाराष्ट्र कन्यादान सामूहिक विवाह योजना",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["household"], "cash_transfer", None, "varies",
        "Financial assistance to couples and NGOs organising mass marriages for economically weaker sections.",
        "Maharashtra resident couples from SC/VJNT/SBC/economically weaker families participating in registered mass marriages.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_sw_mh_ramai_awas",
        "ramai-awas-gharkul-yojana-maharashtra",
        "Ramai Awas Gharkul Yojana (Maharashtra)",
        "रमाई आवास घरकुल योजना (महाराष्ट्र)",
        "रमाई आवास घरकुल योजना (महाराष्ट्र)",
        "state", "MH", "Social Justice and Special Assistance Department, Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["household"], "subsidy", None, "varies",
        "Financial grant for construction of a pucca house for homeless or kutcha-house SC/Neo-Buddhist families.",
        "Maharashtra resident SC / Neo-Buddhist families without a pucca house within prescribed income limits.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    # --- 4. Housing & Shelter (7) ---
    (
        "sch_sw_pmay_gramin",
        "pradhan-mantri-awaas-yojana-gramin",
        "Pradhan Mantri Awaas Yojana - Gramin (PMAY-G)",
        "प्रधानमंत्री आवास योजना - ग्रामीण",
        "प्रधानमंत्री आवास योजना - ग्रामीण",
        "central", "ALL", "Ministry of Rural Development",
        "https://pmayg.nic.in/", "portal",
        ["household"], "subsidy", 120000.0, "published",
        "Financial assistance of INR 1.20 lakh (plain) / INR 1.30 lakh (hilly) for constructing a pucca rural house.",
        "Houseless or kutcha-house rural households listed in SECC/Awaas+ priority list.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_pmay_urban",
        "pradhan-mantri-awaas-yojana-urban-2",
        "Pradhan Mantri Awaas Yojana - Urban 2.0 (PMAY-U 2.0)",
        "प्रधानमंत्री आवास योजना - शहरी 2.0",
        "प्रधानमंत्री आवास योजना - शहरी २.०",
        "central", "ALL", "Ministry of Housing and Urban Affairs",
        "https://pmaymis.gov.in/", "portal",
        ["household"], "subsidy", None, "varies",
        "Central assistance / interest subsidy for EWS, LIG, and MIG urban families to build or purchase an affordable house.",
        "Urban EWS/LIG/MIG households not owning a pucca house anywhere in India.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED],
    ),
    (
        "sch_sw_mh_shabari_awas",
        "shabari-awas-gharkul-yojana-maharashtra",
        "Shabari Awas Gharkul Yojana (Maharashtra)",
        "शबरी आवास घरकुल योजना (महाराष्ट्र)",
        "शबरी आवास घरकुल योजना (महाराष्ट्र)",
        "state", "MH", "Tribal Development Department, Maharashtra",
        "https://tribal.maharashtra.gov.in/", "portal",
        ["household"], "subsidy", None, "varies",
        "Housing construction grant for Scheduled Tribe (ST) families living in kutcha or dilapidated dwellings.",
        "Maharashtra ST households not owning a pucca house and not covered under PMAY-G.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mh_yashwantrao_muktavas",
        "yashwantrao-chavan-muktavasat-yojana",
        "Yashwantrao Chavan Muktavasat Yojana (Maharashtra)",
        "यशवंतराव चव्हाण मुक्तावसात योजना",
        "यशवंतराव चव्हाण मुक्तावसाहत योजना",
        "state", "MH", "Other Backward Bahujan Welfare Department, Maharashtra",
        "https://obcwelfare.maharashtra.gov.in/", "portal",
        ["household"], "subsidy", None, "varies",
        "Housing grant for Vimukta Jati and Nomadic Tribes (VJNT) families in rural Maharashtra.",
        "Nomadic and de-notified tribe households in Maharashtra without a permanent house.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mh_modi_awas",
        "modi-awas-gharkul-yojana-maharashtra",
        "Modi Awas Gharkul Yojana (Maharashtra)",
        "मोदी आवास घरकुल योजना (महाराष्ट्र)",
        "मोदी आवास घरकुल योजना (महाराष्ट्र)",
        "state", "MH", "Other Backward Bahujan Welfare Department, Maharashtra",
        "https://obcwelfare.maharashtra.gov.in/", "portal",
        ["household"], "subsidy", 120000.0, "published",
        "Financial assistance of INR 1.20 lakh for OBC families in rural Maharashtra to build a pucca house.",
        "Maharashtra rural OBC households with annual income up to INR 1,20,000 not owning a pucca house.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_ahilyadevi_awas",
        "punyashlok-ahilyadevi-holkar-gharkul-yojana",
        "Punyashlok Ahilyadevi Holkar Gharkul Yojana (Maharashtra)",
        "पुण्यश्लोक अहिल्यादेवी होलकर घरकुल योजना",
        "पुण्यश्लोक अहिल्यादेवी होळकर घरकुल योजना",
        "state", "MH", "Rural Development Department, Maharashtra",
        "https://rdd.maharashtra.gov.in/", "portal",
        ["household"], "subsidy", None, "varies",
        "Financial support to purchase land for landless BPL rural families to construct a house under Gharkul schemes.",
        "Landless BPL/SECC-eligible rural families in Maharashtra.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_pm_svanidhi",
        "pm-street-vendors-atmanirbhar-nidhi",
        "PM Street Vendor's AtmaNirbhar Nidhi (PM SVANidhi)",
        "पीएम स्वनिधि योजना",
        "पीएम स्वनिधी योजना",
        "central", "ALL", "Ministry of Housing and Urban Affairs",
        "https://pmsvanidhi.mohua.gov.in/", "portal",
        ["individual", "business"], "credit", None, "varies",
        "Collateral-free working capital micro-loans (INR 10k / 20k / 50k tranches) with 7% interest subsidy.",
        "Urban/peri-urban street vendors vending on or before March 24, 2020 with Vending Certificate/LoR.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK, ApplicationChannel.CSC_ASSISTED],
    ),
    # --- 5. Food Security & Nutrition (6) ---
    (
        "sch_sw_nfsa_pmgkay",
        "national-food-security-act-pmgkay",
        "National Food Security Act (NFSA) / PM Garib Kalyan Anna Yojana",
        "राष्ट्रीय खाद्य सुरक्षा अधिनियम / पीएम गरीब कल्याण अन्न योजना",
        "राष्ट्रीय अन्न सुरक्षा कायदा / पीएम गरीब कल्याण अन्न योजना",
        "central", "ALL", "Department of Food and Public Distribution",
        "https://nfsa.gov.in/", "portal",
        ["household"], "in_kind", None, "varies",
        "Free monthly foodgrains (5 kg per person for Priority Households) via Fair Price Shops.",
        "Priority Households (PHH) holding a valid NFSA ration card.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_antyodaya_anna",
        "antyodaya-anna-yojana-aay",
        "Antyodaya Anna Yojana (AAY)",
        "अंत्योदय अन्न योजना",
        "अंत्योदय अन्न योजना",
        "central", "ALL", "Department of Food and Public Distribution",
        "https://nfsa.gov.in/", "portal",
        ["household", "senior_citizen", "disabled"], "in_kind", None, "varies",
        "35 kg of foodgrains per family per month for the poorest of the poor households.",
        "Poorest BPL families, widow-headed, disabled-headed, or destitute senior-citizen households.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_annapurna_ration",
        "maharashtra-annapurna-yojana-ration",
        "Maharashtra Annapurna Scheme (Destitute Senior Citizens)",
        "महाराष्ट्र अन्नपूर्णा योजना (निराधार वरिष्ठ नागरिक)",
        "महाराष्ट्र अन्नपूर्णा योजना (निराधार ज्येष्ठ नागरिक)",
        "state", "MH", "Food, Civil Supplies and Consumer Protection Department, Maharashtra",
        "https://mahafood.gov.in/", "portal",
        ["senior_citizen"], "in_kind", None, "varies",
        "Free 10 kg foodgrains per month for indigent senior citizens not covered under other pension/ration schemes.",
        "Destitute senior citizens aged 65+ in Maharashtra without regular income or pension.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_shiv_bhojan",
        "maharashtra-shiv-bhojan-thali-yojana",
        "Maharashtra Shiv Bhojan Thali Yojana",
        "महाराष्ट्र शिव भोजन थाली योजना",
        "महाराष्ट्र शिव भोजन थाळी योजना",
        "state", "MH", "Food, Civil Supplies and Consumer Protection Department, Maharashtra",
        "https://mahafood.gov.in/", "portal",
        ["individual"], "subsidy", None, "varies",
        "Nutritious cooked meal plate (thali) at a nominal subsidised rate of INR 10 at designated centres.",
        "Open to poor, migrant workers, students, and citizens visiting Shiv Bhojan centres across Maharashtra.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_onorc_portability",
        "one-nation-one-ration-card-onorc",
        "One Nation One Ration Card (ONORC) Portability",
        "एक राष्ट्र एक राशन कार्ड योजना",
        "एक देश एक रेशन कार्ड योजना",
        "central", "ALL", "Department of Food and Public Distribution",
        "https://nfsa.gov.in/", "portal",
        ["household", "individual"], "in_kind", None, "varies",
        "Biometric-authenticated ration grain withdrawal from any Fair Price Shop across India.",
        "Migrant workers and NFSA ration cardholders with Aadhaar-seeded ration cards.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_rcms_ration",
        "maharashtra-rcms-ration-card-services",
        "Maharashtra Ration Card Management System (RCMS) Food Security Access",
        "महाराष्ट्र राशन कार्ड प्रबंधन प्रणाली",
        "महाराष्ट्र रेशन कार्ड व्यवस्थापन प्रणाली (RCMS)",
        "state", "MH", "Food, Civil Supplies and Consumer Protection Department, Maharashtra",
        "https://rcms.mahafood.gov.in/", "portal",
        ["household"], "unknown", None, "unknown",
        "Online issuance, member addition, and category update for Priority/AAY/APL ration cards.",
        "Maharashtra households applying for or updating PDS food security cards.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED],
    ),
    # --- 6. Social Protection & Unorganised Worker Welfare (7) ---
    (
        "sch_sw_eshram_nduw",
        "e-shram-national-database-unorganised-workers",
        "e-Shram (National Database of Unorganised Workers)",
        "ई-श्रम पोर्टल (असंगठित कामगार डेटाबेस)",
        "ई-श्रम पोर्टल (असंघटित कामगार नोंदणी)",
        "central", "ALL", "Ministry of Labour and Employment",
        "https://eshram.gov.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "Universal Account Number (UAN) e-Shram card linking unorganised workers to social security & insurance.",
        "Unorganised workers aged 16-59 not covered by EPFO or ESIC.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED],
    ),
    (
        "sch_sw_mahabocw_welfare",
        "mahabocw-construction-worker-welfare",
        "Maharashtra Building & Other Construction Workers (MahaBOCW) Welfare",
        "महाराष्ट्र निर्माण कामगार कल्याण मंडल योजना",
        "महाराष्ट्र इमारत व इतर बांधकाम कामगार कल्याण योजना",
        "state", "MH", "Maharashtra Building and Other Construction Workers Welfare Board",
        "https://mahabocw.in/", "portal",
        ["individual", "household"], "cash_transfer", None, "varies",
        "Financial aid for maternity, education, medical expenses, marriage, and natural death for registered workers.",
        "Construction workers in Maharashtra aged 18-60 with 90+ days of work in the preceding 12 months.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mahabocw_safety_kit",
        "mahabocw-safety-and-household-utility-kit",
        "MahaBOCW Safety & Household Utility Kit Scheme",
        "महाबीओसीडब्ल्यू सुरक्षा एवं घरेलू उपकरण किट योजना",
        "महाबीओसीडब्ल्यू सुरक्षा व घरगुती उपयोगी संच योजना",
        "state", "MH", "Maharashtra Building and Other Construction Workers Welfare Board",
        "https://hikit.mahabocw.in/", "portal",
        ["individual", "household"], "in_kind", None, "varies",
        "Free workplace safety gear and household utility kit for active MahaBOCW-registered construction workers.",
        "Active registered construction worker with valid MahaBOCW registration.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_mh_domestic_workers",
        "maharashtra-domestic-workers-welfare-board",
        "Maharashtra Domestic Workers Welfare Board Assistance",
        "महाराष्ट्र घरेलू कामगार कल्याण मंडल सहायता",
        "महाराष्ट्र घरगुती कामगार कल्याण मंडळ योजना",
        "state", "MH", "Maharashtra Domestic Workers Welfare Board (MLWB)",
        "https://public.mlwb.in/", "portal",
        ["individual", "woman"], "cash_transfer", None, "varies",
        "Welfare benefits including maternity aid, medical assistance, and funeral aid for registered domestic workers.",
        "Domestic workers in Maharashtra aged 18-60 registered with the Domestic Workers Welfare Board.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_pm_vishwakarma",
        "pm-vishwakarma-scheme",
        "PM Vishwakarma Scheme",
        "पीएम विश्वकर्मा योजना",
        "पीएम विश्वकर्मा योजना",
        "central", "ALL", "Ministry of Micro, Small and Medium Enterprises",
        "https://pmvishwakarma.gov.in/", "portal",
        ["artisan", "individual"], "credit", None, "varies",
        "PM Vishwakarma certificate, INR 15,000 toolkit e-voucher, skill stipend, and concessional 5% enterprise loan.",
        "Traditional artisans and craftspeople (18 trades) aged 18+ working with hands and tools.",
        [ApplicationChannel.CSC_ASSISTED, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_sw_mh_mlwb_welfare",
        "maharashtra-labour-welfare-board-schemes",
        "Maharashtra Labour Welfare Board (MLWB) Medical & Welfare Aid",
        "महाराष्ट्र कामगार कल्याण मंडल चिकित्सा एवं कल्याण सहायता",
        "महाराष्ट्र कामगार कल्याण मंडळ वैद्यकीय व कल्याण सहाय्य",
        "state", "MH", "Maharashtra Labour Welfare Board",
        "https://mlwb.in/", "portal",
        ["individual", "household"], "cash_transfer", None, "varies",
        "Medical treatment aid, spectacles/denture reimbursement, and family welfare grants for factory/establishment workers.",
        "Organised sector workers in Maharashtra contributing to the Labour Welfare Fund.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_sw_ncs_unorganised",
        "national-career-service-social-protection",
        "National Career Service (NCS) Employment & Livelihood Linkage",
        "राष्ट्रीय करियर सेवा (एनसीएस) रोजगार सहायता",
        "नॅशनल करिअर सर्व्हिस (NCS) रोजगार सहाय्य",
        "central", "ALL", "Ministry of Labour and Employment",
        "https://www.ncs.gov.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "Free job matching, career counselling, and vocational guidance integrated with e-Shram.",
        "Jobseekers across India including unorganised workers and youth.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED],
    ),
]


def build_knowledge_base() -> None:
    schemes: List[Scheme] = []
    services: List[GovernmentService] = []
    sources: List[SourceRecord] = []
    source_versions: List[SourceVersion] = []
    doc_types: List[DocumentType] = []
    doc_groups: List[DocumentGroup] = []
    edges: List[PrerequisiteEdge] = []
    rules: List[RuleNode] = []

    seen_source_ids: set[str] = set()

    # 1. Prerequisite Government Services for Workflow 1 & 2
    svc_defs = [
        (
            "svc_aaple_sarkar_income_cert",
            "aaple-sarkar-income-certificate",
            "certificate",
            "Income Certificate (Aaple Sarkar)",
            "आय प्रमाणपत्र (आपले सरकार)",
            "उत्पन्नाचा दाखला (आपले सरकार)",
            "Official annual family income certificate issued by Tehsildar / Revenue Department.",
            "Revenue Department, Government of Maharashtra",
            "https://aaplesarkar.mahaonline.gov.in/",
            33.60,
            "published",
            7,
            15,
        ),
        (
            "svc_aaple_sarkar_domicile_cert",
            "aaple-sarkar-age-nationality-domicile",
            "certificate",
            "Age, Nationality and Domicile Certificate (Aaple Sarkar)",
            "आयु, राष्ट्रीयता एवं अधिवास प्रमाणपत्र",
            "वय, राष्ट्रीयत्व व अधिवास (डोमिसाईल) दाखला",
            "Official proof of age and Maharashtra residence/domicile for state welfare schemes.",
            "Revenue Department, Government of Maharashtra",
            "https://aaplesarkar.mahaonline.gov.in/",
            33.60,
            "published",
            7,
            15,
        ),
        (
            "svc_udid_disability_card",
            "udid-disability-certificate-swavlamban",
            "issuance",
            "UDID Card & Disability Certificate (Swavlamban)",
            "यूडीआईडी कार्ड एवं दिव्यांगता प्रमाणपत्र",
            "UDID कार्ड व दिव्यांगत्व प्रमाणपत्र (स्वावलंबन)",
            "Medical assessment and digital UDID card issuance for persons with benchmark disabilities.",
            "DEPwD / State Medical Board",
            "https://www.swavlambancard.gov.in/",
            None,
            "free",
            15,
            30,
        ),
        (
            "svc_uidai_aadhaar_update",
            "uidai-aadhaar-demographic-update",
            "correction",
            "Aadhaar Demographic / Address Update (UIDAI)",
            "आधार जनसांख्यिकीय / पता अद्यतन",
            "आधार पत्ता / माहिती अद्ययावत (UIDAI)",
            "Update address, date of birth, or mobile linkage on Aadhaar for DBT verification.",
            "Unique Identification Authority of India (UIDAI)",
            "https://myaadhaar.uidai.gov.in/",
            50.0,
            "published",
            5,
            15,
        ),
    ]

    for (
        svc_id,
        slug,
        cat,
        name_en,
        name_hi,
        name_mr,
        purpose_en,
        dept,
        url,
        fee_inr,
        fee_status,
        min_d,
        max_d,
    ) in svc_defs:
        src_id = f"src_{svc_id}"
        sv_id = f"sv_{svc_id}_v1"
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
                jurisdiction=JurisdictionScope(
                    level="central" if "UIDAI" in dept or "DEPwD" in dept else "state",
                    state_code="ALL" if "UIDAI" in dept or "DEPwD" in dept else "MH",
                ),
                fees=ServiceFeeInfo(fee_inr=fee_inr, fee_status=fee_status),
                processing_time=ProcessingTimeInfo(
                    min_days=min_d, max_days=max_d, timeline_status="published"
                ),
                official_channels=[
                    ApplicationChannel.OFFICIAL_PORTAL,
                    ApplicationChannel.CSC_ASSISTED,
                ],
                official_portal_url=url,
                active_version_id=f"{svc_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
            )
        )

    # 2. Canonical Document Types & Groups for Workflows 1 & 2
    dt_defs = [
        ("doc_aadhaar", "Aadhaar Card", "आधार कार्ड", "आधार कार्ड", "identity", "svc_uidai_aadhaar_update"),
        ("doc_age_proof", "Age Proof (Birth Certificate / School Leaving / Voter ID)", "आयु प्रमाण पत्र", "वयाचा पुरावा", "identity", "svc_aaple_sarkar_domicile_cert"),
        ("doc_mh_domicile", "Maharashtra Residence / Domicile Certificate", "महाराष्ट्र अधिवास प्रमाणपत्र", "महाराष्ट्र अधिवास दाखला", "residence", "svc_aaple_sarkar_domicile_cert"),
        ("doc_income_cert", "Tehsildar Income Certificate", "तहसीलदार आय प्रमाणपत्र", "तहसीलदार उत्पन्नाचा दाखला", "income", "svc_aaple_sarkar_income_cert"),
        ("doc_bpl_card", "BPL Ration Card", "बीपीएल राशन कार्ड", "दारिद्र्यरेषेखालील (BPL) रेशन कार्ड", "income", None),
        ("doc_bank_passbook", "Bank Passbook (Aadhaar-Seeded for DBT)", "बैंक पासबुक", "बँक पासबुक", "bank", None),
        ("doc_udid_card", "UDID Card / Civil Surgeon Disability Certificate", "यूडीआईडी / दिव्यांगता प्रमाणपत्र", "UDID कार्ड / दिव्यांगत्व प्रमाणपत्र", "medical", "svc_udid_disability_card"),
    ]
    for dt_id, en, hi, mr, cat, svc in dt_defs:
        doc_types.append(
            DocumentType(
                doc_type_id=dt_id,
                name=_loc(en, hi, mr),
                category=cat,
                issuing_service_id=svc,
            )
        )

    doc_groups.extend(
        [
            DocumentGroup(
                group_id="dg_sw_identity_age_mh",
                logic="ALL",
                title=_loc("Identity, Age & Maharashtra Residence Proof"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_age_proof"),
                    DocumentGroupMember(doc_type_id="doc_mh_domicile"),
                ],
            ),
            DocumentGroup(
                group_id="dg_sw_income_or_bpl",
                logic="ANY",
                title=_loc("BPL Card or Tehsildar Income Certificate"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_bpl_card"),
                    DocumentGroupMember(doc_type_id="doc_income_cert"),
                ],
            ),
            DocumentGroup(
                group_id="dg_sw_bank_dbt",
                logic="ALL",
                title=_loc("Bank Account Passbook for DBT"),
                members=[DocumentGroupMember(doc_type_id="doc_bank_passbook")],
            ),
            DocumentGroup(
                group_id="dg_sw_conditional_disability",
                logic="ALL",
                title=_loc("Disability Certificate (If Applying Under Divyang Category)"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_divyang",
                    operator=RuleOperator.EQ,
                    fact_key="vulnerability_category",
                    value="divyang",
                ),
                members=[DocumentGroupMember(doc_type_id="doc_udid_card")],
            ),
        ]
    )

    # 3. Deterministic Rules for Workflows 1 & 2
    rule_shravan_bal = RuleNode(
        rule_id="rule_shravan_bal_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(
                rule_id="rule_sb_state",
                operator=RuleOperator.EQ,
                fact_key="residency_state",
                value="MH",
                evidence_source_version_id="sv_src_sch_sw_shravan_bal_v1",
            ),
            RuleNode(
                rule_id="rule_sb_age",
                operator=RuleOperator.GTE,
                fact_key="age",
                value=65,
                evidence_source_version_id="sv_src_sch_sw_shravan_bal_v1",
            ),
            RuleNode(
                rule_id="rule_sb_poverty",
                operator=RuleOperator.OR,
                children=[
                    RuleNode(
                        rule_id="rule_sb_bpl",
                        operator=RuleOperator.EQ,
                        fact_key="is_bpl",
                        value=True,
                        evidence_source_version_id="sv_src_sch_sw_shravan_bal_v1",
                    ),
                    RuleNode(
                        rule_id="rule_sb_income",
                        operator=RuleOperator.LTE,
                        fact_key="family_annual_income_inr",
                        value=21000,
                        evidence_source_version_id="sv_src_sch_sw_shravan_bal_v1",
                    ),
                ],
            ),
        ],
    )

    rule_sgnay = RuleNode(
        rule_id="rule_sgnay_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(
                rule_id="rule_sg_state",
                operator=RuleOperator.EQ,
                fact_key="residency_state",
                value="MH",
                evidence_source_version_id="sv_src_sch_sw_sanjay_gandhi_niradhar_v1",
            ),
            RuleNode(
                rule_id="rule_sg_category",
                operator=RuleOperator.IN,
                fact_key="vulnerability_category",
                values=[
                    "destitute",
                    "orphan",
                    "widow",
                    "divyang",
                    "critical_illness",
                    "abandoned_woman",
                ],
                evidence_source_version_id="sv_src_sch_sw_sanjay_gandhi_niradhar_v1",
            ),
            RuleNode(
                rule_id="rule_sg_income_branch",
                operator=RuleOperator.OR,
                children=[
                    RuleNode(
                        rule_id="rule_sg_divyang_income",
                        operator=RuleOperator.AND,
                        children=[
                            RuleNode(
                                rule_id="rule_sg_is_divyang",
                                operator=RuleOperator.EQ,
                                fact_key="vulnerability_category",
                                value="divyang",
                            ),
                            RuleNode(
                                rule_id="rule_sg_divyang_cap",
                                operator=RuleOperator.LTE,
                                fact_key="family_annual_income_inr",
                                value=50000,
                            ),
                        ],
                    ),
                    RuleNode(
                        rule_id="rule_sg_bpl",
                        operator=RuleOperator.EQ,
                        fact_key="is_bpl",
                        value=True,
                    ),
                    RuleNode(
                        rule_id="rule_sg_general_cap",
                        operator=RuleOperator.LTE,
                        fact_key="family_annual_income_inr",
                        value=21000,
                    ),
                ],
            ),
        ],
    )
    rules.extend([rule_shravan_bal, rule_sgnay])

    # 4. Build 50 Schemes
    for spec in SCHEME_SPECS:
        (
            sch_id,
            slug,
            title_en,
            title_hi,
            title_mr,
            level,
            state_code,
            authority,
            url,
            src_type,
            beneficiaries,
            benefit_type,
            amount_inr,
            amount_status,
            benefit_summary,
            elig_summary,
            channels,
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

        if sch_id == "sch_sw_shravan_bal":
            rule_group_id = rule_shravan_bal.rule_id
            dg_ids = [
                "dg_sw_identity_age_mh",
                "dg_sw_income_or_bpl",
                "dg_sw_bank_dbt",
            ]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_sb_1_docs",
                    title=_loc("Verify Age, Domicile & Income/BPL Documents"),
                    description=_loc("Obtain Tehsildar Income & Domicile Certificates via Aaple Sarkar if not held."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://aaplesarkar.mahaonline.gov.in/",
                    required_doc_group_ids=["dg_sw_identity_age_mh", "dg_sw_income_or_bpl"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_sb_2_submit",
                    title=_loc("Submit Shravan Bal Application at Tehsil / Aaple Sarkar"),
                    description=_loc("Submit application form with Aadhaar-seeded bank passbook for DBT verification."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://sjsa.maharashtra.gov.in/",
                    required_doc_group_ids=["dg_sw_bank_dbt"],
                ),
            ]
        elif sch_id == "sch_sw_sanjay_gandhi_niradhar":
            rule_group_id = rule_sgnay.rule_id
            dg_ids = [
                "dg_sw_identity_age_mh",
                "dg_sw_income_or_bpl",
                "dg_sw_conditional_disability",
                "dg_sw_bank_dbt",
            ]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_sg_1_prereq",
                    title=_loc("Prepare Income/BPL & Category Certificates"),
                    description=_loc("Ensure Income Certificate (<=21k, or <=50k for Divyang) and UDID if applicable."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://aaplesarkar.mahaonline.gov.in/",
                    required_doc_group_ids=[
                        "dg_sw_identity_age_mh",
                        "dg_sw_income_or_bpl",
                        "dg_sw_conditional_disability",
                    ],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_sg_2_submit",
                    title=_loc("Submit SGNAY Application to Tehsildar / Collector Office"),
                    description=_loc("Submit form with DBT bank passbook at Sanjay Gandhi Niradhar branch or Aaple Sarkar."),
                    channel=ApplicationChannel.OFFLINE,
                    portal_url="https://sjsa.maharashtra.gov.in/",
                    required_doc_group_ids=["dg_sw_bank_dbt"],
                ),
            ]

        schemes.append(
            Scheme(
                scheme_id=sch_id,
                canonical_slug=slug,
                sector="social_welfare",
                title=_loc(title_en, title_hi, title_mr),
                short_description=_loc(benefit_summary),
                jurisdiction=JurisdictionScope(level=level, state_code=state_code),
                beneficiaries=beneficiaries,
                benefits=BenefitDetail(
                    benefit_type=benefit_type,
                    amount_inr=amount_inr,
                    amount_status=amount_status,
                    unknown_reason=(
                        "Exact benefit amount varies by category/state top-up or is non-monetary."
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
                deadline_status="ongoing",
                application_steps=steps,
                active_version_id=f"{sch_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
                last_reviewed_at=NOW,
                is_synthetic=False,
            )
        )

    # 5. Prerequisite Edges linking Workflows 1 & 2 to Services
    edges.extend(
        [
            PrerequisiteEdge(
                edge_id="edge_sb_income_cert",
                source_entity_type="scheme",
                source_entity_id="sch_sw_shravan_bal",
                target_service_id="svc_aaple_sarkar_income_cert",
                required_doc_type_id="doc_income_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_sb_domicile_cert",
                source_entity_type="scheme",
                source_entity_id="sch_sw_shravan_bal",
                target_service_id="svc_aaple_sarkar_domicile_cert",
                required_doc_type_id="doc_mh_domicile",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_sb_aadhaar_update",
                source_entity_type="scheme",
                source_entity_id="sch_sw_shravan_bal",
                target_service_id="svc_uidai_aadhaar_update",
                required_doc_type_id="doc_aadhaar",
                edge_type=PrerequisiteEdgeType.CORRECTS,
                priority=3,
            ),
            PrerequisiteEdge(
                edge_id="edge_sg_income_cert",
                source_entity_type="scheme",
                source_entity_id="sch_sw_sanjay_gandhi_niradhar",
                target_service_id="svc_aaple_sarkar_income_cert",
                required_doc_type_id="doc_income_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_sg_domicile_cert",
                source_entity_type="scheme",
                source_entity_id="sch_sw_sanjay_gandhi_niradhar",
                target_service_id="svc_aaple_sarkar_domicile_cert",
                required_doc_type_id="doc_mh_domicile",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_sg_udid_card",
                source_entity_type="scheme",
                source_entity_id="sch_sw_sanjay_gandhi_niradhar",
                target_service_id="svc_udid_disability_card",
                required_doc_type_id="doc_udid_card",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=3,
            ),
        ]
    )

    counts = validate_knowledge_base_integrity(
        schemes=schemes,
        services=services,
        sources=sources,
        source_versions=source_versions,
        document_types=doc_types,
        document_groups=doc_groups,
        prerequisite_edges=edges,
    )

    def _write_json(subdir: str, filename: str, items: List[Any]) -> None:
        folder = DATA_DIR / subdir
        folder.mkdir(parents=True, exist_ok=True)
        (folder / filename).write_text(
            json.dumps([item.model_dump(mode="json") for item in items], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    _write_json("schemes", "social_welfare.json", schemes)
    _write_json("services", "social_welfare_services.json", services)
    _write_json("sources", "social_welfare_sources.json", sources)
    _write_json("source_versions", "social_welfare_source_versions.json", source_versions)
    _write_json("document_types", "social_welfare_doc_types.json", doc_types)
    _write_json("document_groups", "social_welfare_doc_groups.json", doc_groups)
    _write_json("prerequisite_edges", "social_welfare_edges.json", edges)
    _write_json("eligibility_rules", "social_welfare_rules.json", rules)

    # Write sector-wise coverage & source verification report
    reports_dir = DATA_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_payload: Dict[str, Any] = {
        "sector": "social_welfare",
        "generated_at": NOW.isoformat(),
        "counts": counts,
        "workflow_bundles": 2,
        "lifecycle_status": "DRAFT",
        "source_verification_status": "PENDING_HUMAN_REVIEW",
        "snapshot_status": "curated_checksum_pending_live_snapshot",
    }
    (reports_dir / "social_welfare_coverage.json").write_text(
        json.dumps(report_payload, indent=2), encoding="utf-8"
    )
    (reports_dir / "social_welfare_coverage.md").write_text(
        "\n".join(
            [
                "# Social Welfare Sector Coverage & Source Verification Report",
                "",
                f"- **Curated Schemes (`DRAFT`):** {counts['schemes']} / 50 target",
                f"- **Prerequisite Services (`DRAFT`):** {counts['services']}",
                f"- **Official Sources (`PENDING` human review):** {counts['sources']}",
                f"- **Immutable Source Versions:** {counts['source_versions']}",
                f"- **Detailed Workflow Bundles:** 2 (`sch_sw_shravan_bal`, `sch_sw_sanjay_gandhi_niradhar`)",
                f"- **Document Types / Groups / Prerequisite Edges:** {counts['document_types']} / {counts['document_groups']} / {counts['prerequisite_edges']}",
                "- **Shortfall:** 0 schemes (50 / 50 curated). All records remain in `DRAFT` until explicit human reviewer approval and live HTTP snapshot re-verification.",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(report_payload, indent=2))


if __name__ == "__main__":
    build_knowledge_base()
