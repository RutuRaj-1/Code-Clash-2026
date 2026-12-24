"""Canonical domain taxonomy for JANSETU AI 2.0."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class SectorDefinition:
    """Immutable definition of one supported government scheme sector."""

    id: str
    name: str
    target_scheme_count: int


SECTORS: Tuple[SectorDefinition, ...] = (
    SectorDefinition(
        id="social_welfare",
        name="Social Welfare & Senior Citizen Support",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="energy_ev",
        name="Energy & Electric Mobility",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="finance_banking",
        name="Finance, Banking & Credit",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="education",
        name="Education & Scholarships",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="women_empowerment",
        name="Women & Child Empowerment",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="agriculture_rural",
        name="Agriculture & Rural Development",
        target_scheme_count=50,
    ),
    SectorDefinition(
        id="healthcare_insurance",
        name="Healthcare & Public Insurance",
        target_scheme_count=50,
    ),
)

TARGET_TOTAL_SCHEMES: int = sum(sector.target_scheme_count for sector in SECTORS)
TARGET_SECTOR_COUNT: int = len(SECTORS)
TARGET_DISTINCT_SERVICES: int = 100
SUPPORTED_LOCALES: Tuple[str, ...] = (
    "en-IN",
    "hi-IN",
    "mr-IN",
    "bn-IN",
    "te-IN",
    "ta-IN",
    "gu-IN",
)
