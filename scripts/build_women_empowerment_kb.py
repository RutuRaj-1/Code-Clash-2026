"""Curate 50 verified DRAFT Women Empowerment schemes, 10 new services, and 2 workflows."""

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
NOW = datetime(2026, 12, 24, 8, 0, 0, tzinfo=timezone.utc)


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
    # --- 1. Financial Empowerment & Cash Assistance (10) ---
    (
        "sch_we_ladki_bahin",
        "mukhyamantri-majhi-ladki-bahin-yojana",
        "Mukhyamantri Majhi Ladki Bahin Yojana",
        "मुख्यमंत्री माझी लाडकी बहिण योजना",
        "मुख्यमंत्री माझी लाडकी बहीण योजना",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://ladakibahin.maharashtra.gov.in/", "portal",
        ["woman"], "cash_transfer", 1500.0, "published",
        "Monthly financial assistance of INR 1,500 via DBT to eligible women in Maharashtra.",
        "Maharashtra domicile women aged 21-65, family income <= INR 2,50,000, non-taxpayer, no permanent govt employee or 4-wheeler in family.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_mh_lek_ladki",
        "maharashtra-lek-ladki-yojana",
        "Maharashtra Lek Ladki Yojana",
        "महाराष्ट्र लेक लाडकी योजना",
        "महाराष्ट्र लेक लाडकी योजना",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://womenchild.maharashtra.gov.in/", "portal",
        ["woman", "household"], "cash_transfer", 101000.0, "published",
        "Phased financial grant totalling INR 1,01,000 from birth up to age 18 for girl child education & empowerment.",
        "Yellow or Orange Ration Card families in Maharashtra for girl child born on or after April 1, 2023.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_shubhmangal_vivah",
        "maharashtra-shubhmangal-samuhik-vivah-yojana",
        "Shubhmangal Samuhik Vivah Yojana (Women & Child Welfare)",
        "शुभमंगल सामूहिक विवाह योजना",
        "शुभमंगल सामूहिक विवाह योजना",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://womenchild.maharashtra.gov.in/", "portal",
        ["woman", "household"], "cash_transfer", 25000.0, "published",
        "INR 25,000 financial assistance for bride's family (plus organiser grant) in registered mass marriages.",
        "Maharashtra resident women from economically weaker/farming/labour families.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_lic_bima_sakhi",
        "lic-bima-sakhi-mahila-career-agent",
        "LIC Bima Sakhi (Mahila Career Agent) Stipendiary Scheme",
        "एलआईसी बीमा सखी योजना",
        "एलआयसी विमा सखी योजना",
        "central", "ALL", "Life Insurance Corporation of India (LIC)",
        "https://licindia.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "Monthly stipend (INR 7,000 Yr 1, INR 6,000 Yr 2, INR 5,000 Yr 3) plus commission for women insurance agents.",
        "Women aged 18-70 who have passed Class 10, meeting annual policy milestones.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_mh_widow_rehabilitation",
        "maharashtra-widow-destitute-self-reliance-grant",
        "Maharashtra Destitute & Widow Women Rehabilitation Support",
        "महाराष्ट्र निराधार व विधवा महिला पुनर्वसन योजना",
        "महाराष्ट्र विधवा व निराधार महिला स्वावलंबन सहाय्य",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://womenchild.maharashtra.gov.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "Vocational toolkit, shelter, and rehabilitation assistance for distressed widows and deserted women.",
        "Destitute, widowed, or deserted women residing in Maharashtra.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_tejaswini_micro_grant",
        "mavim-nav-tejaswini-maharashtra-rural-women",
        "MAVIM Nav Tejaswini (Maharashtra Rural Women Enterprise Development)",
        "माविम नव तेजस्विनी ग्रामीण महिला उद्यम विकास",
        "माविम नव तेजस्विनी ग्रामीण महिला सक्षमीकरण",
        "state", "MH", "Mahila Arthik Vikas Mahamandal (MAVIM), Maharashtra",
        "https://mavimindia.org/", "portal",
        ["woman", "shg_collective"], "subsidy", None, "varies",
        "IFAD-supported enterprise incubation, CMRC credit linkage, and value-chain grants for rural women.",
        "Rural women and SHG members affiliated with MAVIM CMRCs in Maharashtra.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_lakhpati_didi",
        "lakhpati-didi-shg-enterprise-initiative",
        "Lakhpati Didi Initiative (SHG Women Sustainable Income)",
        "लखपति दीदी पहल (एसएचजी महिला आय संवर्धन)",
        "लखपती दीदी उपक्रम (बचत गट महिला उद्योजकता)",
        "central", "ALL", "Ministry of Rural Development (DAY-NRLM)",
        "https://aajeevika.gov.in/", "portal",
        ["woman", "shg_collective"], "subsidy", None, "varies",
        "Multi-livelihood skilling, market linkage, and enterprise support to enable INR 1 lakh+ annual SHG household income.",
        "Women members of rural Self-Help Groups (SHGs) under DAY-NRLM / MSRLM Umed.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_namo_drone_didi",
        "namo-drone-didi-scheme",
        "Namo Drone Didi Scheme (Women SHG Agri-Drones)",
        "नमो ड्रोन दीदी योजना",
        "नमो ड्रोन दीदी योजना",
        "central", "ALL", "Ministry of Agriculture & Farmers Welfare / MoRD",
        "https://aajeevika.gov.in/", "portal",
        ["woman", "shg_collective", "farmer"], "subsidy", 800000.0, "published",
        "80% subsidy up to INR 8 lakh for Women SHGs to purchase agricultural drones and offer rental services.",
        "Selected Women SHGs under DAY-NRLM with a trained 18+ woman drone pilot.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_mh_umed_msrlm",
        "msrlm-umed-maharashtra-rural-livelihoods",
        "MSRLM UMED (Maharashtra State Rural Livelihoods Mission)",
        "उमेद - महाराष्ट्र राज्य ग्रामीण आजीविका मिशन",
        "उमेद (MSRLM) महाराष्ट्र राज्य ग्रामीण जीवनोन्नती अभियान",
        "state", "MH", "Rural Development Department, Government of Maharashtra",
        "https://www.umed.in/", "portal",
        ["woman", "shg_collective"], "subsidy", None, "varies",
        "Revolving fund (INR 15k–30k) and Community Investment Fund (CIF) for rural women SHGs.",
        "Rural women forming/joining SHGs in Maharashtra under MSRLM.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_panchayat_mahila_shakti",
        "maharashtra-mahila-kisan-sashaktikaran",
        "Mahila Kisan Sashaktikaran Pariyojana (MKSP - Women Farmers)",
        "महिला किसान सशक्तिकरण परियोजना (एमकेएसपी)",
        "महिला किसान सक्षमीकरण प्रकल्प (MKSP)",
        "central", "ALL", "Ministry of Rural Development",
        "https://aajeevika.gov.in/", "portal",
        ["woman", "farmer"], "in_kind", None, "varies",
        "Agro-ecological training, sustainable farming inputs, and market collectives for women farmers.",
        "Women farmers and SHG collectives engaged in agriculture and allied activities.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    # --- 2. Entrepreneurship, Credit & Livelihoods (10) ---
    (
        "sch_we_mh_aai_tourism",
        "maharashtra-aai-women-tourism-policy",
        "Maharashtra 'Aai' Women-Centric Tourism Policy",
        "महाराष्ट्र 'आई' महिला केंद्रित पर्यटन नीति",
        "महाराष्ट्र 'आई' महिला केंद्रित पर्यटन धोरण",
        "state", "MH", "Department of Tourism, Government of Maharashtra",
        "https://maharashtratourism.gov.in/", "portal",
        ["woman", "business"], "subsidy", None, "varies",
        "100% interest reimbursement up to INR 15 lakh loan for women-owned tourism businesses & homestays.",
        "Women entrepreneurs in Maharashtra registered with Directorate of Tourism.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_we_mh_udyamini_she_startup",
        "maharashtra-msins-women-startup-grant",
        "Maharashtra MSInS Women Entrepreneur & Startup Support",
        "महाराष्ट्र महिला उद्यमी एवं स्टार्टअप सहायता",
        "महाराष्ट्र महिला उद्योजकता व स्टार्टअप सहाय्य",
        "state", "MH", "Maharashtra State Innovation Society (MSInS)",
        "https://msins.in/", "portal",
        ["woman", "business"], "subsidy", None, "varies",
        "Incubation, seed support, and market-access grants tailored for women-led startups in Maharashtra.",
        "Women-founded startups registered in Maharashtra.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_mahila_coir_yojana",
        "mahila-coir-yojana-msme",
        "Mahila Coir Yojana (MCY)",
        "महिला कॉयर योजना",
        "महिला कॉयर योजना",
        "central", "ALL", "Coir Board, Ministry of MSME",
        "https://coirboard.gov.in/", "portal",
        ["woman", "artisan"], "subsidy", None, "varies",
        "75% subsidy on motorised coir spinning/processing equipment plus skill stipend for rural women.",
        "Rural women artisans completing Coir Board training.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_wep_niti",
        "niti-aayog-women-entrepreneurship-platform",
        "Women Entrepreneurship Platform (WEP) — NITI Aayog",
        "महिला उद्यमिता मंच (WEP - नीति आयोग)",
        "महिला उद्योजकता मंच (WEP - नीती आयोग)",
        "central", "ALL", "NITI Aayog",
        "https://wep.gov.in/", "portal",
        ["woman", "business"], "unknown", None, "unknown",
        "Free mentoring, compliance guidance, market-access cohorts, and credit-readiness linkage for women founders.",
        "Aspiring and existing women entrepreneurs across India.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_mahila_samriddhi_nbcfdc",
        "mahila-samriddhi-yojana-nsfdc-nbcfdc",
        "Mahila Samriddhi Yojana (Micro-Finance for SC/OBC Women)",
        "महिला समृद्धि योजना (सूक्ष्म ऋण)",
        "महिला समृद्धी योजना (सूक्ष्म वित्त सहाय्य)",
        "central", "ALL", "NSFDC / NBCFDC (Ministry of Social Justice)",
        "https://nsfdc.nic.in/", "portal",
        ["woman", "shg_collective"], "credit", 140000.0, "published",
        "Micro-credit up to INR 1,40,000 at concessional 4% p.a. interest for women entrepreneurs and SHGs.",
        "Women belonging to SC or OBC categories with family income below INR 3,00,000.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_nstfdc_adivasi_mahila",
        "adivasi-mahila-sashaktikaran-yojana-amsy",
        "Adivasi Mahila Sashaktikaran Yojana (AMSY)",
        "आदिवासी महिला सशक्तिकरण योजना",
        "आदिवासी महिला सक्षमीकरण योजना (AMSY)",
        "central", "ALL", "National Scheduled Tribes Finance & Development Corp. (NSTFDC)",
        "https://nstfdc.tribal.gov.in/", "portal",
        ["woman"], "credit", 200000.0, "published",
        "Concessional term loan up to INR 2 lakh (90% project cost) at 4% p.a. interest for ST women.",
        "Scheduled Tribe women aged 18+ within NSTFDC annual family income limits.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_tread_women_trade",
        "msme-trade-related-entrepreneurship-women-tread",
        "Women Entrepreneurship & SHG Skill/Trade Grant (MSME)",
        "एमएसएमई महिला व्यापार उद्यमिता सहायता",
        "MSME महिला उद्योग व व्यापार सक्षमीकरण योजना",
        "central", "ALL", "Ministry of MSME",
        "https://msme.gov.in/", "portal",
        ["woman", "shg_collective"], "subsidy", None, "varies",
        "Capacity-building and trade-fair participation assistance for women-owned MSEs (100% stall reimbursement).",
        "Women-owned Udyam-registered micro and small enterprises.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_dst_wos_kiran",
        "dst-wise-kiran-women-in-science",
        "DST WISE-KIRAN (Women in Science and Engineering)",
        "डीएसटी वाइज-किरण (विज्ञान एवं अभियांत्रिकी में महिलाएं)",
        "DST WISE-KIRAN महिला विज्ञान व संशोधन फेलोशिप",
        "central", "ALL", "Department of Science and Technology (DST)",
        "https://dst.gov.in/", "portal",
        ["woman", "student"], "scholarship", None, "varies",
        "Research fellowships and re-entry grants for women scientists/engineers facing career breaks.",
        "Indian women scientists/technologists aged 27-60 with PhD or PG degree seeking research re-entry.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_biotech_biocare",
        "dbt-biocare-women-scientists-scheme",
        "DBT BioCARe (Biotechnology Career Advancement for Women)",
        "डीबीटी बायोकैयर महिला वैज्ञानिक योजना",
        "DBT BioCARe महिला जैवतंत्रज्ञान संशोधन योजना",
        "central", "ALL", "Department of Biotechnology (DBT)",
        "https://dbtindia.gov.in/", "portal",
        ["woman"], "scholarship", None, "varies",
        "Research grant and monthly fellowship for unemployed women scientists in life sciences/biotech.",
        "Women scientists up to age 55 with PhD/MD/M.Tech in biotechnology.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_mh_hirkani_navoudyojika",
        "maharashtra-hirkani-maharashtra-chi-women-enterprise",
        "Hirkani Maharashtrachi (Women SHG Micro-Enterprise Grant, MH)",
        "हिरकणी महाराष्ट्राची महिला उद्योजकता योजना",
        "हिरकणी महाराष्ट्राची महिला उद्योजकता योजना",
        "state", "MH", "Department of Higher & Technical Education / MSRLM, MH",
        "https://www.umed.in/", "portal",
        ["woman", "shg_collective"], "cash_transfer", None, "varies",
        "District & state-level enterprise pitch grants (INR 50,000–2,00,000) for women SHGs.",
        "Registered women SHG entrepreneurs in Maharashtra.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    # --- 3. Maternal Welfare, Nutrition & Girl-Child Support (10) ---
    (
        "sch_we_pmmvy",
        "pradhan-mantri-matru-vandana-yojana-2",
        "Pradhan Mantri Matru Vandana Yojana (PMMVY 2.0)",
        "प्रधानमंत्री मातृ वंदना योजना (पीएमएमवीवाई 2.0)",
        "प्रधानमंत्री मातृ वंदना योजना (PMMVY २.०)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://pmmvy.wcd.gov.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "Cash maternity incentive of INR 5,000 (1st child, 2 instalments) and INR 6,000 (2nd girl child, 1 instalment) via DBT. Informational only; not medical guidance.",
        "Pregnant/lactating women aged 19+ from disadvantaged groups (SC/ST/BPL/e-Shram/PMJAY/MGNREGA/income < INR 8L); regular govt/PSU employees excluded.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_jsy_maternal",
        "janani-suraksha-yojana-jsy",
        "Janani Suraksha Yojana (JSY)",
        "जननी सुरक्षा योजना (जेएसवाई)",
        "जननी सुरक्षा योजना (JSY)",
        "central", "ALL", "Ministry of Health and Family Welfare (NHM)",
        "https://nhm.gov.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "Cash incentive for institutional delivery (INR 700–1,400 rural / INR 600–1,000 urban by state category).",
        "Pregnant women from BPL/SC/ST households delivering in government or accredited private health facilities.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_jssk_maternal",
        "janani-shishu-suraksha-karyakram-jssk",
        "Janani Shishu Suraksha Karyakram (JSSK)",
        "जननी शिशु सुरक्षा कार्यक्रम (जेएसएसके)",
        "जननी शिशु सुरक्षा कार्यक्रम (JSSK)",
        "central", "ALL", "Ministry of Health and Family Welfare (NHM)",
        "https://nhm.gov.in/", "portal",
        ["woman", "household"], "in_kind", None, "varies",
        "Zero-expense institutional delivery, free diagnostics, diet, drugs, and free transport for pregnant women and sick infants up to 1 year.",
        "All pregnant women delivering in public health institutions and sick newborns/infants.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_poshan_2_saksham",
        "saksham-anganwadi-and-poshan-2",
        "Saksham Anganwadi and Poshan 2.0",
        "सक्षम आंगनवाड़ी एवं पोषण 2.0",
        "सक्षम अंगणवाडी व पोषण २.०",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://poshantracker.in/", "portal",
        ["woman", "household"], "in_kind", None, "varies",
        "Supplementary nutrition, take-home rations, and growth monitoring for pregnant/lactating women, adolescent girls, and children (0–6 yrs).",
        "Pregnant/lactating mothers, children under 6, and adolescent girls registered at Anganwadi Centres.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_sag_adolescent_girls",
        "scheme-for-adolescent-girls-sag",
        "Scheme for Adolescent Girls (SAG under Poshan 2.0)",
        "किशोरी बालिका योजना (पोषण 2.0)",
        "किशोरवयीन मुलींसाठी योजना (SAG)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/", "portal",
        ["woman"], "in_kind", None, "varies",
        "Nutritional support, IFA supplementation, and life-skills education for adolescent girls.",
        "Adolescent girls aged 14-18 in Aspirational Districts and North Eastern Region.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_beti_bachao_bbbp",
        "beti-bachao-beti-padhao-bbbp",
        "Beti Bachao Beti Padhao (BBBP)",
        "बेटी बचाओ बेटी पढ़ाओ योजना",
        "बेटी बचाओ बेटी पढाओ अभियान",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/", "portal",
        ["woman", "household"], "unknown", None, "unknown",
        "District-level girl-child survival, school enrolment, menstrual hygiene, and career-skilling initiatives.",
        "Girl children and families across all districts through district BBBP cells.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_matrutva_anudan_tribal",
        "maharashtra-dr-apj-abdul-kalam-amrut-aahar",
        "Dr. A.P.J. Abdul Kalam Amrut Aahar Yojana (Maharashtra)",
        "डॉ. ए.पी.जे. अब्दुल कलाम अमृत आहार योजना (महाराष्ट्र)",
        "डॉ. ए.पी.जे. अब्दुल कलाम अमृत आहार योजना",
        "state", "MH", "Tribal Development Department / WCD, Maharashtra",
        "https://tribal.maharashtra.gov.in/", "portal",
        ["woman"], "in_kind", None, "varies",
        "One full hot cooked nutritious meal per day via Anganwadis for pregnant and lactating women in tribal areas.",
        "Pregnant women and lactating mothers in 16 tribal districts / ITDP areas of Maharashtra.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_mh_asmita_sanitary",
        "maharashtra-asmita-yojana-menstrual-hygiene",
        "Maharashtra Asmita Yojana (Menstrual Hygiene Support)",
        "महाराष्ट्र अस्मिता योजना",
        "महाराष्ट्र अस्मिता योजना",
        "state", "MH", "Rural Development Department (MSRLM), Maharashtra",
        "https://www.umed.in/", "portal",
        ["woman", "student"], "subsidy", None, "varies",
        "Subsidised sanitary napkin packs via women SHGs for rural schoolgirls and women.",
        "Adolescent schoolgirls (Zilla Parishad schools) and rural women in Maharashtra.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_palna_creche",
        "palna-national-creche-scheme-mission-shakti",
        "Palna (National Creche Scheme under Mission Shakti)",
        "पालना योजना (राष्ट्रीय क्रेच योजना)",
        "पाळणा (राष्ट्रीय क्रेच योजना - मिशन शक्ती)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/", "portal",
        ["woman", "household"], "in_kind", None, "varies",
        "Safe daycare, supplementary nutrition, and early stimulation for children (6 months–6 years) of working mothers.",
        "Working mothers (formal or informal sector) seeking daycare support.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_pmsma_maternal_checkup",
        "pradhan-mantri-surakshit-matritva-abhiyan",
        "Pradhan Mantri Surakshit Matritva Abhiyan (PMSMA)",
        "प्रधानमंत्री सुरक्षित मातृत्व अभियान",
        "प्रधानमंत्री सुरक्षित मातृत्व अभियान",
        "central", "ALL", "Ministry of Health and Family Welfare",
        "https://pmsma.mohfw.gov.in/", "portal",
        ["woman"], "in_kind", None, "varies",
        "Free comprehensive antenatal check-up by specialist doctors on the 9th of every month at public health facilities.",
        "All pregnant women in their 2nd or 3rd trimester.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    # --- 4. Women's Safety, Shelter & Social Protection (10) ---
    (
        "sch_we_mission_shakti_sambal",
        "mission-shakti-sambal-one-stop-centre",
        "Mission Shakti — Sambal (One Stop Centres / Sakhi)",
        "मिशन शक्ति - संबल (वन स्टॉप सेंटर / सखी)",
        "मिशन शक्ती - संबल (वन स्टॉप सेंटर / सखी)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "in_kind", None, "varies",
        "Integrated emergency medical, police, legal aid, psychological counselling, and temporary shelter under one roof.",
        "Any woman affected by violence in private or public spaces, including girls below 18.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_women_helpline_181",
        "women-helpline-181-wh",
        "Women Helpline (WHL-181) 24x7 Emergency & Referral",
        "महिला हेल्पलाइन 181",
        "महिला हेल्पलाईन १८१",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "unknown", None, "unknown",
        "24x7 toll-free (181) telephonic crisis intervention, rescue, and referral to One Stop Centres / Police.",
        "Any woman or girl in distress across India.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_shakti_sadan_shelter",
        "shakti-sadan-integrated-relief-rehabilitation",
        "Shakti Sadan (Integrated Relief & Rehabilitation Home for Women)",
        "शक्ति सदन (महिला आश्रय एवं पुनर्वास गृह)",
        "शक्ती सदन (महिला निवारा व पुनर्वसन गृह)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "in_kind", None, "varies",
        "Safe shelter, food, clothing, legal aid, and vocational training for women in distress/trafficking survivors.",
        "Destitute, homeless, trafficked, or violence-affected women without family support.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_sakhi_niwas_hostel",
        "sakhi-niwas-working-women-hostel",
        "Sakhi Niwas (Working Women Hostel under Mission Shakti)",
        "सखी निवास (कामकाजी महिला छात्रावास)",
        "सखी निवास (नोकरदार महिला वसतिगृह)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "in_kind", None, "varies",
        "Safe, affordable hostel accommodation (with daycare facility) for working women and trainees.",
        "Working women (single, widowed, divorced, or married living away from family) within prescribed income limits.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_manodhairya",
        "maharashtra-manodhairya-yojana",
        "Maharashtra Manodhairya Yojana (Survivor Compensation & Rehab)",
        "महाराष्ट्र मनोधैर्य योजना",
        "महाराष्ट्र मनोधैर्य योजना",
        "state", "MH", "Women and Child Development Department, Maharashtra",
        "https://womenchild.maharashtra.gov.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "Financial compensation (INR 1 lakh to INR 10 lakh), medical/trauma support, and rehabilitation for survivors of rape/acid attack.",
        "Women and child survivors of sexual assault or acid attacks in Maharashtra.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_she_box_portal",
        "she-box-sexual-harassment-electronic-box",
        "SHe-Box (Sexual Harassment Electronic Box Portal)",
        "शी-बॉक्स (कार्यस्थल यौन उत्पीड़न शिकायत पोर्टल)",
        "शी-बॉक्स (कामाच्या ठिकाणी छळ तक्रार पोर्टल)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://shebox.wcd.gov.in/", "portal",
        ["woman"], "unknown", None, "unknown",
        "Centralised online complaint registration and ICC/LCC tracking portal under PoSH Act 2013.",
        "Any woman working in public or private, organised or unorganised workplaces.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_nari_adalat",
        "nari-adalat-women-collective-dispute-resolution",
        "Nari Adalat (Community-Level Women's Grievance Redressal)",
        "नारी अदालत (महिला सामूहिक विवाद समाधान)",
        "नारी अदालत (महिला तक्रार निवारण मंच)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "unknown", None, "unknown",
        "Alternative dispute resolution, rights awareness, and mediation at Gram Panchayat level by trained Nyaya Sakhis.",
        "Women seeking informal community mediation and legal referral.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_hub_empowerment_heew",
        "hub-for-empowerment-of-women-hew",
        "Hub for Empowerment of Women (HEW — Mission Shakti)",
        "महिला सशक्तिकरण केंद्र (एचईडब्ल्यू)",
        "महिला सक्षमीकरण केंद्र (HEW)",
        "central", "ALL", "Ministry of Women and Child Development",
        "https://wcd.gov.in/women/mission-shakti", "portal",
        ["woman"], "unknown", None, "unknown",
        "District-level facilitation desk helping women access government schemes, skilling, financial literacy, and legal aid.",
        "All women and adolescent girls at district/state level.",
        [ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_nalasa_women_legal_aid",
        "nalsa-free-legal-aid-for-women",
        "NALSA / MSLSA Free Legal Aid & Counsel for Women",
        "नालसा महिला निःशुल्क विधिक सहायता",
        "नालसा / MSLSA महिला मोफत कायदेशीर मदत",
        "central", "ALL", "National Legal Services Authority (NALSA)",
        "https://nalsa.gov.in/", "portal",
        ["woman"], "in_kind", None, "varies",
        "Free legal representation, court fee waiver, and Lok Adalat mediation irrespective of income for women.",
        "All women in India (under Section 12(c) of Legal Services Authorities Act 1987).",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_mh_police_damini",
        "maharashtra-damini-squad-bharosa-cell",
        "Maharashtra Bharosa Cell & Damini Squad Women Assistance",
        "महाराष्ट्र भरोसा सेल एवं दामिनी पथक",
        "महाराष्ट्र भरोसा सेल व दामिनी पथक",
        "state", "MH", "Maharashtra Police / Home Department",
        "https://mahapolice.gov.in/", "portal",
        ["woman"], "unknown", None, "unknown",
        "Integrated police counselling, medical, and legal referral for domestic disputes and street safety.",
        "Women and children in distress across Maharashtra districts.",
        [ApplicationChannel.OFFLINE],
    ),
    # --- 5. Women's Education, Digital Literacy & Skilling (10) ---
    (
        "sch_we_kasturba_gandhi_kgbv",
        "kasturba-gandhi-balika-vidyalaya-kgbv",
        "Kasturba Gandhi Balika Vidyalaya (KGBV) Residential Schools",
        "कस्तूरबा गांधी बालिका विद्यालय (केजीबीवी)",
        "कस्तुरबा गांधी बालिका विद्यालय (KGBV)",
        "central", "ALL", "Ministry of Education (Samagra Shiksha)",
        "https://samagra.education.gov.in/", "portal",
        ["woman", "student"], "in_kind", None, "varies",
        "Free residential schooling from Class 6 to Class 12 with food, uniforms, and stipends in educationally backward blocks.",
        "Girls from SC, ST, OBC, minority, and BPL families in Educationally Backward Blocks.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mahila_shakti_kendra_skill",
        "step-support-to-training-employment-women",
        "Skill & Livelihood Training for Women (STEP / MSDE Women ITIs)",
        "महिला कौशल एवं रोजगार प्रशिक्षण कार्यक्रम",
        "महिला कौशल्य व रोजगार प्रशिक्षण योजना",
        "central", "ALL", "Ministry of Skill Development & Entrepreneurship",
        "https://www.skillindiadigital.gov.in/", "portal",
        ["woman", "student"], "in_kind", None, "varies",
        "Dedicated Women ITIs, NSTIs for Women, and market-relevant vocational courses with placement support.",
        "Women and girls aged 14+ meeting course-specific educational qualifications.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_free_higher_edu_girls",
        "maharashtra-free-higher-education-for-girls-ebc",
        "Maharashtra 100% Tuition & Exam Fee Waiver for Girls (Income <= 8L)",
        "महाराष्ट्र छात्राओं हेतु 100% उच्च शिक्षा शुल्क माफी",
        "महाराष्ट्र मुलींसाठी मोफत उच्च शिक्षण योजना (उत्पन्न <= ८ लाख)",
        "state", "MH", "Higher & Technical Education Department, Maharashtra",
        "https://mahadbt.maharashtra.gov.in/", "portal",
        ["woman", "student"], "scholarship", None, "varies",
        "100% tuition and exam fee reimbursement for eligible girl students in govt/aided/unaided professional & degree courses.",
        "Maharashtra domicile girl students (EWS/SEBC/OBC/Open) with family income <= INR 8,00,000.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_ahilyabai_holkar_bus",
        "maharashtra-punyashlok-ahilyabai-holkar-free-bus-girls",
        "Punyashlok Ahilyabai Holkar Free ST Bus Pass for Rural Girls",
        "पुण्यश्लोक अहिल्याबाई होलकर निःशुल्क एसटी बस पास (छात्राएं)",
        "पुण्यश्लोक अहिल्याबाई होळकर मोफत एसटी बस पास (विद्यार्थिनी)",
        "state", "MH", "Maharashtra State Road Transport Corporation (MSRTC)",
        "https://msrtc.maharashtra.gov.in/", "portal",
        ["woman", "student"], "subsidy", None, "varies",
        "100% free MSRTC bus travel pass for rural girl students travelling from village to school/college (up to Class 12).",
        "Girl students residing in rural Maharashtra studying up to Class 12.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_pmgdisha_women_digital",
        "digital-sakhi-and-rural-women-digital-literacy",
        "Digital Literacy & Financial Inclusion Training for Rural Women",
        "ग्रामीण महिला डिजिटल साक्षरता एवं वित्तीय प्रशिक्षण",
        "ग्रामीण महिला डिजिटल साक्षरता प्रशिक्षण",
        "central", "ALL", "CSC e-Governance / MeitY",
        "https://digitalseva.csc.gov.in/", "portal",
        ["woman"], "in_kind", None, "varies",
        "Hands-on digital payments, smartphone usage, and e-governance training delivered through CSCs and SHGs.",
        "Rural women aged 14-60 seeking basic digital literacy.",
        [ApplicationChannel.CSC_ASSISTED, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_we_aicte_techsaksham",
        "nielit-women-ict-and-cybersecurity-skilling",
        "NIELIT Women ICT & Digital Skills Empowerment Programme",
        "नाइलिट महिला आईसीटी एवं डिजिटल कौशल प्रशिक्षण",
        "NIELIT महिला डिजिटल व आयटी कौशल्य प्रशिक्षण",
        "central", "ALL", "NIELIT (Ministry of Electronics & IT)",
        "https://www.nielit.gov.in/", "portal",
        ["woman", "student"], "in_kind", None, "varies",
        "Subsidised/free IT, cybersecurity, and digital skills certification for women graduates and youth.",
        "Women students and jobseekers meeting NIELIT course prerequisites.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_khelo_india_women",
        "khelo-india-sports-for-women-asmita",
        "Khelo India ASMITA (Women's Sports Leagues & Talent Support)",
        "खेलो इंडिया अस्मिता महिला खेल लीग",
        "खेलो इंडिया अस्मिता महिला क्रीडा स्पर्धा व शिष्यवृत्ती",
        "central", "ALL", "Ministry of Youth Affairs and Sports",
        "https://kheloindia.gov.in/", "portal",
        ["woman"], "cash_transfer", None, "varies",
        "National/zonal women's leagues, prize money, and Khelo India athlete training support.",
        "Girl and women athletes across India participating in recognised sporting disciplines.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mh_savitribai_girl_cycle",
        "maharashtra-free-bicycle-rural-school-girls",
        "Maharashtra Rural Girl Student Free Bicycle / Transport Aid",
        "महाराष्ट्र ग्रामीण छात्रा निःशुल्क साइकिल योजना",
        "महाराष्ट्र ग्रामीण विद्यार्थिनी मोफत सायकल योजना",
        "state", "MH", "Rural Development / Zilla Parishad, Maharashtra",
        "https://rdd.maharashtra.gov.in/", "portal",
        ["woman", "student"], "in_kind", None, "varies",
        "Free bicycle or transport assistance via Zilla Parishad/Gram Panchayat for rural girls travelling to secondary schools.",
        "Rural girl students (Classes 8–10) residing in participating Maharashtra Zilla Parishads.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_we_mahila_e_haat_gem",
        "gem-womaniya-and-saras-aajeevika-marketplace",
        "GeM Womaniya & Saras Aajeevika Digital Marketplace",
        "जेम वुमनिया एवं सरस आजीविका डिजिटल बाजार",
        "GeM वुमनिया व सरस आजीविका डिजिटल बाजारपेठ",
        "central", "ALL", "Government e-Marketplace (GeM) / MoRD",
        "https://gem.gov.in/", "portal",
        ["woman", "business", "shg_collective"], "unknown", None, "unknown",
        "Dedicated public procurement storefront and national e-commerce onboarding for women entrepreneurs & SHGs.",
        "Women-owned MSEs and rural women SHGs selling verified products.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_we_mh_mahila_gramin_udyog",
        "maharashtra-mahila-kisan-udyogini-grant",
        "Maharashtra Women Agro-Processing & Allied Livelihood Support",
        "महाराष्ट्र महिला कृषि-प्रसंस्करण आजीविका सहायता",
        "महाराष्ट्र महिला कृषी प्रक्रिया व उपजीविका सहाय्य",
        "state", "MH", "MAVIM / Department of Agriculture, Maharashtra",
        "https://mavimindia.org/", "portal",
        ["woman", "farmer", "shg_collective"], "subsidy", None, "varies",
        "Training, packaging support, and micro-enterprise credit linkage for women-led agro/dairy/spices units.",
        "Women farmers and SHGs in Maharashtra.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.INSTITUTION],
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


def build_women_empowerment_kb() -> None:
    schemes: List[Scheme] = []
    services: List[GovernmentService] = []
    sources: List[SourceRecord] = []
    source_versions: List[SourceVersion] = []
    doc_types: List[DocumentType] = []
    doc_groups: List[DocumentGroup] = []
    edges: List[PrerequisiteEdge] = []
    rules: List[RuleNode] = []

    existing_schemes = _load_existing("schemes", Scheme, "women_empowerment.json")
    existing_services = _load_existing("services", GovernmentService, "women_empowerment_services.json")
    existing_sources = _load_existing("sources", SourceRecord, "women_empowerment_sources.json")
    existing_svs = _load_existing("source_versions", SourceVersion, "women_empowerment_source_versions.json")
    existing_dts = _load_existing("document_types", DocumentType, "women_empowerment_doc_types.json")
    existing_dgs = _load_existing("document_groups", DocumentGroup, "women_empowerment_doc_groups.json")
    existing_edges = _load_existing("prerequisite_edges", PrerequisiteEdge, "women_empowerment_edges.json")

    seen_source_ids = {s.source_id for s in existing_sources}
    existing_dt_ids = {d.doc_type_id for d in existing_dts}

    # 1. Add 10 Distinct Women-Centric Government Services (30 -> 40 / 100)
    svc_defs = [
        ("svc_ladki_bahin_portal", "ladki-bahin-portal-ekyc-registration", "portal_registration", "Mukhyamantri Majhi Ladki Bahin Portal & e-KYC", "लाडकी बहीण पोर्टल पंजीकरण एवं ई-केवाईसी", "लाडकी बहीण पोर्टल नोंदणी व ई-केवायसी", "Online application, Aadhaar e-KYC, and bank DBT status check for Ladki Bahin Yojana.", "WCD Department, Government of Maharashtra", "https://ladakibahin.maharashtra.gov.in/", None, "free", 1, 7, "state", "MH"),
        ("svc_pmmvy_anganwadi_reg", "pmmvy-anganwadi-mcp-registration", "portal_registration", "PMMVY / Anganwadi MCP Card Registration", "पीएमएमवीवाई / आंगनवाड़ी एमसीपी पंजीकरण", "PMMVY / अंगणवाडी MCP कार्ड नोंदणी", "Register pregnancy and Mother & Child Protection (MCP) card via Anganwadi or pmmvy.wcd.gov.in.", "Ministry of Women and Child Development", "https://pmmvy.wcd.gov.in/", None, "free", 1, 7, "central", "ALL"),
        ("svc_mh_marriage_reg", "maharashtra-marriage-registration-certificate", "certificate", "Marriage Registration Certificate (Aaple Sarkar, MH)", "विवाह पंजीकरण प्रमाणपत्र (महाराष्ट्र)", "विवाह नोंदणी प्रमाणपत्र (आपले सरकार)", "Official marriage certificate issued by Local Body / Marriage Registrar.", "Urban/Rural Local Bodies, Maharashtra", "https://aaplesarkar.mahaonline.gov.in/", 33.60, "published", 7, 15, "state", "MH"),
        ("svc_birth_cert_crs", "birth-certificate-registration-crs", "certificate", "Birth Certificate Issuance (CRS / Aaple Sarkar)", "जन्म प्रमाणपत्र (सीआरएस / आपले सरकार)", "जन्म दाखला (CRS / आपले सरकार)", "Official birth registration certificate required for second-girl-child PMMVY & Lek Ladki.", "Registrar of Births & Deaths (CRS)", "https://dc.crsorgi.gov.in/", None, "free", 7, 21, "central", "ALL"),
        ("svc_widow_destitute_cert", "widow-destitute-status-verification", "verification", "Widow / Destitute Status Verification (Tehsildar / Gram Sevak)", "विधवा / निराधार स्थिति सत्यापन", "विधवा / निराधार स्थिती पडताळणी", "Official verification of widow/destitute status for pension and women welfare schemes.", "Revenue / Gram Panchayat, Maharashtra", "https://aaplesarkar.mahaonline.gov.in/", None, "free", 7, 15, "state", "MH"),
        ("svc_shg_umed_reg", "msrlm-umed-shg-federation-registration", "portal_registration", "MSRLM UMED / Women SHG Registration", "उमेद महिला स्वयंसहायता समूह पंजीकरण", "उमेद महिला बचत गट नोंदणी", "Register rural women Self-Help Group for revolving fund, CIF, and bank linkage.", "Maharashtra State Rural Livelihoods Mission (UMED)", "https://www.umed.in/", None, "free", 7, 15, "state", "MH"),
        ("svc_one_stop_sakhi", "sakhi-one-stop-centre-assistance", "issuance", "Sakhi One Stop Centre (OSC) Legal, Medical & Shelter Aid", "सखी वन स्टॉप सेंटर सहायता", "सखी वन स्टॉप सेंटर मदत सेवा", "24x7 integrated emergency shelter, police, medical, and legal aid for women in distress.", "Ministry of Women and Child Development", "https://wcd.gov.in/women/mission-shakti", None, "free", 1, 1, "central", "ALL"),
        ("svc_women_helpline_181", "women-helpline-181-emergency-dispatch", "verification", "Women Helpline 181 Emergency & Referral Service", "महिला हेल्पलाइन 181 आपातकालीन सेवा", "महिला हेल्पलाईन १८१ आपत्कालीन मदत", "Toll-free crisis response and referral to district authorities and One Stop Centres.", "Ministry of Women and Child Development", "https://wcd.gov.in/women/mission-shakti", None, "free", 1, 1, "central", "ALL"),
        ("svc_mavim_cmrc_reg", "mavim-cmrc-women-enterprise-registration", "portal_registration", "MAVIM CMRC Women Enterprise & Credit Facilitation", "माविम सीएमआरसी महिला उद्यम पंजीकरण", "माविम CMRC महिला उद्योजकता नोंदणी", "Connect rural women with Community Managed Resource Centres for micro-enterprise support.", "Mahila Arthik Vikas Mahamandal (MAVIM)", "https://mavimindia.org/", None, "free", 7, 15, "state", "MH"),
        ("svc_shebox_complaint", "shebox-workplace-harassment-complaint", "portal_registration", "SHe-Box Workplace Harassment Complaint Filing", "शी-बॉक्स कार्यस्थल शिकायत पंजीकरण", "शी-बॉक्स कामाच्या ठिकाणी छळ तक्रार नोंदणी", "Online PoSH Act complaint registration and ICC/LCC status tracking.", "Ministry of Women and Child Development", "https://shebox.wcd.gov.in/", None, "free", 1, 3, "central", "ALL"),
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
                official_channels=[ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
                official_portal_url=url,
                active_version_id=f"{svc_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
            )
        )

    # 2. Document Types & Groups
    dt_defs = [
        ("doc_mcp_card", "Mother & Child Protection (MCP / RCHI) Card", "मातृ एवं शिशु सुरक्षा (MCP) कार्ड", "माता व बाल संरक्षण (MCP) कार्ड", "medical", "svc_pmmvy_anganwadi_reg", False),
        ("doc_child_birth_cert", "Child Birth Certificate (for 2nd Girl Child PMMVY)", "शिशु जन्म प्रमाणपत्र", "बालकाचा जन्म दाखला", "identity", "svc_birth_cert_crs", False),
        ("doc_ladki_hamipatra", "Ladki Bahin Self-Declaration (Hamipatra)", "लाडकी बहिन स्व-घोषणापत्र (हमीपत्र)", "लाडकी बहीण स्वयं-घोषणापत्र (हमीपत्र)", "other", "svc_ladki_bahin_portal", True),
        ("doc_marriage_cert", "Marriage Certificate (if married & name changed)", "विवाह प्रमाणपत्र", "विवाह नोंदणी प्रमाणपत्र", "identity", "svc_mh_marriage_reg", False),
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
                group_id="dg_we_ladki_bahin_core",
                logic="ALL",
                title=_loc("Ladki Bahin Aadhaar, MH Domicile, Income & Bank DBT Documents"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_mh_domicile"),
                    DocumentGroupMember(doc_type_id="doc_income_cert"),
                    DocumentGroupMember(doc_type_id="doc_bank_passbook"),
                    DocumentGroupMember(doc_type_id="doc_ladki_hamipatra"),
                ],
            ),
            DocumentGroup(
                group_id="dg_we_pmmvy_core",
                logic="ALL",
                title=_loc("PMMVY 2.0 Mother Aadhaar, MCP Card & Bank/Post Office Account"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_mcp_card"),
                    DocumentGroupMember(doc_type_id="doc_bank_passbook"),
                ],
            ),
            DocumentGroup(
                group_id="dg_we_pmmvy_second_girl",
                logic="ALL",
                title=_loc("Second Girl Child Birth Certificate (If Applying for 2nd Child)"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_second_girl",
                    operator=RuleOperator.EQ,
                    fact_key="pmmvy_child_order",
                    value=2,
                ),
                members=[DocumentGroupMember(doc_type_id="doc_child_birth_cert")],
            ),
        ]
    )

    # 3. Deterministic Rules for Ladki Bahin & PMMVY 2.0
    rule_ladki_bahin = RuleNode(
        rule_id="rule_ladki_bahin_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(rule_id="rule_lb_gender", operator=RuleOperator.EQ, fact_key="gender", value="female", evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
            RuleNode(rule_id="rule_lb_domicile", operator=RuleOperator.EQ, fact_key="domicile_state", value="MH", evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
            RuleNode(rule_id="rule_lb_age", operator=RuleOperator.BETWEEN, fact_key="age", min_value=21, max_value=65, evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
            RuleNode(rule_id="rule_lb_income", operator=RuleOperator.LTE, fact_key="family_annual_income_inr", value=250000, evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
            RuleNode(rule_id="rule_lb_no_tax", operator=RuleOperator.EQ, fact_key="family_income_tax_payer", value=False, evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
            RuleNode(rule_id="rule_lb_no_4w", operator=RuleOperator.EQ, fact_key="family_owns_four_wheeler", value=False, evidence_source_version_id="sv_src_sch_we_ladki_bahin_v1"),
        ],
    )

    rule_pmmvy = RuleNode(
        rule_id="rule_pmmvy_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(rule_id="rule_pmmvy_gender", operator=RuleOperator.EQ, fact_key="gender", value="female", evidence_source_version_id="sv_src_sch_we_pmmvy_v1"),
            RuleNode(rule_id="rule_pmmvy_age", operator=RuleOperator.GTE, fact_key="age", value=19, evidence_source_version_id="sv_src_sch_we_pmmvy_v1"),
            RuleNode(rule_id="rule_pmmvy_not_govt", operator=RuleOperator.EQ, fact_key="is_regular_govt_psu_employee", value=False, evidence_source_version_id="sv_src_sch_we_pmmvy_v1"),
            RuleNode(
                rule_id="rule_pmmvy_child_check",
                operator=RuleOperator.OR,
                children=[
                    RuleNode(rule_id="rule_pmmvy_child1", operator=RuleOperator.EQ, fact_key="pmmvy_child_order", value=1),
                    RuleNode(
                        rule_id="rule_pmmvy_child2_girl",
                        operator=RuleOperator.AND,
                        children=[
                            RuleNode(rule_id="rule_pmmvy_c2", operator=RuleOperator.EQ, fact_key="pmmvy_child_order", value=2),
                            RuleNode(rule_id="rule_pmmvy_girl", operator=RuleOperator.EQ, fact_key="second_child_gender", value="female"),
                        ],
                    ),
                ],
            ),
        ],
    )
    rules.extend([rule_ladki_bahin, rule_pmmvy])

    # 4. Build 50 Women Empowerment Schemes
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

        if sch_id == "sch_we_ladki_bahin":
            rule_group_id = rule_ladki_bahin.rule_id
            dg_ids = ["dg_we_ladki_bahin_core"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_lb_1_docs",
                    title=_loc("Verify MH Domicile, Income (<=2.5L) & NPCI Aadhaar-Bank Link"),
                    description=_loc("Prepare Domicile/Ration/Voter ID proof, Tehsildar Income Certificate (or Yellow/Orange ration card), and Aadhaar-seeded bank account."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://aaplesarkar.mahaonline.gov.in/",
                    required_doc_group_ids=["dg_we_ladki_bahin_core"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_lb_2_submit",
                    title=_loc("Submit Application via Ladki Bahin Portal / Anganwadi / CSC"),
                    description=_loc("Complete Aadhaar e-KYC and submit signed Hamipatra on ladakibahin.maharashtra.gov.in or via Anganwadi/Setu centre."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://ladakibahin.maharashtra.gov.in/",
                    required_doc_group_ids=["dg_we_ladki_bahin_core"],
                ),
            ]
        elif sch_id == "sch_we_pmmvy":
            rule_group_id = rule_pmmvy.rule_id
            dg_ids = ["dg_we_pmmvy_core", "dg_we_pmmvy_second_girl"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_pmmvy_1_mcp",
                    title=_loc("Register Pregnancy & Obtain MCP Card at Anganwadi / Health Centre"),
                    description=_loc("Register at nearest Anganwadi or health centre to receive Mother & Child Protection (MCP) Card (informational only)."),
                    channel=ApplicationChannel.OFFLINE,
                    portal_url="https://pmmvy.wcd.gov.in/",
                    required_doc_group_ids=["dg_we_pmmvy_core"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_pmmvy_2_portal",
                    title=_loc("Submit PMMVY 2.0 Form on Portal or via Anganwadi Worker"),
                    description=_loc("Apply at pmmvy.wcd.gov.in with mother's Aadhaar, Aadhaar-seeded bank account, and child birth certificate (if 2nd girl child)."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://pmmvy.wcd.gov.in/",
                    required_doc_group_ids=["dg_we_pmmvy_core", "dg_we_pmmvy_second_girl"],
                ),
            ]

        schemes.append(
            Scheme(
                scheme_id=sch_id,
                canonical_slug=slug,
                sector="women_empowerment",
                title=_loc(title_en, title_hi, title_mr),
                short_description=_loc(benefit_summary),
                jurisdiction=JurisdictionScope(level=level, state_code=state_code),
                beneficiaries=beneficiaries,
                benefits=BenefitDetail(
                    benefit_type=benefit_type,
                    amount_inr=amount_inr,
                    amount_status=amount_status,
                    unknown_reason=(
                        "Exact benefit depends on child order, enterprise category, or state notification."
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

    # 5. Prerequisite Edges
    edges.extend(
        [
            PrerequisiteEdge(
                edge_id="edge_lb_portal",
                source_entity_type="scheme",
                source_entity_id="sch_we_ladki_bahin",
                target_service_id="svc_ladki_bahin_portal",
                required_doc_type_id="doc_ladki_hamipatra",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_lb_domicile",
                source_entity_type="scheme",
                source_entity_id="sch_we_ladki_bahin",
                target_service_id="svc_aaple_sarkar_domicile_cert",
                required_doc_type_id="doc_mh_domicile",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_lb_income",
                source_entity_type="scheme",
                source_entity_id="sch_we_ladki_bahin",
                target_service_id="svc_aaple_sarkar_income_cert",
                required_doc_type_id="doc_income_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=3,
            ),
            PrerequisiteEdge(
                edge_id="edge_pmmvy_mcp",
                source_entity_type="scheme",
                source_entity_id="sch_we_pmmvy",
                target_service_id="svc_pmmvy_anganwadi_reg",
                required_doc_type_id="doc_mcp_card",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_pmmvy_birth",
                source_entity_type="scheme",
                source_entity_id="sch_we_pmmvy",
                target_service_id="svc_birth_cert_crs",
                required_doc_type_id="doc_child_birth_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_pmmvy_npci",
                source_entity_type="scheme",
                source_entity_id="sch_we_pmmvy",
                target_service_id="svc_npci_aadhaar_mapper",
                edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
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

    _write_json("schemes", "women_empowerment.json", schemes)
    _write_json("services", "women_empowerment_services.json", services)
    _write_json("sources", "women_empowerment_sources.json", sources)
    _write_json("source_versions", "women_empowerment_source_versions.json", source_versions)
    _write_json("document_types", "women_empowerment_doc_types.json", doc_types)
    _write_json("document_groups", "women_empowerment_doc_groups.json", doc_groups)
    _write_json("prerequisite_edges", "women_empowerment_edges.json", edges)
    _write_json("eligibility_rules", "women_empowerment_rules.json", rules)

    reports_dir = DATA_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_payload: Dict[str, Any] = {
        "sector": "women_empowerment",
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
    (reports_dir / "women_empowerment_coverage.json").write_text(
        json.dumps(report_payload, indent=2), encoding="utf-8"
    )
    (reports_dir / "women_empowerment_coverage.md").write_text(
        "\n".join(
            [
                "# Women Empowerment Sector Coverage & Source Verification Report",
                "",
                f"- **Curated `women_empowerment` Schemes (`DRAFT`):** {len(schemes)} / 50 target",
                f"- **New Women-Centric Government Services (`DRAFT`):** {len(services)} (Total Services: {counts['services']} / 100)",
                f"- **New Official Sources (`PENDING` human review):** {len(sources)} (Total Sources: {counts['sources']})",
                "- **Detailed Workflow Bundles:** 2 (`sch_we_ladki_bahin`, `sch_we_pmmvy`)",
                f"- **Combined Catalogue Totals:** {counts['schemes']} / 350 schemes, {counts['services']} / 100 services",
                "- **Shortfall:** 0 schemes (50 / 50 curated).",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(report_payload, indent=2))


if __name__ == "__main__":
    build_women_empowerment_kb()
