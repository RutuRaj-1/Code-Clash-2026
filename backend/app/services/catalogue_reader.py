"""Citizen-facing public catalogue reader and editorial coverage statistics."""

from collections import Counter
from typing import Any, Dict, List, Optional

from app.domain.taxonomy import SECTORS, TARGET_DISTINCT_SERVICES, TARGET_TOTAL_SCHEMES
from app.domain.visibility import is_publicly_visible, to_public_view
from app.repositories.base import QueryFilter
from app.repositories.boundary import AccessContext
from app.repositories.firestore_repo import FirestoreRepository


class PublicCatalogueService:
    """Fail-closed citizen retrieval + editorial statistics over Firestore."""

    def __init__(self, repo: FirestoreRepository) -> None:
        self._repo = repo

    def list_published_schemes(
        self,
        ctx: AccessContext,
        *,
        sector: Optional[str] = None,
        state_code: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Return only non-synthetic, reviewed, unexpired schemes for citizens."""
        filters: List[QueryFilter] = []
        if sector:
            filters.append(("sector", "==", sector))
        if state_code:
            filters.append(("jurisdiction.state_code", "==", state_code))

        rows = self._repo.query_docs("schemes", ctx, filters=filters, limit=limit)
        return [
            to_public_view(row)
            for row in rows
            if is_publicly_visible(row, allow_synthetic=False)
        ]

    def list_published_services(
        self,
        ctx: AccessContext,
        *,
        service_category: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Return only non-synthetic, reviewed, unexpired services for citizens."""
        filters: List[QueryFilter] = []
        if service_category:
            filters.append(("service_category", "==", service_category))

        rows = self._repo.query_docs("services", ctx, filters=filters, limit=limit)
        return [
            to_public_view(row)
            for row in rows
            if is_publicly_visible(row, allow_synthetic=False)
        ]

    def get_published_scheme(
        self, scheme_id: str, ctx: AccessContext
    ) -> Optional[Dict[str, Any]]:
        """Fetch a single published scheme via bounded public cache."""
        row = self._repo.get_doc("schemes", scheme_id, ctx)
        if row is None or not is_publicly_visible(row, allow_synthetic=False):
            return None
        return to_public_view(row)

    def get_published_service(
        self, service_id: str, ctx: AccessContext
    ) -> Optional[Dict[str, Any]]:
        """Fetch a single published service via bounded public cache."""
        row = self._repo.get_doc("services", service_id, ctx)
        if row is None or not is_publicly_visible(row, allow_synthetic=False):
            return None
        return to_public_view(row)

    def get_catalogue_stats(self, ctx: AccessContext) -> Dict[str, Any]:
        """Compute sector-wise scheme counts and 100-service coverage from Firestore."""
        schemes = self._repo.scan(
            "schemes",
            ctx,
            fields=["sector", "lifecycle_status", "is_synthetic"],
            limit=500,
        )
        services = self._repo.scan(
            "services",
            ctx,
            fields=["service_category", "lifecycle_status", "is_synthetic"],
            limit=500,
        )

        sector_stats: Dict[str, Dict[str, int]] = {}
        for sector in SECTORS:
            items = [s for s in schemes if s.get("sector") == sector.id]
            by_status = Counter(str(s.get("lifecycle_status", "DRAFT")) for s in items)
            sector_stats[sector.id] = {
                "total": len(items),
                "target": sector.target_scheme_count,
                "draft": by_status.get("DRAFT", 0),
                "reviewed_discovery": by_status.get("REVIEWED_DISCOVERY", 0),
                "workflow_ready": by_status.get("WORKFLOW_READY", 0),
                "stale": by_status.get("STALE", 0),
                "archived": by_status.get("ARCHIVED", 0),
                "synthetic": sum(1 for s in items if s.get("is_synthetic") is True),
            }

        svc_status = Counter(str(s.get("lifecycle_status", "DRAFT")) for s in services)
        return {
            "total_schemes": len(schemes),
            "target_schemes": TARGET_TOTAL_SCHEMES,
            "total_services": len(services),
            "target_services": TARGET_DISTINCT_SERVICES,
            "services_by_status": dict(svc_status),
            "synthetic_services": sum(
                1 for s in services if s.get("is_synthetic") is True
            ),
            "sectors": sector_stats,
        }
