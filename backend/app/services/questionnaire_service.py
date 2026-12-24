"""Adaptive question selector that deduplicates shared requirements and reuses confirmed facts."""

from __future__ import annotations

from typing import Dict, List, Literal, Optional, Sequence, Set

from pydantic import BaseModel, Field

from app.schemas.rules import QuestionField
from app.schemas.session import ConfirmedFact
from app.services.eligibility_engine import SchemeEligibilityResult


class AdaptiveQuestionOption(BaseModel):
    value: str
    label: Dict[str, str] = Field(default_factory=dict)


class AdaptiveQuestion(BaseModel):
    """Deduplicated question presented to the citizen."""

    fact_key: str
    input_type: Literal["multiple_choice", "boolean", "numeric", "date", "text"]
    prompt: Dict[str, str] = Field(default_factory=dict)
    help_text: Dict[str, str] = Field(default_factory=dict)
    options: List[AdaptiveQuestionOption] = Field(default_factory=list)
    high_impact_confirmation: bool = True
    used_by_scheme_ids: List[str] = Field(default_factory=list)


def _humanize_fact_key(fact_key: str) -> str:
    return fact_key.replace("_", " ").strip().capitalize()


def select_adaptive_questions(
    *,
    evaluations: Sequence[SchemeEligibilityResult],
    question_catalog: Dict[str, QuestionField],
    confirmed_facts: Dict[str, ConfirmedFact],
    skipped_fact_keys: Set[str],
) -> List[AdaptiveQuestion]:
    """Select and rank unresolved questions, deduplicating across candidate schemes."""
    usage_map: Dict[str, List[str]] = {}
    for ev in evaluations:
        if ev.is_discovery_only:
            continue
        for trace in ev.unknown_rules:
            fk = trace.fact_key
            if not fk:
                continue
            if fk in confirmed_facts and confirmed_facts[fk].explicit_confirmation:
                continue
            if fk in skipped_fact_keys:
                continue
            usage_map.setdefault(fk, [])
            if ev.scheme_id not in usage_map[fk]:
                usage_map[fk].append(ev.scheme_id)

    questions: List[AdaptiveQuestion] = []
    for fact_key, scheme_ids in usage_map.items():
        qfield = question_catalog.get(fact_key)
        if qfield is not None:
            questions.append(
                AdaptiveQuestion(
                    fact_key=fact_key,
                    input_type=qfield.input_type,
                    prompt=dict(qfield.prompt.translations),
                    help_text=dict(qfield.help_text.translations) if qfield.help_text else {},
                    options=[
                        AdaptiveQuestionOption(
                            value=opt.value,
                            label=dict(opt.label.translations),
                        )
                        for opt in qfield.options
                    ],
                    high_impact_confirmation=qfield.high_impact_confirmation,
                    used_by_scheme_ids=scheme_ids,
                )
            )
        else:
            questions.append(
                AdaptiveQuestion(
                    fact_key=fact_key,
                    input_type="text",
                    prompt={"en-IN": f"Please provide: {_humanize_fact_key(fact_key)}"},
                    help_text={},
                    options=[],
                    high_impact_confirmation=True,
                    used_by_scheme_ids=scheme_ids,
                )
            )

    # Prioritize questions that resolve the most candidate schemes first
    questions.sort(key=lambda q: (-len(q.used_by_scheme_ids), q.fact_key))
    return questions
