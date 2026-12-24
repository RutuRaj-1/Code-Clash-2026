"""Server-side Sarvam & Gemini LLM intent extraction with deterministic fallback."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Literal, Optional

import httpx
from pydantic import BaseModel, Field

from app.config import Settings
from app.domain.taxonomy import SECTORS

VALID_SECTOR_IDS = frozenset(s.id for s in SECTORS)

IntentClassification = Literal[
    "SCHEME_DISCOVERY",
    "SERVICE_DISCOVERY",
    "COMBINED_NEED",
    "UNCLEAR",
]


class InferredFactCandidate(BaseModel):
    """AI-inferred fact candidate; NEVER treated as confirmed without citizen confirmation."""

    fact_key: str = Field(..., min_length=2, max_length=100)
    value: Any
    confidence: Literal["low", "medium", "high"] = "medium"
    explicit_confirmation: Literal[False] = False


class ExtractedIntent(BaseModel):
    """Validated structured intent extracted from citizen voice/text input."""

    classification: IntentClassification
    sectors: List[str] = Field(default_factory=list)
    jurisdiction_state: Optional[str] = None
    beneficiary_types: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    potential_facts: List[InferredFactCandidate] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    clarifying_question: Optional[str] = None
    provider_used: Literal["sarvam", "gemini", "deterministic_fallback"] = (
        "deterministic_fallback"
    )
    provider_error: Optional[str] = None


_SECTOR_KEYWORDS: Dict[str, tuple[str, ...]] = {
    "social_welfare": (
        "pension", "senior", "elderly", "widow", "disability", "divyang", "ration",
        "housing", "awass", "awas", "shravan", "niradhar", "पेंशन", "वरिष्ठ", "वृद्ध",
        "पेन्शन", "ज्येष्ठ", "निराधार", "পেনশন", "প্রবীণ", "ஓய்வூதியம்", "పెన్షన్", "પેન્શન",
    ),
    "energy_ev": (
        "solar", "rooftop", "surya", "electricity", "ev", "electric", "scooter",
        "charger", "lpg", "ujjwala", "pump", "सौर", "बिजली", "सूर्य", "वीज", "सोलर",
    ),
    "finance_banking": (
        "loan", "mudra", "credit", "bank", "jan dhan", "msme", "insurance", "atal",
        "कर्ज", "ऋण", "बैंक", "मुद्रा", "विमा", "बीमा", "লোন", "கடன்", "రుణం", "લોન",
    ),
    "education": (
        "scholarship", "student", "college", "school", "fee", "hostel", "mahadbt",
        "fellowship", "tuition", "छात्रवृत्ति", "शिष्यवृत्ती", "शिक्षा", "शिक्षण",
        "विद्यार्थी", "বৃত্তি", "உதவித்தொகை", "స్కాలర్‌షిప్", "શિષ્યવૃત્તિ",
    ),
    "women_empowerment": (
        "women", "woman", "girl", "ladki", "bahin", "maternal", "pregnant", "matru",
        "shg", "mahila", "महिला", "लाडकी", "बहीण", "मातृ", "लड़की", "मुलगी", "নারী", "பெண்",
    ),
    "agriculture_rural": (
        "farmer", "kisan", "crop", "fasal", "irrigation", "tractor", "soil", "seed",
        "livestock", "fisheries", "किसान", "शेतकरी", "पीक", "फसल", "कृषी", "कृषि", "কৃষক", "விவசாயி",
    ),
    "healthcare_insurance": (
        "health", "hospital", "medical", "ayushman", "pmjay", "treatment", "surgery",
        "maternity", "vaccination", "cmrf", "आरोग्य", "स्वास्थ्य", "अस्पताल", "उपचार", "वैद्यकीय",
    ),
}

_SERVICE_KEYWORDS = (
    "certificate", "cert", "aadhaar", "aadhar", "pan", "ration card", "domicile",
    "income certificate", "caste", "birth", "death", "marriage", "7/12", "satbara",
    "voter", "passport", "license", "licence", "grievance", "ekyc", "kyc", "udid",
    "दाखला", "प्रमाणपत्र", "रेशन", "आधार", "७/१२", "सातबारा", "नोंदणी", "শংসাপত্র", "சான்றிதழ்",
)

_SCHEME_KEYWORDS = (
    "scheme", "yojana", "subsidy", "pension", "scholarship", "grant", "assistance",
    "benefit", "loan", "insurance", "योजना", "सब्सिडी", "अनुदान", "शिष्यवृत्ती", "प्रकल्प",
)

_STATE_PATTERNS: Dict[str, tuple[str, ...]] = {
    "MH": ("maharashtra", "mh", "pune", "mumbai", "nagpur", "nashik", "महाराष्ट्र", "पुणे", "मुंबई"),
}


class DeterministicIntentExtractor:
    """Rule-based multilingual fallback extractor when LLMs are unavailable or fail."""

    def extract(
        self,
        query: str,
        *,
        locale: str = "en-IN",
        provider_error: Optional[str] = None,
    ) -> ExtractedIntent:
        text = query.strip()
        lowered = text.lower()
        tokens = [tok for tok in re.split(r"[\s,.;:!?/()]+", lowered) if len(tok) >= 2]

        matched_sectors: List[str] = []
        matched_keywords: List[str] = []
        for sector_id, kw_list in _SECTOR_KEYWORDS.items():
            hits = [kw for kw in kw_list if kw in lowered]
            if hits:
                matched_sectors.append(sector_id)
                matched_keywords.extend(hits)

        has_service_kw = any(kw in lowered for kw in _SERVICE_KEYWORDS)
        has_scheme_kw = any(kw in lowered for kw in _SCHEME_KEYWORDS) or bool(matched_sectors)

        if len(tokens) < 2 and not matched_sectors and not has_service_kw:
            return ExtractedIntent(
                classification="UNCLEAR",
                keywords=tokens,
                missing_information=["specific_need", "jurisdiction_state"],
                clarifying_question=(
                    "Please tell me whether you are looking for a government scheme, a certificate/service, and which state you live in."
                ),
                provider_used="deterministic_fallback",
                provider_error=provider_error,
            )

        if has_service_kw and has_scheme_kw:
            classification: IntentClassification = "COMBINED_NEED"
        elif has_service_kw:
            classification = "SERVICE_DISCOVERY"
        elif has_scheme_kw:
            classification = "SCHEME_DISCOVERY"
        else:
            classification = "UNCLEAR"

        jurisdiction_state: Optional[str] = None
        potential_facts: List[InferredFactCandidate] = []
        for state_code, patterns in _STATE_PATTERNS.items():
            if any(p in lowered for p in patterns):
                jurisdiction_state = state_code
                potential_facts.append(
                    InferredFactCandidate(
                        fact_key="state_of_residence",
                        value=state_code,
                        confidence="medium",
                        explicit_confirmation=False,
                    )
                )
                break

        beneficiaries: List[str] = []
        if any(k in lowered for k in ("senior", "elderly", "वरिष्ठ", "ज्येष्ठ")):
            beneficiaries.append("senior_citizen")
        if any(k in lowered for k in ("student", "छात्र", "विद्यार्थी")):
            beneficiaries.append("student")
        if any(k in lowered for k in ("farmer", "kisan", "किसान", "शेतकरी")):
            beneficiaries.append("farmer")
        if any(k in lowered for k in ("women", "woman", "महिला", "लाडकी")):
            beneficiaries.append("women")

        missing: List[str] = []
        if not jurisdiction_state:
            missing.append("jurisdiction_state")
        if not matched_sectors and classification != "SERVICE_DISCOVERY":
            missing.append("sector_or_goal")

        all_kw = list(dict.fromkeys(matched_keywords + tokens[:8]))
        return ExtractedIntent(
            classification=classification,
            sectors=matched_sectors,
            jurisdiction_state=jurisdiction_state,
            beneficiary_types=beneficiaries,
            keywords=all_kw,
            potential_facts=potential_facts,
            missing_information=missing,
            clarifying_question=(
                "Could you share a bit more detail about what help or document you need?"
                if classification == "UNCLEAR"
                else None
            ),
            provider_used="deterministic_fallback",
            provider_error=provider_error,
        )


def _strip_json_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def _validate_llm_payload(
    raw_json_text: str, provider: Literal["sarvam", "gemini"]
) -> ExtractedIntent:
    parsed = json.loads(_strip_json_fences(raw_json_text))
    sectors = [s for s in (parsed.get("sectors") or []) if s in VALID_SECTOR_IDS]
    potential_facts = []
    for item in parsed.get("potential_facts") or []:
        if isinstance(item, dict) and item.get("fact_key"):
            potential_facts.append(
                InferredFactCandidate(
                    fact_key=str(item["fact_key"])[:100],
                    value=item.get("value"),
                    confidence=item.get("confidence", "medium")
                    if item.get("confidence") in ("low", "medium", "high")
                    else "medium",
                    explicit_confirmation=False,
                )
            )
    return ExtractedIntent(
        classification=parsed.get("classification", "UNCLEAR"),
        sectors=sectors,
        jurisdiction_state=parsed.get("jurisdiction_state"),
        beneficiary_types=[str(b) for b in (parsed.get("beneficiary_types") or [])][:6],
        keywords=[str(k).lower() for k in (parsed.get("keywords") or [])][:12],
        potential_facts=potential_facts,
        missing_information=[str(m) for m in (parsed.get("missing_information") or [])][:6],
        clarifying_question=parsed.get("clarifying_question"),
        provider_used=provider,
    )


_SYSTEM_PROMPT = (
    "You extract structured civic intent for JANSETU AI 2.0 (Indian government schemes & services). "
    "Return ONLY valid JSON with keys: classification (one of SCHEME_DISCOVERY, SERVICE_DISCOVERY, "
    "COMBINED_NEED, UNCLEAR), sectors (array from: social_welfare, energy_ev, finance_banking, "
    "education, women_empowerment, agriculture_rural, healthcare_insurance), jurisdiction_state (e.g. 'MH' or null), "
    "beneficiary_types (array), keywords (array of English & regional search terms), "
    "potential_facts (array of {fact_key, value, confidence}), missing_information (array), clarifying_question (string or null). "
    "Never invent scheme names, IDs, URLs, or confirm eligibility."
)


class IntentExtractionService:
    """Orchestrates Sarvam LLM -> Gemini LLM -> Deterministic fallback with strict validation."""

    def __init__(
        self,
        settings: Settings,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._settings = settings
        self._external_client = http_client
        self._fallback = DeterministicIntentExtractor()

    async def _post_json(self, url: str, headers: Dict[str, str], body: Dict[str, Any]) -> httpx.Response:
        if self._external_client is not None:
            return await self._external_client.post(
                url, headers=headers, json=body, timeout=self._settings.llm_timeout_seconds
            )
        async with httpx.AsyncClient() as client:
            return await client.post(
                url, headers=headers, json=body, timeout=self._settings.llm_timeout_seconds
            )

    async def _try_sarvam(self, query: str, locale: str) -> ExtractedIntent:
        url = f"{self._settings.sarvam_base_url.rstrip('/')}/v1/chat/completions"
        headers = {
            "api-subscription-key": self._settings.sarvam_api_key.strip(),
            "Content-Type": "application/json",
        }
        body = {
            "model": self._settings.sarvam_llm_model,
            "temperature": 0.1,
            "max_tokens": 1200,
            "messages": [
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": f"Locale: {locale}\nCitizen input: {query}"},
            ],
        }
        resp = await self._post_json(url, headers, body)
        if resp.status_code != 200:
            raise RuntimeError(f"Sarvam LLM HTTP {resp.status_code}")
        content = resp.json()["choices"][0]["message"]["content"]
        return _validate_llm_payload(content, "sarvam")

    async def _try_gemini(self, query: str, locale: str) -> ExtractedIntent:
        key = self._settings.gemini_api_key.strip()
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._settings.gemini_model}:generateContent?key={key}"
        )
        body = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": f"{_SYSTEM_PROMPT}\n\nLocale: {locale}\nCitizen input: {query}"
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.1,
            },
        }
        resp = await self._post_json(url, {"Content-Type": "application/json"}, body)
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini HTTP {resp.status_code}")
        content = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _validate_llm_payload(content, "gemini")

    async def extract(self, query: str, locale: str = "en-IN") -> ExtractedIntent:
        """Extract validated structured intent, falling back deterministically on error/timeout."""
        errors: List[str] = []

        if self._settings.sarvam_api_key.strip():
            try:
                return await self._try_sarvam(query, locale)
            except Exception as exc:
                errors.append(f"sarvam:{type(exc).__name__}")

        if self._settings.gemini_api_key.strip():
            try:
                return await self._try_gemini(query, locale)
            except Exception as exc:
                errors.append(f"gemini:{type(exc).__name__}")

        return self._fallback.extract(
            query,
            locale=locale,
            provider_error="; ".join(errors) if errors else None,
        )
