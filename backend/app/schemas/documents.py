"""Conditional document requirement and scheme-to-service prerequisite schemas."""

from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

from app.schemas.catalogue import LocalizedText
from app.schemas.rules import RuleNode


class DocumentType(BaseModel):
    """Canonical document type (e.g. Income Certificate, Domicile, Aadhaar)."""

    doc_type_id: str = Field(..., min_length=2, max_length=100)
    name: LocalizedText
    category: Literal["identity", "residence", "income", "education", "caste_category", "bank", "medical", "land", "other"]
    issuing_service_id: Optional[str] = None
    generated_during_application: bool = False
    is_synthetic: bool = False


class DocumentGroupMember(BaseModel):
    doc_type_id: str = Field(..., min_length=2, max_length=100)
    is_mandatory: bool = True
    condition_rule: Optional[RuleNode] = None


class DocumentGroup(BaseModel):
    """Conditional ALL/ANY document group attached to a Scheme or GovernmentService."""

    group_id: str = Field(..., min_length=3, max_length=120)
    logic: Literal["ALL", "ANY"] = "ALL"
    title: LocalizedText
    condition_rule: Optional[RuleNode] = None
    members: List[DocumentGroupMember] = Field(..., min_length=1)
    is_synthetic: bool = False


class PrerequisiteEdgeType(str, Enum):
    ISSUES = "ISSUES"
    RENEWS = "RENEWS"
    CORRECTS = "CORRECTS"
    PREREQUISITE_OF = "PREREQUISITE_OF"


class PrerequisiteEdge(BaseModel):
    """Directed dependency edge connecting schemes, documents, and government services."""

    edge_id: str = Field(..., min_length=3, max_length=120)
    source_entity_type: Literal["scheme", "service", "document"]
    source_entity_id: str = Field(..., min_length=2, max_length=120)
    target_service_id: str = Field(..., min_length=3, max_length=120)
    required_doc_type_id: Optional[str] = None
    edge_type: PrerequisiteEdgeType
    priority: int = Field(default=1, ge=1)
    is_synthetic: bool = False

    @model_validator(mode="after")
    def prevent_self_loop(self) -> "PrerequisiteEdge":
        if self.source_entity_type == "service" and self.source_entity_id == self.target_service_id:
            raise ValueError("Direct self-loop prerequisite edge on the same service is forbidden.")
        return self
