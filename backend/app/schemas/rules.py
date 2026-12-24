"""Deterministic eligibility rule AST and adaptive question schemas."""

from enum import Enum
from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

from app.schemas.catalogue import LocalizedText


class RuleOperator(str, Enum):
    AND = "AND"
    OR = "OR"
    NOT = "NOT"
    EQ = "EQ"
    NEQ = "NEQ"
    IN = "IN"
    NOT_IN = "NOT_IN"
    LT = "LT"
    LTE = "LTE"
    GT = "GT"
    GTE = "GTE"
    BETWEEN = "BETWEEN"


class RuleNode(BaseModel):
    """Typed eligibility rule expression node evaluated deterministically in K3 logic."""

    rule_id: str = Field(..., min_length=2, max_length=100)
    operator: RuleOperator
    fact_key: Optional[str] = None
    value: Optional[Any] = None
    values: Optional[List[Any]] = None
    min_value: Optional[float | str] = None
    max_value: Optional[float | str] = None
    children: List["RuleNode"] = Field(default_factory=list)
    evidence_source_version_id: Optional[str] = None
    description: Optional[LocalizedText] = None

    @model_validator(mode="after")
    def validate_operator_shape(self) -> "RuleNode":
        if self.operator in (RuleOperator.AND, RuleOperator.OR):
            if not self.children:
                raise ValueError(f"{self.operator.value} requires at least one child node.")
        elif self.operator == RuleOperator.NOT:
            if len(self.children) != 1:
                raise ValueError("NOT requires exactly one child node.")
        else:
            if not self.fact_key:
                raise ValueError(f"Leaf operator {self.operator.value} requires fact_key.")
            if self.operator == RuleOperator.BETWEEN and (
                self.min_value is None or self.max_value is None
            ):
                raise ValueError("BETWEEN requires min_value and max_value.")
            if self.operator in (RuleOperator.IN, RuleOperator.NOT_IN) and not self.values:
                raise ValueError(f"{self.operator.value} requires non-empty values list.")
        return self


RuleNode.model_rebuild()


class QuestionOption(BaseModel):
    value: str
    label: LocalizedText


class QuestionField(BaseModel):
    """Adaptive question definition linked to a canonical fact_key."""

    fact_key: str = Field(..., min_length=2, max_length=100)
    input_type: Literal["multiple_choice", "boolean", "numeric", "date", "text"]
    prompt: LocalizedText
    help_text: Optional[LocalizedText] = None
    options: List[QuestionOption] = Field(default_factory=list)
    high_impact_confirmation: bool = True

    @model_validator(mode="after")
    def validate_options(self) -> "QuestionField":
        if self.input_type == "multiple_choice" and not self.options:
            raise ValueError("multiple_choice QuestionField requires non-empty options.")
        return self
