"""Tests for Pydantic knowledge base schemas, integrity validator, and emulator storage."""

import os
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.repositories.boundary import AccessContext, AccessDeniedError
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.catalogue import (
    BenefitDetail,
    LifecycleStatus,
    LocalizedText,
    Scheme,
    SourceVerificationStatus,
)
from app.schemas.documents import PrerequisiteEdge, PrerequisiteEdgeType
from app.schemas.integrity import (
    IntegrityValidationError,
    validate_knowledge_base_integrity,
)
from app.schemas.rules import RuleNode, RuleOperator
from app.schemas.session import CitizenSession, ConfirmedFact, PlanStatus, WorkflowStage
from tests.fixtures.synthetic_catalogue import build_synthetic_knowledge_bundle


def test_synthetic_bundle_passes_schema_and_integrity_validation() -> None:
    bundle = build_synthetic_knowledge_bundle()
    counts = validate_knowledge_base_integrity(
        schemes=bundle["schemes"],
        services=bundle["services"],
        sources=bundle["sources"],
        source_versions=bundle["source_versions"],
        document_types=bundle["document_types"],
        document_groups=bundle["document_groups"],
        prerequisite_edges=bundle["prerequisite_edges"],
    )
    assert counts == {
        "schemes": 1,
        "services": 1,
        "sources": 1,
        "source_versions": 1,
        "document_types": 1,
        "document_groups": 1,
        "prerequisite_edges": 1,
    }
    assert bundle["schemes"][0].is_synthetic is True
    assert bundle["schemes"][0].benefits.amount_status == "unknown"
    assert bundle["schemes"][0].benefits.amount_inr is None


def test_unknown_fields_and_invalid_enum_values_are_rejected() -> None:
    # Unknown benefit cannot carry numeric amount_inr
    with pytest.raises(ValidationError, match="numeric amount_inr"):
        BenefitDetail(
            benefit_type="cash_transfer",
            amount_status="unknown",
            amount_inr=1000.0,
            summary=LocalizedText(translations={"en-IN": "Test"}),
        )

    # Invalid sector rejected
    bundle = build_synthetic_knowledge_bundle()
    raw_scheme = bundle["schemes"][0].model_dump()
    raw_scheme["sector"] = "invalid_sector"
    with pytest.raises(ValidationError, match="Invalid sector"):
        Scheme(**raw_scheme)

    # Self-loop prerequisite edge rejected
    with pytest.raises(ValidationError, match="self-loop"):
        PrerequisiteEdge(
            edge_id="edge_loop",
            source_entity_type="service",
            source_entity_id="svc_a",
            target_service_id="svc_a",
            edge_type=PrerequisiteEdgeType.PREREQUISITE_OF,
        )

    # Empty AND rule rejected
    with pytest.raises(ValidationError, match="at least one child"):
        RuleNode(rule_id="bad_and", operator=RuleOperator.AND, children=[])


def test_integrity_validator_catches_duplicates_and_dangling_references() -> None:
    bundle = build_synthetic_knowledge_bundle()

    # Duplicate scheme ID
    dup_scheme = bundle["schemes"][0].model_copy(update={"canonical_slug": "other-slug"})
    with pytest.raises(IntegrityValidationError, match="Duplicate scheme_id"):
        validate_knowledge_base_integrity(
            schemes=[bundle["schemes"][0], dup_scheme],
            services=bundle["services"],
            sources=bundle["sources"],
            source_versions=bundle["source_versions"],
            document_types=bundle["document_types"],
            document_groups=bundle["document_groups"],
            prerequisite_edges=bundle["prerequisite_edges"],
        )

    # Dangling target_service_id in prerequisite edge
    bad_edge = bundle["prerequisite_edges"][0].model_copy(
        update={"target_service_id": "missing_svc"}
    )
    with pytest.raises(IntegrityValidationError, match="missing target_service_id"):
        validate_knowledge_base_integrity(
            schemes=bundle["schemes"],
            services=bundle["services"],
            sources=bundle["sources"],
            source_versions=bundle["source_versions"],
            document_types=bundle["document_types"],
            document_groups=bundle["document_groups"],
            prerequisite_edges=[bad_edge],
        )

    # Published scheme using unapproved source
    unapproved_src = bundle["sources"][0].model_copy(
        update={"verification_status": SourceVerificationStatus.PENDING}
    )
    with pytest.raises(IntegrityValidationError, match="unapproved source"):
        validate_knowledge_base_integrity(
            schemes=bundle["schemes"],
            services=bundle["services"],
            sources=[unapproved_src],
            source_versions=bundle["source_versions"],
            document_types=bundle["document_types"],
            document_groups=bundle["document_groups"],
            prerequisite_edges=bundle["prerequisite_edges"],
        )


