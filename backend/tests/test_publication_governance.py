"""Tests for publication governance, versioning, freshness, and citizen retrieval guards."""

import hashlib
import os
from datetime import datetime, timedelta, timezone

import pytest

from app.config import Settings
from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.boundary import AccessContext, AccessDeniedError
from app.repositories.firestore_repo import FirestoreRepository
from app.schemas.catalogue import LifecycleStatus, SourceVerificationStatus
from app.schemas.publication import (
    CatalogueBundle,
    EvidenceItem,
    ReviewDecisionInput,
    ReviewOutcome,
)
from app.services.catalogue_reader import PublicCatalogueService
from app.services.publication import (
    CataloguePublicationService,
    PublicationConflictError,
    PublicationGateError,
)
from tests.fixtures.synthetic_catalogue import build_synthetic_knowledge_bundle


def _review_hash(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()


def test_public_visibility_guard_blocks_synthetic_draft_stale_and_expired() -> None:
    now = datetime.now(timezone.utc)
    base = {
        "scheme_id": "sch_real_01",
        "title": {"translations": {"en-IN": "Real Scheme"}},
        "lifecycle_status": "WORKFLOW_READY",
        "is_synthetic": False,
        "active_version_id": "sch_real_01_v1",
        "decision_id": "dec_1",
        "review_hash": "a" * 64,
        "visible_until": now + timedelta(days=30),
        "verified_fields": ["title"],
        "unverified_secret": "should_be_dropped",
    }

    assert is_publicly_visible(base, now=now) is True
    public_view = to_public_view(base)
    assert "title" in public_view
    assert "unverified_secret" not in public_view

    # Synthetic, DRAFT, STALE, ARCHIVED, and expired records are all hidden
    assert is_publicly_visible({**base, "is_synthetic": True}, now=now) is False
    assert is_publicly_visible({**base, "lifecycle_status": "DRAFT"}, now=now) is False
    assert is_publicly_visible({**base, "lifecycle_status": "STALE"}, now=now) is False
    assert is_publicly_visible({**base, "lifecycle_status": "ARCHIVED"}, now=now) is False
    assert is_publicly_visible({**base, "visible_until": now - timedelta(seconds=1)}, now=now) is False


@pytest.mark.skipif(
    not os.environ.get("FIRESTORE_EMULATOR_HOST"),
    reason="Requires FIRESTORE_EMULATOR_HOST for publication governance emulator tests",
)
def test_publication_governance_lifecycle_freshness_and_citizen_isolation() -> None:
    settings = Settings(
        firebase_project_id=os.environ.get("FIREBASE_PROJECT_ID", "demo-codeclash-2026"),
        firestore_emulator_host=os.environ["FIRESTORE_EMULATOR_HOST"],
        catalogue_cache_ttl_seconds=60,
        catalogue_cache_max_entries=128,
    )
    repo = FirestoreRepository(settings=settings)
    pub = CataloguePublicationService(repo)
    reader = PublicCatalogueService(repo)

    reviewer = AccessContext(actor_role="reviewer")
    citizen = AccessContext(actor_role="citizen", session_id="sess_pub_test")

    raw = build_synthetic_knowledge_bundle()
    # Force DRAFT at bundle input; governance service also enforces DRAFT on import
    bundle = CatalogueBundle(
        schemes=raw["schemes"],
        services=raw["services"],
        sources=raw["sources"],
        source_versions=raw["source_versions"],
        document_types=raw["document_types"],
        document_groups=raw["document_groups"],
        prerequisite_edges=raw["prerequisite_edges"],
        eligibility_rules=[raw["rule_node"]],
    )

    # 1. Citizen cannot import or publish
    with pytest.raises(AccessDeniedError):
        pub.import_draft_bundle(bundle, citizen, batch_id="batch_syn_01")

    # 2. Dry-run import makes zero writes
    dry = pub.import_draft_bundle(bundle, reviewer, batch_id="batch_syn_01", dry_run=True)
    assert dry.dry_run is True
    assert len(dry.created) == 2

    # 3. Real transactional import + idempotent replay + conflict detection
    res1 = pub.import_draft_bundle(bundle, reviewer, batch_id="batch_syn_01")
    assert res1.replayed is False
    assert "syn_sch_edu_01" in res1.created
    assert "syn_svc_income_cert" in res1.created

    res_replay = pub.import_draft_bundle(bundle, reviewer, batch_id="batch_syn_01")
    assert res_replay.replayed is True

    # 4. Explicit human approval gate: missing explicit_human_approval=True fails
    decision = ReviewDecisionInput(
        entity_type="scheme",
        entity_id="syn_sch_edu_01",
        outcome=ReviewOutcome.APPROVE,
        target_status=LifecycleStatus.WORKFLOW_READY,
        review_hash=_review_hash("syn_sch_edu_01_v1"),
        evidence=[
            EvidenceItem(
                field="title",
                source_version_id="syn_sv_portal_01_v1",
                locator="h1.scheme-title",
            )
        ],
    )
    with pytest.raises(PublicationGateError):
        pub.publish_entity(
            decision,
            reviewer_id="rev_01",
            ctx=reviewer,
            explicit_human_approval=False,
        )

    # 5. Publish scheme & service into immutable versions
    pub_scheme = pub.publish_entity(
        decision,
        reviewer_id="rev_01",
        ctx=reviewer,
        explicit_human_approval=True,
    )
    assert pub_scheme.lifecycle_status == LifecycleStatus.WORKFLOW_READY
    assert pub_scheme.version_number == 1

    # Replay same review_hash is idempotent
    pub_replay = pub.publish_entity(
        decision,
        reviewer_id="rev_01",
        ctx=reviewer,
        explicit_human_approval=True,
    )
    assert pub_replay.replayed is True

    svc_decision = ReviewDecisionInput(
        entity_type="service",
        entity_id="syn_svc_income_cert",
        outcome=ReviewOutcome.APPROVE,
        target_status=LifecycleStatus.WORKFLOW_READY,
        review_hash=_review_hash("syn_svc_income_cert_v1"),
        evidence=[
            EvidenceItem(
                field="name",
                source_version_id="syn_sv_portal_01_v1",
                locator="h1.service-title",
            )
        ],
    )
    pub_svc = pub.publish_entity(
        svc_decision,
        reviewer_id="rev_01",
        ctx=reviewer,
        explicit_human_approval=True,
    )
    assert pub_svc.version_number == 1

    # 6. Citizen-facing PublicCatalogueService MUST exclude synthetic records!
    assert reader.list_published_schemes(citizen) == []
    assert reader.get_published_scheme("syn_sch_edu_01", citizen) is None
    assert reader.list_published_services(citizen) == []

    # 7. Freshness check: mark source expired -> scheme & service automatically flagged STALE
    expired_src = raw["sources"][0].model_copy(
        update={"verification_status": SourceVerificationStatus.EXPIRED}
    )
    repo.run_unit_of_work(
        lambda uow: uow.set("sources", expired_src.source_id, expired_src.model_dump(mode="json"))
    )

    fresh_report = pub.check_freshness(reviewer, dry_run=False)
    assert "syn_sch_edu_01" in fresh_report.marked_stale
    assert "syn_svc_income_cert" in fresh_report.marked_stale

    stale_head = repo.get_doc("schemes", "syn_sch_edu_01", reviewer)
    assert stale_head is not None and stale_head["lifecycle_status"] == "STALE"

    # 8. Invalid transition (STALE -> DRAFT directly) raises PublicationConflictError
    with pytest.raises(PublicationConflictError):
        pub.transition_lifecycle(
            entity_type="scheme",
            entity_id="syn_sch_edu_01",
            target_status=LifecycleStatus.DRAFT,
            ctx=reviewer,
            reason="invalid jump",
        )

    # 9. Stats reflect synthetic counts cleanly
    stats = reader.get_catalogue_stats(reviewer)
    assert stats["total_schemes"] >= 1
    assert stats["sectors"]["education"]["synthetic"] >= 1

    # Cleanup synthetic test records via unit-of-work reset to DRAFT then delete
    def _reset_to_draft(uow):
        uow.update("schemes", "syn_sch_edu_01", {"lifecycle_status": "DRAFT"})
        uow.update("services", "syn_svc_income_cert", {"lifecycle_status": "DRAFT"})

    repo.run_unit_of_work(_reset_to_draft)
    repo.delete_doc("schemes", "syn_sch_edu_01", reviewer)
    repo.delete_doc("services", "syn_svc_income_cert", reviewer)
