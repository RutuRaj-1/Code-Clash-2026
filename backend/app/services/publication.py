"""Reviewer-controlled publication governance, versioning, freshness, and audit logs."""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set

from app.domain.visibility import as_utc
from app.repositories.boundary import AccessContext, AccessDeniedError
from app.repositories.firestore_repo import FirestoreRepository
from app.repositories.unit_of_work import CatalogueUnitOfWork
from app.schemas.catalogue import (
    LifecycleStatus,
    SourceVerificationStatus,
)
from app.schemas.integrity import validate_knowledge_base_integrity
from app.schemas.publication import (
    CatalogueBundle,
    EntityType,
    Finding,
    FreshnessReport,
    ImportResult,
    PublishResult,
    ReviewDecisionInput,
    ReviewOutcome,
)

ALLOWED_TRANSITIONS: Dict[LifecycleStatus, Set[LifecycleStatus]] = {
    LifecycleStatus.DRAFT: {
        LifecycleStatus.REVIEWED_DISCOVERY,
        LifecycleStatus.WORKFLOW_READY,
        LifecycleStatus.ARCHIVED,
    },
    LifecycleStatus.REVIEWED_DISCOVERY: {
        LifecycleStatus.WORKFLOW_READY,
        LifecycleStatus.STALE,
        LifecycleStatus.ARCHIVED,
    },
    LifecycleStatus.WORKFLOW_READY: {
        LifecycleStatus.STALE,
        LifecycleStatus.ARCHIVED,
    },
    LifecycleStatus.STALE: {
        LifecycleStatus.REVIEWED_DISCOVERY,
        LifecycleStatus.WORKFLOW_READY,
        LifecycleStatus.ARCHIVED,
    },
    LifecycleStatus.ARCHIVED: {
        LifecycleStatus.DRAFT,
    },
}


class PublicationGateError(PermissionError):
    """Raised when reviewer approval, role, or evidence gates are not satisfied."""


class PublicationConflictError(ValueError):
    """Raised on version/checksum conflict or invalid lifecycle transition."""


def _canonical_hash(payload: Any) -> str:
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _require_editorial_role(ctx: AccessContext) -> None:
    if ctx.actor_role not in ("reviewer", "admin", "system"):
        raise AccessDeniedError(
            f"Role '{ctx.actor_role}' is not permitted to perform catalogue governance."
        )