def test_all_five_lifecycle_states_and_session_models_validate() -> None:
    assert {s.value for s in LifecycleStatus} == {
        "DRAFT",
        "REVIEWED_DISCOVERY",
        "WORKFLOW_READY",
        "STALE",
        "ARCHIVED",
    }

    now = datetime.now(timezone.utc)
    session = CitizenSession(
        session_id="sess_valid_01",
        locale="mr-IN",
        consent_accepted=True,
        stage=WorkflowStage.ELIGIBILITY,
        created_at=now,
        updated_at=now,
        expires_at=now + timedelta(hours=24),
    )
    fact = ConfirmedFact(
        fact_id="fact_01",
        session_id=session.session_id,
        fact_key="age",
        value=65,
        value_type="number",
        provenance="user_voice_confirmed",
        explicit_confirmation=True,
        confirmed_at=now,
    )
    assert session.stage == WorkflowStage.ELIGIBILITY
    assert fact.explicit_confirmation is True
    assert PlanStatus.SUBMISSION_REPORTED.value == "SUBMISSION_REPORTED"


@pytest.mark.skipif(
    not os.environ.get("FIRESTORE_EMULATOR_HOST"),
    reason="Requires FIRESTORE_EMULATOR_HOST for emulator persistence test",
)
def test_synthetic_schema_roundtrip_and_boundary_in_emulator() -> None:
    bundle = build_synthetic_knowledge_bundle()
    scheme: Scheme = bundle["schemes"][0].model_copy(
        update={"lifecycle_status": LifecycleStatus.DRAFT}
    )
    service = bundle["services"][0].model_copy(
        update={"lifecycle_status": LifecycleStatus.DRAFT}
    )

    settings = Settings(
        firebase_project_id=os.environ.get("FIREBASE_PROJECT_ID", "demo-codeclash-2026"),
        firestore_emulator_host=os.environ["FIRESTORE_EMULATOR_HOST"],
    )
    repo = FirestoreRepository(settings=settings)
    reviewer = AccessContext(actor_role="reviewer")
    citizen = AccessContext(actor_role="citizen", session_id="sess_schema_test")

    # Citizen cannot write scheme/service records
    with pytest.raises(AccessDeniedError):
        repo.set_doc("schemes", scheme.scheme_id, scheme.model_dump(mode="json"), citizen)

    # Reviewer persists validated DRAFT synthetic scheme & service; citizen cannot see DRAFT/synthetic
    repo.set_doc("schemes", scheme.scheme_id, scheme.model_dump(mode="json"), reviewer)
    repo.set_doc("services", service.service_id, service.model_dump(mode="json"), reviewer)

    assert repo.get_doc("schemes", scheme.scheme_id, citizen) is None
    loaded_scheme = repo.get_doc("schemes", scheme.scheme_id, reviewer)
    loaded_service = repo.get_doc("services", service.service_id, reviewer)
    assert loaded_scheme is not None and Scheme(**loaded_scheme).is_synthetic is True
    assert loaded_service is not None and loaded_service["service_category"] == "issuance"

    # Cleanup
    repo.delete_doc("schemes", scheme.scheme_id, reviewer)
    repo.delete_doc("services", service.service_id, reviewer)
