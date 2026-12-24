"""Clearly labelled synthetic fixtures for schema, integrity, and emulator tests."""

from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.catalogue import (
    ApplicationChannel,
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
)
from app.schemas.documents import (
    DocumentGroup,
    DocumentGroupMember,
    DocumentType,
    PrerequisiteEdge,
    PrerequisiteEdgeType,
)
from app.schemas.rules import RuleNode, RuleOperator


def build_synthetic_knowledge_bundle() -> Dict[str, Any]:
    """Return a valid synthetic bundle marked is_synthetic=True."""
    now = datetime(2026, 12, 24, 6, 0, 0, tzinfo=timezone.utc)

    source = SourceRecord(
        source_id="syn_src_portal_01",
        authority="Synthetic State Portal Authority",
        official_url="https://example.gov.in/synthetic-portal",
        source_type="portal",
        verification_status=SourceVerificationStatus.APPROVED,
        is_synthetic=True,
    )
    source_version = SourceVersion(
        source_version_id="syn_sv_portal_01_v1",
        source_id=source.source_id,
        content_sha256="a" * 64,
        retrieved_at=now,
        snapshot_status=SnapshotStatus.LIVE_VERIFIED,
        is_synthetic=True,
    )

    service = GovernmentService(
        service_id="syn_svc_income_cert",
        canonical_slug="synthetic-income-certificate-issuance",
        service_category="issuance",
        name=LocalizedText(translations={"en-IN": "Synthetic Income Certificate"}),
        purpose=LocalizedText(
            translations={"en-IN": "Issuance of annual family income certificate"}
        ),
        department="Revenue Department (Synthetic)",
        jurisdiction=JurisdictionScope(level="state", state_code="MH"),
        fees=ServiceFeeInfo(fee_status="unknown", unknown_reason="District fee varies"),
        processing_time=ProcessingTimeInfo(
            min_days=7, max_days=15, timeline_status="published"
        ),
        official_channels=[ApplicationChannel.OFFICIAL_PORTAL, ApplicationChannel.CSC_ASSISTED],
        official_portal_url="https://example.gov.in/synthetic-income-cert",
        source_version_ids=[source_version.source_version_id],
        lifecycle_status=LifecycleStatus.WORKFLOW_READY,
        is_synthetic=True,
    )

    doc_type = DocumentType(
        doc_type_id="syn_doc_income_cert",
        name=LocalizedText(translations={"en-IN": "Synthetic Income Certificate"}),
        category="income",
        issuing_service_id=service.service_id,
        is_synthetic=True,
    )

    doc_group = DocumentGroup(
        group_id="syn_dg_income_proof",
        logic="ALL",
        title=LocalizedText(translations={"en-IN": "Income Proof Group"}),
        members=[DocumentGroupMember(doc_type_id=doc_type.doc_type_id, is_mandatory=True)],
        is_synthetic=True,
    )

    rule_node = RuleNode(
        rule_id="syn_rule_income_lte",
        operator=RuleOperator.LTE,
        fact_key="family_annual_income_inr",
        value=250000,
        evidence_source_version_id=source_version.source_version_id,
    )

    scheme = Scheme(
        scheme_id="syn_sch_edu_01",
        canonical_slug="synthetic-post-matric-scholarship",
        sector="education",
        title=LocalizedText(translations={"en-IN": "Synthetic Post-Matric Scholarship"}),
        short_description=LocalizedText(
            translations={"en-IN": "Synthetic tuition assistance for eligible students"}
        ),
        jurisdiction=JurisdictionScope(level="state", state_code="MH"),
        beneficiaries=["student"],
        benefits=BenefitDetail(
            benefit_type="scholarship",
            amount_status="unknown",
            unknown_reason="Depends on course fee structure",
            summary=LocalizedText(translations={"en-IN": "Tuition fee reimbursement"}),
        ),
        eligibility_summary=LocalizedText(
            translations={"en-IN": "Resident student with family income <= 2.5 lakh"}
        ),
        rule_group_id=rule_node.rule_id,
        document_group_ids=[doc_group.group_id],
        application_channels=[ApplicationChannel.OFFICIAL_PORTAL],
        official_portal_url="https://example.gov.in/synthetic-scholarship",
        deadline_status="unknown",
        active_version_id="syn_sch_edu_01_v1",
        source_version_ids=[source_version.source_version_id],
        lifecycle_status=LifecycleStatus.WORKFLOW_READY,
        last_reviewed_at=now,
        is_synthetic=True,
    )

    edge = PrerequisiteEdge(
        edge_id="syn_edge_sch_to_income_svc",
        source_entity_type="scheme",
        source_entity_id=scheme.scheme_id,
        target_service_id=service.service_id,
        required_doc_type_id=doc_type.doc_type_id,
        edge_type=PrerequisiteEdgeType.ISSUES,
        priority=1,
        is_synthetic=True,
    )

    return {
        "schemes": [scheme],
        "services": [service],
        "sources": [source],
        "source_versions": [source_version],
        "document_types": [doc_type],
        "document_groups": [doc_group],
        "prerequisite_edges": [edge],
        "rule_node": rule_node,
    }