class CataloguePublicationService:
    """Transactional governance for importing, reviewing, publishing, and auditing."""

    def __init__(self, repo: FirestoreRepository) -> None:
        self._repo = repo

    def import_draft_bundle(
        self,
        bundle: CatalogueBundle,
        ctx: AccessContext,
        *,
        batch_id: str,
        dry_run: bool = False,
    ) -> ImportResult:
        """Validate and atomically import a DRAFT bundle with batch idempotency."""
        _require_editorial_role(ctx)

        validate_knowledge_base_integrity(
            schemes=bundle.schemes,
            services=bundle.services,
            sources=bundle.sources,
            source_versions=bundle.source_versions,
            document_types=bundle.document_types,
            document_groups=bundle.document_groups,
            prerequisite_edges=bundle.prerequisite_edges,
        )

        bundle_dict = bundle.model_dump(mode="json")
        bundle_hash = _canonical_hash(bundle_dict)

        if dry_run:
            return ImportResult(
                batch_id=batch_id,
                bundle_hash=bundle_hash,
                created=[s.scheme_id for s in bundle.schemes]
                + [svc.service_id for svc in bundle.services],
                dry_run=True,
            )

        def _txn(uow: CatalogueUnitOfWork) -> ImportResult:
            existing_batch = uow.get("import_batches", batch_id)
            if existing_batch is not None:
                if existing_batch.get("bundle_hash") == bundle_hash:
                    return ImportResult(
                        batch_id=batch_id,
                        bundle_hash=bundle_hash,
                        replayed=True,
                    )
                raise PublicationConflictError(
                    f"Import batch '{batch_id}' already exists with a different bundle_hash."
                )

            now = datetime.now(timezone.utc)
            created: List[str] = []
            updated: List[str] = []
            unchanged: List[str] = []

            # Read existing heads in one batch before writing
            head_keys = [("schemes", s.scheme_id) for s in bundle.schemes] + [
                ("services", svc.service_id) for svc in bundle.services
            ]
            existing_heads = uow.get_many(head_keys)

            for src in bundle.sources:
                uow.set("sources", src.source_id, src.model_dump(mode="json"))
            for sv in bundle.source_versions:
                uow.set("source_versions", sv.source_version_id, sv.model_dump(mode="json"))
            for dt in bundle.document_types:
                uow.set("document_types", dt.doc_type_id, dt.model_dump(mode="json"))
            for dg in bundle.document_groups:
                uow.set("document_groups", dg.group_id, dg.model_dump(mode="json"))
            for edge in bundle.prerequisite_edges:
                uow.set("prerequisite_edges", edge.edge_id, edge.model_dump(mode="json"))
            for rule in bundle.eligibility_rules:
                uow.set("eligibility_rules", rule.rule_id, rule.model_dump(mode="json"))

            for scheme in bundle.schemes:
                draft = scheme.model_copy(update={"lifecycle_status": LifecycleStatus.DRAFT})
                payload = draft.model_dump(mode="json")
                payload["draft_hash"] = _canonical_hash(payload)
                uow.set("catalogue_drafts", f"scheme:{scheme.scheme_id}", payload)
                prev = existing_heads.get(("schemes", scheme.scheme_id))
                if prev is None:
                    uow.set("schemes", scheme.scheme_id, payload)
                    created.append(scheme.scheme_id)
                elif prev.get("draft_hash") == payload["draft_hash"]:
                    unchanged.append(scheme.scheme_id)
                else:
                    uow.set("schemes", scheme.scheme_id, payload)
                    updated.append(scheme.scheme_id)

            for svc in bundle.services:
                draft = svc.model_copy(update={"lifecycle_status": LifecycleStatus.DRAFT})
                payload = draft.model_dump(mode="json")
                payload["draft_hash"] = _canonical_hash(payload)
                uow.set("catalogue_drafts", f"service:{svc.service_id}", payload)
                prev = existing_heads.get(("services", svc.service_id))
                if prev is None:
                    uow.set("services", svc.service_id, payload)
                    created.append(svc.service_id)
                elif prev.get("draft_hash") == payload["draft_hash"]:
                    unchanged.append(svc.service_id)
                else:
                    uow.set("services", svc.service_id, payload)
                    updated.append(svc.service_id)

            uow.create(
                "import_batches",
                batch_id,
                {
                    "batch_id": batch_id,
                    "bundle_hash": bundle_hash,
                    "imported_at": now,
                    "created_count": len(created),
                    "updated_count": len(updated),
                    "unchanged_count": len(unchanged),
                },
            )
            uow.create(
                "audit_logs",
                f"audit_import_{batch_id}",
                {
                    "event_type": "draft_bundle_import",
                    "batch_id": batch_id,
                    "actor_role": ctx.actor_role,
                    "recorded_at": now,
                    "created": created,
                    "updated": updated,
                },
            )
            return ImportResult(
                batch_id=batch_id,
                bundle_hash=bundle_hash,
                created=created,
                updated=updated,
                unchanged=unchanged,
                write_count=uow.write_count,
            )

        return self._repo.run_unit_of_work(_txn)

    def publish_entity(
        self,
        decision: ReviewDecisionInput,
        *,
        reviewer_id: str,
        ctx: AccessContext,
        explicit_human_approval: bool = False,
        visible_until: Optional[datetime] = None,
    ) -> PublishResult:
        """Promote a Scheme or GovernmentService with explicit reviewer & evidence gates."""
        _require_editorial_role(ctx)
        if not explicit_human_approval or not reviewer_id.strip():
            raise PublicationGateError(
                "Publication requires explicit_human_approval=True and a non-empty reviewer_id."
            )

        head_col = "schemes" if decision.entity_type == "scheme" else "services"
        ver_col = "scheme_versions" if decision.entity_type == "scheme" else "service_versions"
        now = datetime.now(timezone.utc)
        expiry = as_utc(visible_until) if visible_until else (now + timedelta(days=90))

        def _txn(uow: CatalogueUnitOfWork) -> PublishResult:
            head = uow.get(head_col, decision.entity_id)
            if head is None:
                raise PublicationConflictError(
                    f"{decision.entity_type} '{decision.entity_id}' does not exist."
                )

            current_status = LifecycleStatus(head.get("lifecycle_status", "DRAFT"))

            if decision.outcome == ReviewOutcome.REJECT:
                dec_id = f"dec_{decision.entity_type}_{decision.entity_id}_{decision.review_hash[:10]}"
                if uow.get("review_decisions", dec_id) is None:
                    uow.create(
                        "review_decisions",
                        dec_id,
                        {
                            "decision_id": dec_id,
                            "entity_type": decision.entity_type,
                            "entity_id": decision.entity_id,
                            "outcome": ReviewOutcome.REJECT.value,
                            "reviewer_id": reviewer_id,
                            "notes": decision.notes,
                            "recorded_at": now,
                        },
                    )
                uow.create(
                    "audit_logs",
                    f"audit_reject_{dec_id}",
                    {
                        "event_type": "review_rejected",
                        "entity_type": decision.entity_type,
                        "entity_id": decision.entity_id,
                        "reviewer_id": reviewer_id,
                        "recorded_at": now,
                    },
                )
                return PublishResult(
                    entity_type=decision.entity_type,
                    entity_id=decision.entity_id,
                    version_id=str(head.get("active_version_id") or ""),
                    version_number=int(head.get("active_version_number") or 0),
                    lifecycle_status=current_status,
                )

            # Idempotency / conflict check against existing decision
            if (
                head.get("review_hash") == decision.review_hash
                and head.get("lifecycle_status") == decision.target_status.value
            ):
                return PublishResult(
                    entity_type=decision.entity_type,
                    entity_id=decision.entity_id,
                    version_id=str(head.get("active_version_id")),
                    version_number=int(head.get("active_version_number") or 1),
                    lifecycle_status=decision.target_status,
                    replayed=True,
                )

            if decision.target_status not in ALLOWED_TRANSITIONS.get(current_status, set()):
                raise PublicationConflictError(
                    f"Invalid lifecycle transition from {current_status.value} to {decision.target_status.value}."
                )

            # Evidence & source freshness gate
            sv_ids = list(head.get("source_version_ids") or [])
            if not sv_ids:
                raise PublicationGateError("Cannot publish entity without source_version_ids.")

            sv_map = uow.get_many([("source_versions", sv_id) for sv_id in sv_ids])
            if len(sv_map) != len(set(sv_ids)):
                raise PublicationGateError("One or more source_version_ids do not exist.")

            src_ids = {sv["source_id"] for sv in sv_map.values()}
            src_map = uow.get_many([("sources", src_id) for src_id in src_ids])
            for sv in sv_map.values():
                parent_src = src_map.get(("sources", sv["source_id"]))
                if (
                    parent_src is None
                    or parent_src.get("verification_status") != SourceVerificationStatus.APPROVED.value
                ):
                    raise PublicationGateError(
                        f"Source '{sv['source_id']}' is not APPROVED."
                    )
                eff_until = sv.get("effective_until")
                if isinstance(eff_until, datetime) and as_utc(eff_until) <= now:
                    raise PublicationGateError(
                        f"SourceVersion '{sv['source_version_id']}' is expired."
                    )

            for ev in decision.evidence:
                if ev.source_version_id not in sv_ids:
                    raise PublicationGateError(
                        f"Evidence references unknown source_version_id '{ev.source_version_id}'."
                    )

            if decision.entity_type == "scheme" and decision.target_status == LifecycleStatus.WORKFLOW_READY:
                has_workflow = bool(
                    head.get("application_steps")
                    or head.get("document_group_ids")
                    or head.get("rule_group_id")
                )
                if not has_workflow:
                    raise PublicationGateError(
                        "WORKFLOW_READY scheme requires application_steps, document_group_ids, or rule_group_id."
                    )

            next_ver_num = int(head.get("active_version_number") or 0) + 1
            version_id = f"{decision.entity_id}_v{next_ver_num}"
            dec_id = f"dec_{decision.entity_type}_{decision.entity_id}_v{next_ver_num}"
            verified_fields = sorted({ev.field for ev in decision.evidence if ev.supports})

            # Immutable published version (uow.create fails if version_id already exists)
            version_doc: Dict[str, Any] = {
                "version_id": version_id,
                "entity_type": decision.entity_type,
                "entity_id": decision.entity_id,
                "version_number": next_ver_num,
                "lifecycle_status": decision.target_status.value,
                "source_version_ids": sv_ids,
                "review_hash": decision.review_hash,
                "decision_id": dec_id,
                "reviewer_id": reviewer_id,
                "verified_fields": verified_fields,
                "snapshot": head,
                "created_at": now,
                "is_synthetic": bool(head.get("is_synthetic", False)),
            }
            if decision.entity_type == "scheme":
                version_doc["scheme_id"] = decision.entity_id
                version_doc["scheme_version_id"] = version_id
            else:
                version_doc["service_id"] = decision.entity_id
                version_doc["service_version_id"] = version_id

            uow.create(ver_col, version_id, version_doc)
            uow.create(
                "review_decisions",
                dec_id,
                {
                    "decision_id": dec_id,
                    "entity_type": decision.entity_type,
                    "entity_id": decision.entity_id,
                    "outcome": ReviewOutcome.APPROVE.value,
                    "target_status": decision.target_status.value,
                    "reviewer_id": reviewer_id,
                    "review_hash": decision.review_hash,
                    "evidence": [ev.model_dump(mode="json") for ev in decision.evidence],
                    "recorded_at": now,
                },
            )

            updated_head = dict(head)
            updated_head.update(
                {
                    "lifecycle_status": decision.target_status.value,
                    "active_version_id": version_id,
                    "active_version_number": next_ver_num,
                    "decision_id": dec_id,
                    "review_hash": decision.review_hash,
                    "verified_fields": verified_fields,
                    "last_reviewed_at": now,
                    "published_at": now,
                    "visible_until": expiry,
                }
            )
            uow.set(head_col, decision.entity_id, updated_head)
            uow.create(
                "audit_logs",
                f"audit_pub_{version_id}",
                {
                    "event_type": "entity_published",
                    "entity_type": decision.entity_type,
                    "entity_id": decision.entity_id,
                    "version_id": version_id,
                    "reviewer_id": reviewer_id,
                    "target_status": decision.target_status.value,
                    "recorded_at": now,
                },
            )
            return PublishResult(
                entity_type=decision.entity_type,
                entity_id=decision.entity_id,
                version_id=version_id,
                version_number=next_ver_num,
                lifecycle_status=decision.target_status,
            )

        return self._repo.run_unit_of_work(_txn)

    def transition_lifecycle(
        self,
        *,
        entity_type: EntityType,
        entity_id: str,
        target_status: LifecycleStatus,
        ctx: AccessContext,
        reason: str,
    ) -> LifecycleStatus:
        """Transition lifecycle state (e.g. STALE or ARCHIVED) with audit trail."""
        _require_editorial_role(ctx)
        head_col = "schemes" if entity_type == "scheme" else "services"
        now = datetime.now(timezone.utc)

        def _txn(uow: CatalogueUnitOfWork) -> LifecycleStatus:
            head = uow.get(head_col, entity_id)
            if head is None:
                raise PublicationConflictError(f"{entity_type} '{entity_id}' not found.")
            current = LifecycleStatus(head.get("lifecycle_status", "DRAFT"))
            if target_status not in ALLOWED_TRANSITIONS.get(current, set()):
                raise PublicationConflictError(
                    f"Invalid lifecycle transition: {current.value} -> {target_status.value}."
                )
            uow.update(head_col, entity_id, {"lifecycle_status": target_status.value})
            uow.create(
                "audit_logs",
                f"audit_tr_{entity_id}_{int(now.timestamp() * 1000)}",
                {
                    "event_type": "lifecycle_transition",
                    "entity_type": entity_type,
                    "entity_id": entity_id,
                    "from_status": current.value,
                    "to_status": target_status.value,
                    "reason": reason,
                    "actor_role": ctx.actor_role,
                    "recorded_at": now,
                },
            )
            return target_status

        return self._repo.run_unit_of_work(_txn)

    def check_freshness(
        self,
        ctx: AccessContext,
        *,
        dry_run: bool = False,
        now: Optional[datetime] = None,
    ) -> FreshnessReport:
        """Scan published schemes & services and flag expired/unapproved sources as STALE."""
        _require_editorial_role(ctx)
        check_time = as_utc(now) if now else datetime.now(timezone.utc)
        report = FreshnessReport(dry_run=dry_run)

        for col, id_field in (("schemes", "scheme_id"), ("services", "service_id")):
            published = self._repo.scan(
                col,
                ctx,
                filters=[
                    (
                        "lifecycle_status",
                        "in",
                        [
                            LifecycleStatus.REVIEWED_DISCOVERY.value,
                            LifecycleStatus.WORKFLOW_READY.value,
                        ],
                    )
                ],
            )
            if not published:
                continue

            all_sv_ids = sorted(
                {sv_id for rec in published for sv_id in (rec.get("source_version_ids") or [])}
            )
            sv_map = (
                self._repo.get_docs("source_versions", all_sv_ids, ctx)
                if all_sv_ids
                else {}
            )
            all_src_ids = sorted({sv["source_id"] for sv in sv_map.values() if "source_id" in sv})
            src_map = (
                self._repo.get_docs("sources", all_src_ids, ctx)
                if all_src_ids
                else {}
            )

            stale_ids: List[str] = []
            for rec in published:
                report.checked += 1
                entity_id = str(rec.get(id_field) or rec.get("id"))
                findings: List[Finding] = []

                vis = rec.get("visible_until")
                if isinstance(vis, datetime) and as_utc(vis) <= check_time:
                    findings.append(
                        Finding(code="VISIBLE_EXPIRED", message="Review window expired.")
                    )

                for sv_id in rec.get("source_version_ids") or []:
                    sv = sv_map.get(sv_id)
                    if sv is None:
                        findings.append(
                            Finding(
                                code="MISSING_SOURCE_VERSION",
                                message=f"SourceVersion '{sv_id}' missing.",
                            )
                        )
                        continue
                    eff_until = sv.get("effective_until")
                    if isinstance(eff_until, datetime) and as_utc(eff_until) <= check_time:
                        findings.append(
                            Finding(
                                code="SOURCE_EXPIRED",
                                message=f"SourceVersion '{sv_id}' expired.",
                            )
                        )
                    src = src_map.get(sv.get("source_id", ""))
                    if src is None or src.get("verification_status") != SourceVerificationStatus.APPROVED.value:
                        findings.append(
                            Finding(
                                code="SOURCE_UNAPPROVED",
                                message=f"Source '{sv.get('source_id')}' is not APPROVED.",
                            )
                        )

                if findings:
                    report.marked_stale.append(entity_id)
                    report.findings[entity_id] = findings
                    stale_ids.append(entity_id)
                else:
                    report.current += 1

            if stale_ids and not dry_run:
                def _mark_stale(uow: CatalogueUnitOfWork, ids: List[str] = stale_ids, target_col: str = col) -> None:
                    for eid in ids:
                        uow.update(target_col, eid, {"lifecycle_status": LifecycleStatus.STALE.value})
                        uow.create(
                            "audit_logs",
                            f"audit_stale_{eid}_{int(check_time.timestamp() * 1000)}",
                            {
                                "event_type": "freshness_marked_stale",
                                "collection": target_col,
                                "entity_id": eid,
                                "recorded_at": check_time,
                            },
                        )

                self._repo.run_unit_of_work(_mark_stale)

        return report
