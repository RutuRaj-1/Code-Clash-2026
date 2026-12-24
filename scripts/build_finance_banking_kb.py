"""Curate 50 verified DRAFT Finance & Banking programmes and 2 workflow bundles."""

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
NOW = datetime(2026, 12, 24, 7, 0, 0, tzinfo=timezone.utc)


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
    # --- 1. Financial Inclusion & Government Savings (10) ---
    (
        "sch_fb_pm_jan_dhan",
        "pradhan-mantri-jan-dhan-yojana",
        "Pradhan Mantri Jan Dhan Yojana (PMJDY)",
        "प्रधानमंत्री जन धन योजना",
        "प्रधानमंत्री जन धन योजना",
        "central", "ALL", "Department of Financial Services (DFS)",
        "https://pmjdy.gov.in/", "portal",
        ["individual", "household"], "unknown", None, "unknown",
        "Zero-balance BSBDA bank account, RuPay debit card with INR 2 lakh accidental cover (90-day usage), and conditional overdraft up to INR 10,000. Informational only; no PINs/OTPs collected.",
        "Any unbanked Indian citizen aged 10+ (minors with guardian); overdraft (18-65 yrs) subject to bank review.",
        [ApplicationChannel.BANK, ApplicationChannel.CSC_ASSISTED],
    ),
    (
        "sch_fb_ippb_doorstep",
        "india-post-payments-bank-doorstep-banking",
        "India Post Payments Bank (IPPB) Doorstep & Digital Banking",
        "इंडिया पोस्ट पेमेंट्स बैंक डोरस्टेप बैंकिंग",
        "इंडिया पोस्ट पेमेंट्स बँक घरपोच बँकिंग",
        "central", "ALL", "Department of Posts / IPPB",
        "https://www.ippbonline.com/", "portal",
        ["individual", "senior_citizen"], "unknown", None, "unknown",
        "Aadhaar-enabled savings account, DBT receipt, and doorstep AePS banking via Gramin Dak Sevaks.",
        "Indian residents aged 10+ with Aadhaar and mobile number.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_sukanya_samriddhi",
        "sukanya-samriddhi-yojana-ssy",
        "Sukanya Samriddhi Yojana (SSY)",
        "सुकन्या समृद्धि योजना",
        "सुकन्या समृद्धी योजना",
        "central", "ALL", "Department of Economic Affairs / Post Office & Banks",
        "https://www.nsiindia.gov.in/", "portal",
        ["household", "woman"], "unknown", None, "unknown",
        "Government-backed small savings account for girl child with EEE tax status; interest rate notified quarterly.",
        "Parents/legal guardians of a girl child below 10 years of age (max 2 girls per family).",
        [ApplicationChannel.BANK, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_mahila_samman_savings",
        "mahila-samman-savings-certificate",
        "Mahila Samman Savings Certificate (MSSC)",
        "महिला सम्मान बचत प्रमाणपत्र",
        "महिला सन्मान बचत प्रमाणपत्र",
        "central", "ALL", "Department of Economic Affairs / Post Office & Banks",
        "https://www.nsiindia.gov.in/", "portal",
        ["woman", "individual"], "unknown", None, "unknown",
        "Fixed-tenure 2-year small savings deposit (up to INR 2 lakh) exclusively for women and girls.",
        "Any woman or guardian on behalf of a minor girl child.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_senior_citizens_savings",
        "senior-citizens-savings-scheme-scss",
        "Senior Citizens Savings Scheme (SCSS)",
        "वरिष्ठ नागरिक बचत योजना (एससीएसएस)",
        "ज्येष्ठ नागरिक बचत योजना (SCSS)",
        "central", "ALL", "Department of Economic Affairs / NSI",
        "https://www.nsiindia.gov.in/", "portal",
        ["senior_citizen"], "unknown", None, "unknown",
        "Quarterly interest-paying government savings scheme (5-year tenure, up to INR 30 lakh deposit).",
        "Resident Indian citizens aged 60+ (or 55-60 on superannuation/VRS).",
        [ApplicationChannel.BANK, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_ppf",
        "public-provident-fund-ppf",
        "Public Provident Fund (PPF)",
        "लोक भविष्य निधि (पीपीएफ)",
        "सार्वजनिक भविष्य निर्वाह निधी (PPF)",
        "central", "ALL", "National Savings Institute (Ministry of Finance)",
        "https://www.nsiindia.gov.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "15-year sovereign-backed long-term savings account with Section 80C tax benefit and tax-free interest.",
        "Resident Indian individuals (INR 500 to INR 1.50 lakh per financial year).",
        [ApplicationChannel.BANK, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_kisan_vikas_patra",
        "kisan-vikas-patra-kvp",
        "Kisan Vikas Patra (KVP)",
        "किसान विकास पत्र",
        "किसान विकास पत्र",
        "central", "ALL", "National Savings Institute / India Post",
        "https://www.nsiindia.gov.in/", "portal",
        ["individual", "farmer"], "unknown", None, "unknown",
        "Government-backed fixed-maturity savings certificate with periodic interest rate notification.",
        "Adult Indian residents (single, joint, or guardian for minor); no upper investment cap.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_nsc",
        "national-savings-certificate-nsc",
        "National Savings Certificate (NSC VIII Issue)",
        "राष्ट्रीय बचत प्रमाणपत्र (एनएससी)",
        "राष्ट्रीय बचत प्रमाणपत्र (NSC)",
        "central", "ALL", "National Savings Institute / India Post",
        "https://www.nsiindia.gov.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "5-year sovereign small-savings certificate eligible for Section 80C deduction.",
        "Resident Indian individuals.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_rbi_retail_direct",
        "rbi-retail-direct-gilt-account",
        "RBI Retail Direct Scheme (Gilt Account)",
        "आरबीआई रिटेल डायरेक्ट योजना",
        "आरबीआय रिटेल डायरेक्ट योजना",
        "central", "ALL", "Reserve Bank of India (RBI)",
        "https://rbiretaildirect.org.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "Fee-free online portal for retail investors to buy Government Securities, T-Bills, and SGBs directly.",
        "Retail individuals with a savings bank account, PAN, and valid KYC.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_post_office_mis",
        "post-office-monthly-income-scheme",
        "Post Office Monthly Income Scheme (POMIS)",
        "डाकघर मासिक आय योजना",
        "पोस्ट ऑफिस मासिक उत्पन्न योजना",
        "central", "ALL", "Department of Posts / NSI",
        "https://www.nsiindia.gov.in/", "portal",
        ["individual", "senior_citizen"], "unknown", None, "unknown",
        "5-year government savings deposit paying monthly interest (up to INR 9L single / INR 15L joint).",
        "Resident Indian adults or guardians on behalf of minors.",
        [ApplicationChannel.OFFLINE],
    ),
    # --- 2. Subsidised Credit & Entrepreneurship (14) ---
    (
        "sch_fb_pm_mudra",
        "pradhan-mantri-mudra-yojana",
        "Pradhan Mantri MUDRA Yojana (PMMY: Shishu to Tarun Plus)",
        "प्रधानमंत्री मुद्रा योजना (शिशु, किशोर, तरुण, तरुण प्लस)",
        "प्रधानमंत्री मुद्रा योजना (शिशु ते तरुण प्लस)",
        "central", "ALL", "Micro Units Development & Refinance Agency (MUDRA)",
        "https://www.mudra.org.in/", "portal",
        ["individual", "business"], "credit", None, "varies",
        "Collateral-free micro-enterprise credit guidance: Shishu (<=50k), Kishore (50k-5L), Tarun (5L-10L), Tarun Plus (10L-20L). Bank sanction subject to lender underwriting; no loan guarantee.",
        "Non-corporate, non-farm micro/small enterprises; Tarun Plus requires prior Tarun loan repayment.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_stand_up_india",
        "stand-up-india-scheme",
        "Stand-Up India Scheme",
        "स्टैंड-अप इंडिया योजना",
        "स्टँड-अप इंडिया योजना",
        "central", "ALL", "Department of Financial Services / SIDBI",
        "https://www.standupmitra.in/", "portal",
        ["woman", "business"], "credit", None, "varies",
        "Bank loans between INR 10 lakh and INR 1 crore for setting up greenfield enterprises.",
        "SC, ST, or Woman entrepreneurs aged 18+ setting up a greenfield manufacturing/services/trading/agri-allied enterprise.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_pmegp",
        "prime-ministers-employment-generation-programme",
        "Prime Minister's Employment Generation Programme (PMEGP)",
        "प्रधानमंत्री रोजगार सृजन कार्यक्रम (पीएमईजीपी)",
        "प्रधानमंत्री रोजगार निर्मिती कार्यक्रम (PMEGP)",
        "central", "ALL", "Khadi and Village Industries Commission (KVIC)",
        "https://www.kviconline.gov.in/pmegpeportal/", "portal",
        ["individual", "business"], "subsidy", None, "varies",
        "15%–35% margin money subsidy on bank-financed micro-enterprise projects up to INR 50L (mfg) / INR 20L (service).",
        "Individuals aged 18+ (8th pass for >10L mfg / >5L service) starting new non-farm micro-enterprises.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_jansamarth_portal",
        "jansamarth-national-credit-portal",
        "JanSamarth National Portal for Credit-Linked Government Schemes",
        "जनसमर्थ राष्ट्रीय ऋण-लिंक्ड योजना पोर्टल",
        "जनसमर्थ राष्ट्रीय कर्ज योजना पोर्टल",
        "central", "ALL", "Ministry of Finance (DFS)",
        "https://www.jansamarth.in/", "portal",
        ["individual", "student", "farmer", "business"], "credit", None, "varies",
        "Single digital gateway linking citizens to 12+ central credit-linked subsidy schemes across education, agri, and business.",
        "Eligibility varies by selected scheme; digital eligibility check and lender matching provided on portal.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_cgtmse",
        "cgtmse-credit-guarantee-fund-msme",
        "Credit Guarantee Fund Trust for Micro and Small Enterprises (CGTMSE)",
        "सूक्ष्म एवं लघु उद्यम ऋण गारंटी निधि (सीजीटीएमएसई)",
        "सूक्ष्म व लघु उद्योग कर्ज हमी निधी (CGTMSE)",
        "central", "ALL", "Ministry of MSME / SIDBI",
        "https://www.cgtmse.in/", "portal",
        ["business"], "credit", None, "varies",
        "Collateral-free credit guarantee cover up to INR 5 crore for MSE loans extended by Member Lending Institutions.",
        "New and existing Micro and Small Enterprises with valid Udyam Registration.",
        [ApplicationChannel.BANK],
    ),
    (
        "sch_fb_cgfmu",
        "cgfmu-credit-guarantee-fund-micro-units",
        "Credit Guarantee Fund for Micro Units (CGFMU)",
        "सूक्ष्म इकाइयों के लिए ऋण गारंटी निधि (सीजीएफएमयू)",
        "सूक्ष्म उद्योगांसाठी कर्ज हमी निधी (CGFMU)",
        "central", "ALL", "NCGTC (Ministry of Finance)",
        "https://www.ncgtc.in/", "portal",
        ["business"], "credit", None, "varies",
        "Portfolio credit guarantee backing collateral-free MUDRA loans up to INR 20 lakh and SHG loans.",
        "Eligible micro-units financed by participating Member Lending Institutions.",
        [ApplicationChannel.BANK],
    ),
    (
        "sch_fb_kisan_credit_card",
        "kisan-credit-card-modified-interest-subvention",
        "Kisan Credit Card (KCC) & Modified Interest Subvention Scheme",
        "किसान क्रेडिट कार्ड (केसीसी) एवं ब्याज छूट योजना",
        "किसान क्रेडिट कार्ड (KCC) व व्याज सवलत योजना",
        "central", "ALL", "Ministry of Agriculture / NABARD / Banks",
        "https://www.nabard.org/", "portal",
        ["farmer"], "credit", None, "varies",
        "Short-term crop/working capital credit with 1.5% interest subvention + 3% prompt repayment incentive (effective 4% p.a. up to INR 3L).",
        "Farmers, tenant farmers, sharecroppers, dairy/poultry/fisheries farmers.",
        [ApplicationChannel.BANK, ApplicationChannel.CSC_ASSISTED],
    ),
    (
        "sch_fb_pmfme",
        "pmfme-micro-food-processing-subsidy",
        "PM Formalisation of Micro Food Processing Enterprises (PMFME)",
        "पीएम सूक्ष्म खाद्य प्रसंस्करण उद्यम औपचारिकीकरण योजना",
        "पीएम सूक्ष्म अन्न प्रक्रिया उद्योग योजना (PMFME)",
        "central", "ALL", "Ministry of Food Processing Industries (MoFPI)",
        "https://pmfme.mofpi.gov.in/", "portal",
        ["business", "shg_collective", "farmer"], "subsidy", 1000000.0, "published",
        "35% credit-linked capital subsidy up to INR 10 lakh per unit for micro food processing enterprises.",
        "Existing or new micro food processing units, FPOs, SHGs, and cooperatives.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_agri_infra_fund",
        "agriculture-infrastructure-fund-aif",
        "Agriculture Infrastructure Fund (AIF)",
        "कृषि अवसंरचना कोष (एआईएफ)",
        "कृषी पायाभूत सुविधा निधी (AIF)",
        "central", "ALL", "Ministry of Agriculture & Farmers Welfare",
        "https://agriinfra.dac.gov.in/", "portal",
        ["farmer", "business"], "subsidy", None, "varies",
        "3% per annum interest subvention on term loans up to INR 2 crore for post-harvest agri infrastructure (max 7 years) + CGTMSE cover.",
        "Farmers, FPOs, PACS, agri-entrepreneurs, and startups.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_day_nulm_sep",
        "day-nulm-self-employment-programme",
        "DAY-NULM Self-Employment Programme (SEP) Interest Subsidy",
        "दीनदयाल अंत्योदय योजना - एनयूएलएम स्वरोजगार कार्यक्रम",
        "दीनदयाळ अंत्योदय योजना (NULM) स्वयंरोजगार व्याज अनुदान",
        "central", "ALL", "Ministry of Housing and Urban Affairs",
        "https://nulm.gov.in/", "portal",
        ["individual", "shg_collective"], "subsidy", None, "varies",
        "Interest subvention reducing effective interest to 7% on bank loans up to INR 2 lakh (individual) / INR 10 lakh (group).",
        "Urban poor individuals and SHGs identified by Urban Local Bodies.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_day_nrlm_shg_credit",
        "day-nrlm-shg-bank-linkage-interest-subvention",
        "DAY-NRLM Women SHG Bank Linkage & Interest Subvention",
        "दीनदयाल अंत्योदय योजना - एनआरएलएम महिला एसएचजी ऋण",
        "उमेद (DAY-NRLM) महिला बचत गट बँक कर्ज व व्याज सवलत",
        "central", "ALL", "Ministry of Rural Development / MSRLM (Umed)",
        "https://aajeevika.gov.in/", "portal",
        ["shg_collective", "woman"], "subsidy", None, "varies",
        "Interest subvention to 7% (4% on prompt repayment in select categories) on collateral-free SHG bank loans.",
        "Rural women Self-Help Groups (SHGs) registered under NRLM / MSRLM.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_mh_cmegp",
        "maharashtra-cmegp-employment-generation",
        "Maharashtra Chief Minister's Employment Generation Programme (CMEGP)",
        "महाराष्ट्र मुख्यमंत्री रोजगार सृजन कार्यक्रम (सीएमईजीपी)",
        "मुख्यमंत्री रोजगार निर्मिती कार्यक्रम (CMEGP महाराष्ट्र)",
        "state", "MH", "Directorate of Industries, Government of Maharashtra",
        "https://cmegp.gov.in/", "portal",
        ["individual", "business"], "subsidy", None, "varies",
        "15%–35% state margin money subsidy on bank loans up to INR 50 lakh (manufacturing) / INR 20 lakh (service).",
        "Maharashtra domicile residents aged 18-45 (50 for special categories) starting new MSMEs.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_mh_annasaheb_patil",
        "annasaheb-patil-arthik-magas-vikas-loan",
        "Annasaheb Patil Arthik Magas Vikas Mahamandal Interest Subvention",
        "अण्णासाहेब पाटिल आर्थिक पिछड़ा विकास महामंडल ब्याज सहायता",
        "अण्णासाहेब पाटील आर्थिक मागास विकास महामंडळ व्याज परतावा",
        "state", "MH", "Annasaheb Patil Arthik Magas Vikas Mahamandal, Maharashtra",
        "https://udyog.mahaswayam.gov.in/", "portal",
        ["individual", "business"], "subsidy", None, "varies",
        "Interest reimbursement (up to 12% p.a. capped at INR 3L–4.5L) on bank business loans for economically weaker youth.",
        "Maharashtra domicile youth aged 18-50 (55 for women) with family income <= INR 8 lakh.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_mh_maulana_azad_loan",
        "maulana-azad-minorities-financial-development-loan",
        "Maulana Azad Minorities Financial Development Corp. Loan Scheme",
        "मौलाना आज़ाद अल्पसंख्यक आर्थिक विकास महामंडल ऋण",
        "मौलाना आझाद अल्पसंख्याक आर्थिक विकास महामंडळ कर्ज",
        "state", "MH", "Maulana Azad Minorities Financial Development Corp., Maharashtra",
        "https://mamfdc.maharashtra.gov.in/", "portal",
        ["individual", "business"], "credit", None, "varies",
        "Concessional term loans and micro-finance for self-employment and small businesses.",
        "Maharashtra resident belonging to notified minority communities within prescribed family income limits.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    # --- 3. MSME Assistance & Maharashtra Industrial Finance (12) ---
    (
        "sch_fb_udyam_registration",
        "udyam-registration-msme-portal",
        "Udyam Registration (Official MSME Recognition)",
        "उद्यम पंजीकरण (एमएसएमई पोर्टल)",
        "उद्यम नोंदणी (MSME प्रमाणपत्र)",
        "central", "ALL", "Ministry of Micro, Small and Medium Enterprises",
        "https://udyamregistration.gov.in/", "portal",
        ["business"], "unknown", None, "unknown",
        "Free, paperless lifetime MSME Udyam Registration Certificate required for priority-sector credit and subsidies.",
        "Micro, Small, and Medium Enterprises in India with valid Aadhaar and PAN.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_treds_msme",
        "treds-trade-receivables-discounting-system",
        "TReDS (Trade Receivables Discounting System for MSMEs)",
        "ट्रेड्स (एमएसएमई व्यापार प्राप्य बट्टा प्रणाली)",
        "TReDS (लघु उद्योग देयके सवलत प्रणाली)",
        "central", "ALL", "Reserve Bank of India / Ministry of MSME",
        "https://www.rbi.org.in/", "portal",
        ["business"], "credit", None, "varies",
        "Electronic bill discounting platform enabling MSMEs to unlock working capital against corporate/PSU invoices.",
        "Udyam-registered MSME sellers supplying to registered corporate, PSU, or government buyers.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_sri_fund",
        "self-reliant-india-sri-fund-msme",
        "Self Reliant India (SRI) Fund for MSME Growth Equity",
        "आत्मनिर्भर भारत (एसआरआई) फंड",
        "आत्मनिर्भर भारत (SRI) निधी",
        "central", "ALL", "Ministry of MSME / NSIC Venture Capital Fund",
        "https://msme.gov.in/", "portal",
        ["business"], "credit", None, "varies",
        "Growth equity / quasi-equity capital infusion into viable MSMEs via SEBI-registered daughter funds.",
        "Udyam-registered growth-oriented MSMEs.",
        [ApplicationChannel.INSTITUTION, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_mse_cdp",
        "mse-cluster-development-programme",
        "Micro and Small Enterprises Cluster Development Programme (MSE-CDP)",
        "सूक्ष्म एवं लघु उद्यम क्लस्टर विकास कार्यक्रम",
        "सूक्ष्म व लघु उद्योग समूह विकास कार्यक्रम (MSE-CDP)",
        "central", "ALL", "Ministry of MSME",
        "https://cluster.dcmsme.gov.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "60%–80% central grant for Common Facility Centres (CFCs) and industrial infrastructure upgradation.",
        "Special Purpose Vehicles (SPVs) of MSE clusters and state industrial agencies.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_fb_msme_zed",
        "msme-sustainable-zed-certification",
        "MSME Sustainable (ZED) Certification Financial Assistance",
        "एमएसएमई सतत (जेडईडी) प्रमाणन योजना",
        "MSME शाश्वत (ZED) प्रमाणपत्र अनुदान योजना",
        "central", "ALL", "Ministry of MSME",
        "https://zed.msme.gov.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "50%–80% certification cost subsidy plus handholding financial support for Zero Defect Zero Effect manufacturing.",
        "Udyam-registered manufacturing MSMEs.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_ramp_msme",
        "raising-and-accelerating-msme-performance-ramp",
        "Raising and Accelerating MSME Performance (RAMP)",
        "रैम्प (एमएसएमई प्रदर्शन में सुधार एवं त्वरण)",
        "RAMP (MSME कार्यक्षमता वृद्धी योजना)",
        "central", "ALL", "Ministry of MSME",
        "https://ramp.msme.gov.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "State-led MSME technology upgradation, greening, delayed-payment resolution, and market access grants.",
        "Registered MSMEs participating through state RAMP programmes (Maharashtra Industries Dept).",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_fb_sidbi_smile",
        "sidbi-smile-soft-loan-msme",
        "SIDBI Make in India Soft Loan Fund for Micro Enterprises (SMILE)",
        "सिडबी स्माइल सॉफ्ट लोन योजना",
        "SIDBI स्माईल सॉफ्ट लोन योजना",
        "central", "ALL", "Small Industries Development Bank of India (SIDBI)",
        "https://www.sidbi.in/", "portal",
        ["business"], "credit", None, "varies",
        "Quasi-equity and soft-term loans for new MSMEs in Make in India priority sectors.",
        "New manufacturing/services MSMEs meeting SIDBI project viability norms.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_startup_india_seed",
        "startup-india-seed-fund-scheme",
        "Startup India Seed Fund Scheme (SISFS)",
        "स्टार्टअप इंडिया सीड फंड योजना",
        "स्टार्टअप इंडिया सीड फंड योजना",
        "central", "ALL", "DPIIT, Ministry of Commerce and Industry",
        "https://seedfund.startupindia.gov.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "Up to INR 20 lakh grant for PoC/prototype and up to INR 50 lakh convertible debt/debenture via incubators.",
        "DPIIT-recognised startups incorporated not more than 2 years ago.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_fb_cgs_startups",
        "credit-guarantee-scheme-for-startups-cgss",
        "Credit Guarantee Scheme for Startups (CGSS)",
        "स्टार्टअप्स के लिए ऋण गारंटी योजना (सीजीएसएस)",
        "स्टार्टअप्ससाठी कर्ज हमी योजना (CGSS)",
        "central", "ALL", "DPIIT / NCGTC",
        "https://www.ncgtc.in/", "portal",
        ["business"], "credit", None, "varies",
        "Collateral-free credit guarantee up to INR 10 crore per borrower for DPIIT-recognised startups.",
        "DPIIT-recognised startups obtaining loans from scheduled commercial banks/NBFCs/AIFs.",
        [ApplicationChannel.BANK],
    ),
    (
        "sch_fb_mh_psi_incentives",
        "maharashtra-package-scheme-of-incentives-psi",
        "Maharashtra Package Scheme of Incentives (PSI) for Industries & MSMEs",
        "महाराष्ट्र औद्योगिक प्रोत्साहन पैकेज योजना (पीएसआई)",
        "महाराष्ट्र सामूहिक प्रोत्साहन योजना (PSI)",
        "state", "MH", "Directorate of Industries, Maharashtra",
        "https://di.maharashtra.gov.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "SGST industrial promotion subsidy, electricity duty exemption, stamp duty waiver, and interest subsidy by taluka zone.",
        "Eligible new/expanding manufacturing MSMEs and large industries in Maharashtra.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_mh_msins_startup",
        "maharashtra-msins-startup-assistance",
        "Maharashtra State Innovation Society (MSInS) Startup Assistance",
        "महाराष्ट्र राज्य नवाचार सोसाइटी स्टार्टअप सहायता",
        "महाराष्ट्र राज्य नाविन्यता सोसायटी (MSInS) स्टार्टअप सहाय्य",
        "state", "MH", "Maharashtra State Innovation Society (MSInS)",
        "https://msins.in/", "portal",
        ["business"], "subsidy", None, "varies",
        "Patent reimbursement, quality-testing grant, and Maharashtra Startup Week work-order opportunities.",
        "Startups registered in Maharashtra with DPIIT recognition.",
        [ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_mh_sant_rohidas_loan",
        "maharashtra-sant-rohidas-charmakar-development-loan",
        "Maharashtra Sant Rohidas Leather & Charmakar Development Corp. Loan",
        "संत रोहिदास चर्मोद्योग विकास महामंडल ऋण योजना",
        "संत रोहिदास चर्मोद्योग व चर्मकार विकास महामंडळ कर्ज",
        "state", "MH", "LIDCOM, Government of Maharashtra",
        "https://sjsa.maharashtra.gov.in/", "portal",
        ["individual", "artisan", "business"], "credit", None, "varies",
        "Margin money and subsidised term loans for leather artisans and Charmakar entrepreneurs.",
        "Maharashtra domicile applicants from Charmakar community aged 18-50.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.BANK],
    ),
    # --- 4. Government-Backed Insurance & Risk Protection (8) ---
    (
        "sch_fb_pmjjby",
        "pradhan-mantri-jeevan-jyoti-bima-yojana",
        "Pradhan Mantri Jeevan Jyoti Bima Yojana (PMJJBY)",
        "प्रधानमंत्री जीवन ज्योति बीमा योजना",
        "प्रधानमंत्री जीवन ज्योती विमा योजना",
        "central", "ALL", "Department of Financial Services (DFS)",
        "https://jansuraksha.gov.in/", "portal",
        ["individual"], "insurance", 200000.0, "published",
        "INR 2 lakh life insurance cover (death due to any cause) at INR 436 annual premium via auto-debit.",
        "Bank/post office savings account holders aged 18-50 with Aadhaar-linked KYC.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_pmsby",
        "pradhan-mantri-suraksha-bima-yojana",
        "Pradhan Mantri Suraksha Bima Yojana (PMSBY)",
        "प्रधानमंत्री सुरक्षा बीमा योजना",
        "प्रधानमंत्री सुरक्षा विमा योजना",
        "central", "ALL", "Department of Financial Services (DFS)",
        "https://jansuraksha.gov.in/", "portal",
        ["individual"], "insurance", 200000.0, "published",
        "INR 2 lakh accidental death/full disability cover (INR 1L partial) at INR 20 annual premium.",
        "Bank/post office savings account holders aged 18-70.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_dicgc_deposit_ins",
        "dicgc-bank-deposit-insurance-cover",
        "DICGC Bank Deposit Insurance Cover (Up to INR 5 Lakh)",
        "डीआईसीजीसी बैंक जमा बीमा कवर (5 लाख रुपये तक)",
        "DICGC बँक ठेव विमा संरक्षण (५ लाखांपर्यंत)",
        "central", "ALL", "Deposit Insurance and Credit Guarantee Corporation (RBI)",
        "https://www.dicgc.org.in/", "portal",
        ["individual", "business"], "insurance", 500000.0, "published",
        "Automatic statutory deposit insurance up to INR 5 lakh per depositor per insured bank.",
        "All depositors of commercial, regional rural, and insured co-operative banks in India.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_ecgc_export_credit",
        "ecgc-export-credit-insurance-msme",
        "ECGC Export Credit Insurance (NIRVIK / MSME Exporter Cover)",
        "ईसीजीसी निर्यात ऋण बीमा योजना",
        "ECGC निर्यात पत विमा योजना",
        "central", "ALL", "ECGC Ltd. (Ministry of Commerce and Industry)",
        "https://www.ecgc.in/", "portal",
        ["business"], "insurance", None, "varies",
        "Credit risk insurance protecting Indian exporters and banks against overseas buyer/political default.",
        "Indian exporters and MSMEs with valid IEC and bank export credit limits.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_postal_life_ins",
        "postal-life-insurance-pli",
        "Postal Life Insurance (PLI)",
        "डाक जीवन बीमा (पीएलआई)",
        "टपाल जीवन विमा (PLI)",
        "central", "ALL", "Department of Posts",
        "https://pli.indiapost.gov.in/", "portal",
        ["individual"], "insurance", None, "varies",
        "Low-premium, high-bonus government-backed life insurance policies for eligible salaried & professional employees.",
        "Central/State Govt, PSU, bank, defence, local body employees, and recognised professionals aged 19-55.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    (
        "sch_fb_rural_postal_life_ins",
        "rural-postal-life-insurance-rpli",
        "Rural Postal Life Insurance (RPLI)",
        "ग्रामीण डाक जीवन बीमा (आरपीएलआई)",
        "ग्रामीण टपाल जीवन विमा (RPLI)",
        "central", "ALL", "Department of Posts",
        "https://pli.indiapost.gov.in/", "portal",
        ["individual", "farmer"], "insurance", None, "varies",
        "Affordable government-backed life insurance and endowment plans for rural residents.",
        "Any adult resident of rural areas in India aged 19-55.",
        [ApplicationChannel.OFFLINE, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_pmfby_crop_ins",
        "pradhan-mantri-fasal-bima-yojana",
        "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "प्रधानमंत्री फसल बीमा योजना",
        "प्रधानमंत्री पीक विमा योजना",
        "central", "ALL", "Ministry of Agriculture & Farmers Welfare",
        "https://pmfby.gov.in/", "portal",
        ["farmer"], "insurance", None, "varies",
        "Comprehensive crop yield insurance at capped farmer premiums (2% Kharif, 1.5% Rabi, 5% commercial/horticultural).",
        "Loanee and non-loanee farmers cultivating notified crops in notified areas.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_bima_vistaar",
        "bima-vistaar-inclusive-micro-insurance",
        "Bima Vistaar / Inclusive Composite Micro-Insurance Framework",
        "बीमा विस्तार समावेशी सूक्ष्म बीमा",
        "विमा विस्तार सर्वसमावेशक सूक्ष्म विमा",
        "central", "ALL", "Insurance Regulatory and Development Authority of India (IRDAI)",
        "https://irdai.gov.in/", "portal",
        ["household", "individual"], "insurance", None, "varies",
        "All-in-one affordable composite policy combining life, health, personal accident, and property protection.",
        "Indian households and individuals seeking bundled micro-insurance through regulated insurers.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.OFFLINE],
    ),
    # --- 5. Pension-Related & Retirement Financial Products (6) ---
    (
        "sch_fb_nps_all_citizen",
        "national-pension-system-all-citizen",
        "National Pension System (NPS) — All Citizen Model",
        "राष्ट्रीय पेंशन प्रणाली (एनपीएस) — सभी नागरिक मॉडल",
        "राष्ट्रीय निवृत्तीवेतन प्रणाली (NPS) — सर्व नागरिक मॉडेल",
        "central", "ALL", "Pension Fund Regulatory and Development Authority (PFRDA)",
        "https://www.npstrust.org.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "Market-linked voluntary retirement pension account (Tier I/II) with Section 80CCD tax deductions; returns are market-linked and not guaranteed.",
        "Indian citizens (resident or NRI) aged 18-70 complying with KYC norms.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_nps_vatsalya",
        "nps-vatsalya-minor-pension-scheme",
        "NPS Vatsalya (Minor Pension Account Scheme)",
        "एनपीएस वात्सल्य (नाबालिग पेंशन योजना)",
        "NPS वात्सल्य (अल्पवयीन पेन्शन योजना)",
        "central", "ALL", "Pension Fund Regulatory and Development Authority (PFRDA)",
        "https://www.npstrust.org.in/", "portal",
        ["household", "individual"], "unknown", None, "unknown",
        "Long-term retirement savings account opened by parents/guardians for minors, seamlessly converting to regular NPS at age 18.",
        "Minor Indian citizens below 18 years, operated by parent or legal guardian.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
    ),
    (
        "sch_fb_nps_swavalamban_lite",
        "nps-lite-swavalamban-legacy-support",
        "NPS Lite / Swavalamban Legacy Account Servicing",
        "एनपीएस लाइट / स्वावलंबन खाता सेवा",
        "NPS लाईट / स्वावलंबन खाते सेवा",
        "central", "ALL", "PFRDA / NPS Trust",
        "https://www.npstrust.org.in/", "portal",
        ["individual"], "unknown", None, "unknown",
        "Subscriber servicing, withdrawal, and optional migration to APY for existing NPS Lite/Swavalamban members.",
        "Existing enrolled NPS Lite / Swavalamban subscribers.",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
    ),
    (
        "sch_fb_epfo_pf_edli",
        "epfo-provident-fund-and-edli",
        "EPFO Employees' Provident Fund (EPF) & EDLI Life Cover",
        "ईपीएफओ भविष्य निधि एवं ईडीएलआई बीमा",
        "EPFO भविष्य निर्वाह निधी व EDLI विमा संरक्षण",
        "central", "ALL", "Employees' Provident Fund Organisation (EPFO)",
        "https://www.epfindia.gov.in/", "portal",
        ["individual"], "insurance", None, "varies",
        "Mandatory retirement corpus (12% employee + employer contribution) plus free EDLI life assurance up to INR 7 lakh.",
        "Salaried employees working in EPFO-covered establishments.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_fb_epfo_eps_95",
        "epfo-employees-pension-scheme-eps95",
        "EPFO Employees' Pension Scheme (EPS-95)",
        "ईपीएफओ कर्मचारी पेंशन योजना (ईपीएस-95)",
        "EPFO कर्मचारी पेन्शन योजना (EPS-95)",
        "central", "ALL", "Employees' Provident Fund Organisation (EPFO)",
        "https://www.epfindia.gov.in/", "portal",
        ["individual", "senior_citizen"], "cash_transfer", None, "varies",
        "Lifelong monthly pension from age 58 (minimum 10 years pensionable service) plus widow/orphan pension benefits.",
        "EPFO members with 10+ years of eligible contributory service.",
        [ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.INSTITUTION],
    ),
    (
        "sch_fb_rbi_floating_bonds",
        "rbi-floating-rate-savings-bonds",
        "RBI Floating Rate Savings Bonds (Taxable)",
        "आरबीआई फ्लोटिंग रेट बचत बांड",
        "आरबीआय फ्लोटिंग रेट बचत बाँड",
        "central", "ALL", "Reserve Bank of India (RBI)",
        "https://www.rbi.org.in/", "portal",
        ["individual", "senior_citizen"], "unknown", None, "unknown",
        "7-year sovereign-backed floating-rate bonds linked to NSC rate (+35 bps) with half-yearly interest payouts.",
        "Resident Indian individuals and HUFs (premature encashment allowed for senior citizens).",
        [ApplicationChannel.BANK, ApplicationChannel.OFFICIAL_PORTAL],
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


def build_finance_banking_kb() -> None:
    schemes: List[Scheme] = []
    services: List[GovernmentService] = []
    sources: List[SourceRecord] = []
    source_versions: List[SourceVersion] = []
    doc_types: List[DocumentType] = []
    doc_groups: List[DocumentGroup] = []
    edges: List[PrerequisiteEdge] = []
    rules: List[RuleNode] = []

    existing_schemes = _load_existing("schemes", Scheme, "finance_banking.json")
    existing_services = _load_existing("services", GovernmentService, "finance_banking_services.json")
    existing_sources = _load_existing("sources", SourceRecord, "finance_banking_sources.json")
    existing_svs = _load_existing("source_versions", SourceVersion, "finance_banking_source_versions.json")
    existing_dts = _load_existing("document_types", DocumentType, "finance_banking_doc_types.json")
    existing_dgs = _load_existing("document_groups", DocumentGroup, "finance_banking_doc_groups.json")
    existing_edges = _load_existing("prerequisite_edges", PrerequisiteEdge, "finance_banking_edges.json")

    seen_source_ids = {s.source_id for s in existing_sources}
    existing_dt_ids = {d.doc_type_id for d in existing_dts}

    # 1. Prerequisite Government Services for Finance & Banking
    svc_defs = [
        (
            "svc_udyam_registration",
            "msme-udyam-registration-certificate",
            "portal_registration",
            "Udyam Registration Certificate (Ministry of MSME)",
            "उद्यम पंजीकरण प्रमाणपत्र (एमएसएमई)",
            "उद्यम नोंदणी प्रमाणपत्र (MSME)",
            "Free online registration for MSMEs using Aadhaar and PAN.",
            "Ministry of Micro, Small and Medium Enterprises",
            "https://udyamregistration.gov.in/",
            None,
            "free",
            1,
            2,
        ),
        (
            "svc_pan_card_nsdl_uti",
            "pan-card-issuance-correction",
            "issuance",
            "PAN Card Issuance / Correction (Protean / UTIITSL)",
            "पैन कार्ड आवेदन / सुधार",
            "पॅन कार्ड नोंदणी / दुरुस्ती",
            "Permanent Account Number issuance or demographic update for KYC and business credit.",
            "Income Tax Department / Protean / UTIITSL",
            "https://www.incometax.gov.in/",
            107.0,
            "published",
            7,
            15,
        ),
        (
            "svc_jansamarth_credit_portal",
            "jansamarth-credit-eligibility-portal",
            "portal_registration",
            "JanSamarth Digital Credit Eligibility & Application Portal",
            "जनसमर्थ डिजिटल ऋण पात्रता पोर्टल",
            "जनसमर्थ डिजिटल कर्ज पात्रता पोर्टल",
            "Online pre-screening and application submission for central credit-linked schemes including PMMY.",
            "Department of Financial Services, Ministry of Finance",
            "https://www.jansamarth.in/",
            None,
            "free",
            1,
            3,
        ),
        (
            "svc_ckyc_bank_ekyc",
            "ckyc-and-aadhaar-bank-ekyc-seeding",
            "verification",
            "CKYC / Bank Aadhaar e-KYC & DBT Seeding",
            "सीकेवाईसी / बैंक आधार ई-केवाईसी लिंकिंग",
            "CKYC / बँक आधार ई-केवायसी व DBT सीडिंग",
            "Link Aadhaar/OVD KYC with bank account at branch or Bank Mitra for PMJDY & DBT.",
            "Department of Financial Services / Participating Banks",
            "https://pmjdy.gov.in/",
            None,
            "free",
            1,
            5,
        ),
    ]

    for (
        svc_id, slug, cat, name_en, name_hi, name_mr, purpose_en, dept, url, fee_inr, fee_status, min_d, max_d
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
                jurisdiction=JurisdictionScope(level="central", state_code="ALL"),
                fees=ServiceFeeInfo(fee_inr=fee_inr, fee_status=fee_status),
                processing_time=ProcessingTimeInfo(min_days=min_d, max_days=max_d, timeline_status="published"),
                official_channels=[ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.BANK],
                official_portal_url=url,
                active_version_id=f"{svc_id}_v1",
                source_version_ids=[sv_id],
                lifecycle_status=LifecycleStatus.DRAFT,
            )
        )

    # 2. Document Types & Conditional Document Groups
    dt_defs = [
        ("doc_pan_card", "PAN Card", "पैन कार्ड", "पॅन कार्ड", "identity", "svc_pan_card_nsdl_uti", False),
        ("doc_ovd_alt", "Voter ID / Driving Licence / Passport / NREGA Job Card", "मतदाता पहचान पत्र / ड्राइविंग लाइसेंस", "मतदार ओळखपत्र / ड्रायव्हिंग लायसन्स", "identity", None, False),
        ("doc_udyam_cert", "Udyam Registration Certificate", "उद्यम पंजीकरण प्रमाणपत्र", "उद्यम नोंदणी प्रमाणपत्र", "other", "svc_udyam_registration", False),
        ("doc_business_plan", "Project Report / Machinery Quotation & 6-12m Bank Statement", "परियोजना रिपोर्ट एवं बैंक विवरण", "प्रकल्प अहवाल व बँक स्टेटमेंट", "bank", None, False),
        ("doc_tarun_repayment", "Prior Tarun Loan Closure & Clean Repayment Proof", "पिछले तरुण ऋण समापन प्रमाण", "मागील तरुण कर्ज परतफेड पुरावा", "bank", None, False),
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
                group_id="dg_fb_pmjdy_kyc",
                logic="ANY",
                title=_loc("Officially Valid Document (Aadhaar / PAN / Voter ID / DL / Passport / NREGA)"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_pan_card"),
                    DocumentGroupMember(doc_type_id="doc_ovd_alt"),
                ],
            ),
            DocumentGroup(
                group_id="dg_fb_mudra_core",
                logic="ALL",
                title=_loc("PM MUDRA Identity, Business & Project Documents"),
                members=[
                    DocumentGroupMember(doc_type_id="doc_aadhaar"),
                    DocumentGroupMember(doc_type_id="doc_pan_card"),
                    DocumentGroupMember(doc_type_id="doc_udyam_cert"),
                    DocumentGroupMember(doc_type_id="doc_business_plan"),
                ],
            ),
            DocumentGroup(
                group_id="dg_fb_mudra_tarun_plus",
                logic="ALL",
                title=_loc("Tarun Plus Prior Repayment Proof (For INR 10L-20L Tier)"),
                condition_rule=RuleNode(
                    rule_id="rule_cond_mudra_tarun_plus",
                    operator=RuleOperator.EQ,
                    fact_key="mudra_tier",
                    value="tarun_plus",
                ),
                members=[DocumentGroupMember(doc_type_id="doc_tarun_repayment")],
            ),
        ]
    )

    # 3. Deterministic Rules for PM Jan Dhan & PM MUDRA
    rule_pmjdy = RuleNode(
        rule_id="rule_pm_jan_dhan_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(
                rule_id="rule_jdy_residency",
                operator=RuleOperator.EQ,
                fact_key="residency_country",
                value="IN",
                evidence_source_version_id="sv_src_sch_fb_pm_jan_dhan_v1",
            ),
            RuleNode(
                rule_id="rule_jdy_age",
                operator=RuleOperator.GTE,
                fact_key="age",
                value=10,
                evidence_source_version_id="sv_src_sch_fb_pm_jan_dhan_v1",
            ),
        ],
    )

    rule_mudra = RuleNode(
        rule_id="rule_pm_mudra_elig",
        operator=RuleOperator.AND,
        children=[
            RuleNode(
                rule_id="rule_mudra_non_farm",
                operator=RuleOperator.EQ,
                fact_key="enterprise_sector",
                value="non_corporate_non_farm",
                evidence_source_version_id="sv_src_sch_fb_pm_mudra_v1",
            ),
            RuleNode(
                rule_id="rule_mudra_loan_cap",
                operator=RuleOperator.LTE,
                fact_key="requested_loan_inr",
                value=2000000,
                evidence_source_version_id="sv_src_sch_fb_pm_mudra_v1",
            ),
            RuleNode(
                rule_id="rule_mudra_not_defaulter",
                operator=RuleOperator.EQ,
                fact_key="is_bank_defaulter",
                value=False,
                evidence_source_version_id="sv_src_sch_fb_pm_mudra_v1",
            ),
        ],
    )
    rules.extend([rule_pmjdy, rule_mudra])

    # 4. Build 50 Finance & Banking Schemes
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

        if sch_id == "sch_fb_pm_jan_dhan":
            rule_group_id = rule_pmjdy.rule_id
            dg_ids = ["dg_fb_pmjdy_kyc"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_pmjdy_1_kyc",
                    title=_loc("Prepare Any Officially Valid Document (or Simplified KYC)"),
                    description=_loc("Carry Aadhaar, PAN, Voter ID, or opt for Simplified KYC Small Account at the bank/BC. Never share PINs or OTPs externally."),
                    channel=ApplicationChannel.BANK,
                    portal_url="https://pmjdy.gov.in/",
                    required_doc_group_ids=["dg_fb_pmjdy_kyc"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_pmjdy_2_branch",
                    title=_loc("Visit Bank Branch or Bank Mitra (CSC) to Open BSBDA Account"),
                    description=_loc("Complete in-person/biometric e-KYC to open zero-balance PMJDY account and request RuPay Debit Card."),
                    channel=ApplicationChannel.BANK,
                    portal_url="https://pmjdy.gov.in/",
                    required_doc_group_ids=["dg_fb_pmjdy_kyc"],
                ),
            ]
        elif sch_id == "sch_fb_pm_mudra":
            rule_group_id = rule_mudra.rule_id
            dg_ids = ["dg_fb_mudra_core", "dg_fb_mudra_tarun_plus"]
            steps = [
                ApplicationStepDoc(
                    step_number=1,
                    step_id="step_mudra_1_udyam",
                    title=_loc("Obtain Udyam Registration & Business Plan"),
                    description=_loc("Register micro-enterprise on udyamregistration.gov.in and prepare project report / quotations."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://udyamregistration.gov.in/",
                    required_doc_group_ids=["dg_fb_mudra_core"],
                ),
                ApplicationStepDoc(
                    step_number=2,
                    step_id="step_mudra_2_jansamarth",
                    title=_loc("Check Digital Eligibility on JanSamarth / Approach MLI Bank"),
                    description=_loc("Apply via JanSamarth or nearest bank/NBFC branch. Approval depends solely on lender underwriting."),
                    channel=ApplicationChannel.OFFICIAL_PORTAL,
                    portal_url="https://www.jansamarth.in/",
                    required_doc_group_ids=["dg_fb_mudra_core", "dg_fb_mudra_tarun_plus"],
                ),
            ]

        schemes.append(
            Scheme(
                scheme_id=sch_id,
                canonical_slug=slug,
                sector="finance_banking",
                title=_loc(title_en, title_hi, title_mr),
                short_description=_loc(benefit_summary),
                jurisdiction=JurisdictionScope(level=level, state_code=state_code),
                beneficiaries=beneficiaries,
                benefits=BenefitDetail(
                    benefit_type=benefit_type,
                    amount_inr=amount_inr,
                    amount_status=amount_status,
                    unknown_reason=(
                        "Informational only: exact loan, interest, or maturity depends on lender terms/notified rates."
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
                edge_id="edge_pmjdy_ckyc",
                source_entity_type="scheme",
                source_entity_id="sch_fb_pm_jan_dhan",
                target_service_id="svc_ckyc_bank_ekyc",
                required_doc_type_id="doc_aadhaar",
                edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_pmjdy_pan",
                source_entity_type="scheme",
                source_entity_id="sch_fb_pm_jan_dhan",
                target_service_id="svc_pan_card_nsdl_uti",
                required_doc_type_id="doc_pan_card",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_mudra_udyam",
                source_entity_type="scheme",
                source_entity_id="sch_fb_pm_mudra",
                target_service_id="svc_udyam_registration",
                required_doc_type_id="doc_udyam_cert",
                edge_type=PrerequisiteEdgeType.ISSUES,
                priority=1,
            ),
            PrerequisiteEdge(
                edge_id="edge_mudra_jansamarth",
                source_entity_type="scheme",
                source_entity_id="sch_fb_pm_mudra",
                target_service_id="svc_jansamarth_credit_portal",
                edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
                priority=2,
            ),
            PrerequisiteEdge(
                edge_id="edge_mudra_pan",
                source_entity_type="scheme",
                source_entity_id="sch_fb_pm_mudra",
                target_service_id="svc_pan_card_nsdl_uti",
                required_doc_type_id="doc_pan_card",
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

    _write_json("schemes", "finance_banking.json", schemes)
    _write_json("services", "finance_banking_services.json", services)
    _write_json("sources", "finance_banking_sources.json", sources)
    _write_json("source_versions", "finance_banking_source_versions.json", source_versions)
    _write_json("document_types", "finance_banking_doc_types.json", doc_types)
    _write_json("document_groups", "finance_banking_doc_groups.json", doc_groups)
    _write_json("prerequisite_edges", "finance_banking_edges.json", edges)
    _write_json("eligibility_rules", "finance_banking_rules.json", rules)

    reports_dir = DATA_DIR / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_payload: Dict[str, Any] = {
        "sector": "finance_banking",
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
    (reports_dir / "finance_banking_coverage.json").write_text(
        json.dumps(report_payload, indent=2), encoding="utf-8"
    )
    (reports_dir / "finance_banking_coverage.md").write_text(
        "\n".join(
            [
                "# Finance & Banking Sector Coverage & Source Verification Report",
                "",
                f"- **Curated `finance_banking` Programmes (`DRAFT`):** {len(schemes)} / 50 target",
                f"- **New Prerequisite Services (`DRAFT`):** {len(services)} (Total Services: {counts['services']} / 100)",
                f"- **New Official Sources (`PENDING` human review):** {len(sources)} (Total Sources: {counts['sources']})",
                "- **Detailed Workflow Bundles:** 2 (`sch_fb_pm_jan_dhan`, `sch_fb_pm_mudra`)",
                f"- **Combined Catalogue Totals:** {counts['schemes']} / 350 schemes, {counts['services']} / 100 services",
                "- **Safeguards:** Informational guidance only; no loan/return guarantees; no PIN/OTP collection.",
                "- **Shortfall:** 0 programmes (50 / 50 curated).",
            ]
        ),
        encoding="utf-8",
    )
    print(json.dumps(report_payload, indent=2))


if __name__ == "__main__":
    build_finance_banking_kb()
