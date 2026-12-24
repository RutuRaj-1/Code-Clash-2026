"""Firestore-backed repository with boundary checks and public catalogue caching."""

from typing import Any, Callable, Dict, List, Optional, Sequence, TypeVar

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.config import Settings, get_settings
from app.domain.visibility import (
    PUBLISHED_STATUSES,
    is_publicly_visible,
    to_public_view,
)
from app.repositories.base import QueryFilter, RepositoryInterface
from app.repositories.boundary import (
    AUDIT_COLLECTIONS,
    CATALOGUE_COLLECTIONS,
    CITIZEN_COLLECTIONS,
    CITIZEN_READABLE_CATALOGUE,
    SERVICE_MANAGED_COLLECTIONS,
    AccessContext,
    AccessDeniedError,
)
from app.repositories.cache import BoundedCatalogueCache
from app.repositories.firebase_client import get_firestore_client
from app.repositories.unit_of_work import CatalogueUnitOfWork

T = TypeVar("T")


class FirestoreRepository(RepositoryInterface):
    """Repository enforcing AccessContext boundaries and public-only caching."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        cache: Optional[BoundedCatalogueCache] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._cache = cache or BoundedCatalogueCache(
            max_entries=self._settings.catalogue_cache_max_entries,
            ttl_seconds=self._settings.catalogue_cache_ttl_seconds,
        )

    @property
    def cache(self) -> BoundedCatalogueCache:
        return self._cache

    @property
    def settings(self) -> Settings:
        return self._settings

    def _client(self) -> Any:
        return get_firestore_client(self._settings)

    @staticmethod
    def _for_caller(
        collection: str, data: Optional[Dict[str, Any]], ctx: AccessContext
    ) -> Optional[Dict[str, Any]]:
        """Hide non-public catalogue records from citizens on every read path."""
        if (
            data is None
            or ctx.actor_role != "citizen"
            or collection not in CITIZEN_READABLE_CATALOGUE
        ):
            return data
        return to_public_view(data) if is_publicly_visible(data) else None

    @staticmethod
    def _assert_raw_write_allowed(
        collection: str,
        existing: Optional[Dict[str, Any]],
        payload: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Published state may only change through CataloguePublicationService."""
        if collection in CITIZEN_READABLE_CATALOGUE:
            for record in (existing, payload):
                if record and record.get("lifecycle_status", "DRAFT") != "DRAFT":
                    raise AccessDeniedError(
                        f"Direct writes to non-DRAFT '{collection}' records are "
                        "forbidden; use the publication service."
                    )

    def get_doc(
        self,
        collection: str,
        doc_id: str,
        ctx: AccessContext,
    ) -> Optional[Dict[str, Any]]:
        ctx.authorize(collection, "read", document_id=doc_id)

        if collection in CATALOGUE_COLLECTIONS:
            cached = self._cache.get(collection, doc_id)
            if cached is not None:
                return self._for_caller(collection, cached, ctx)

        snap = self._client().collection(collection).document(doc_id).get()
        if not snap.exists:
            return None

        data = snap.to_dict() or {}
        data.setdefault("id", snap.id)

        # Re-verify citizen ownership against persisted document fields
        if collection in CITIZEN_COLLECTIONS:
            ctx.authorize(collection, "read", document_data=data, document_id=doc_id)
        elif collection in CATALOGUE_COLLECTIONS:
            self._cache.set(collection, doc_id, data)

        return self._for_caller(collection, data, ctx)

    def get_docs(
        self,
        collection: str,
        doc_ids: Sequence[str],
        ctx: AccessContext,
    ) -> Dict[str, Dict[str, Any]]:
        """Fetch many catalogue/governance documents, reading only cache misses."""
        ctx.authorize(collection, "read")
        if collection in CITIZEN_COLLECTIONS:
            raise AccessDeniedError("Batched reads are not available for citizen data.")

        cacheable = collection in CATALOGUE_COLLECTIONS
        found: Dict[str, Dict[str, Any]] = {}
        missing: List[str] = []
        for doc_id in dict.fromkeys(doc_ids):
            cached = self._cache.get(collection, doc_id) if cacheable else None
            if cached is None:
                missing.append(doc_id)
            else:
                found[doc_id] = cached

        if missing:
            client = self._client()
            refs = [client.collection(collection).document(d) for d in missing]
            for snap in client.get_all(refs):
                if not snap.exists:
                    continue
                data = snap.to_dict() or {}
                data.setdefault("id", snap.id)
                found[snap.id] = data
                if cacheable:
                    self._cache.set(collection, snap.id, data)

        visible = {
            doc_id: self._for_caller(collection, found[doc_id], ctx)
            for doc_id in doc_ids
            if doc_id in found
        }
        return {doc_id: data for doc_id, data in visible.items() if data is not None}

    def set_doc(
        self,
        collection: str,
        doc_id: str,
        data: Dict[str, Any],
        ctx: AccessContext,
        *,
        merge: bool = False,
    ) -> None:
        payload = dict(data)
        ctx.authorize(collection, "write", document_data=payload, document_id=doc_id)
        self._assert_not_service_managed(collection)

        ref = self._client().collection(collection).document(doc_id)
        if collection in AUDIT_COLLECTIONS:
            ref.create(payload)  # append-only: an existing event is never overwritten
        elif collection in CITIZEN_READABLE_CATALOGUE:

            def _guarded_set(tx: Any) -> None:
                existing = ref.get(transaction=tx).to_dict()
                self._assert_raw_write_allowed(collection, existing, payload)
                tx.set(ref, payload, merge=merge)

            self.run_transaction(_guarded_set)
        else:
            ref.set(payload, merge=merge)

        self._invalidate(collection, doc_id)

    def delete_doc(
        self,
        collection: str,
        doc_id: str,
        ctx: AccessContext,
    ) -> None:
        ctx.authorize(collection, "delete", document_id=doc_id)

        if collection in CITIZEN_COLLECTIONS and ctx.actor_role == "citizen":
            existing = self.get_doc(collection, doc_id, ctx)
            if existing is None:
                return

        self._assert_not_service_managed(collection)
        ref = self._client().collection(collection).document(doc_id)
        if collection in CITIZEN_READABLE_CATALOGUE:

            def _guarded_delete(tx: Any) -> None:
                existing = ref.get(transaction=tx).to_dict()
                self._assert_raw_write_allowed(collection, existing)
                tx.delete(ref)

            self.run_transaction(_guarded_delete)
        else:
            ref.delete()

        self._invalidate(collection, doc_id)

    @staticmethod
    def _assert_not_service_managed(collection: str) -> None:
        if collection in SERVICE_MANAGED_COLLECTIONS:
            raise AccessDeniedError(
                f"'{collection}' can only be changed by the publication service."
            )

    def _invalidate(self, collection: str, doc_id: str) -> None:
        if collection in CATALOGUE_COLLECTIONS:
            self._cache.invalidate(collection, doc_id)
            self._cache.invalidate_queries(collection)

    def query_docs(
        self,
        collection: str,
        ctx: AccessContext,
        *,
        filters: Optional[List[QueryFilter]] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        ctx.authorize(collection, "query")
        active_filters: List[QueryFilter] = list(filters or [])

        if collection in CITIZEN_COLLECTIONS and ctx.actor_role == "citizen":
            # Enforce session scoping on every citizen collection query.
            if collection == "sessions":
                active_filters = [
                    f for f in active_filters if f[0] != "session_id"
                ]
                active_filters.append(("session_id", "==", ctx.session_id))
            else:
                active_filters = [
                    f for f in active_filters if f[0] != "session_id"
                ]
                active_filters.append(("session_id", "==", ctx.session_id))

        if ctx.actor_role == "citizen" and collection in CITIZEN_READABLE_CATALOGUE:
            active_filters.append(("is_synthetic", "==", False))
            active_filters.append(("lifecycle_status", "in", list(PUBLISHED_STATUSES)))

        query: Any = self._client().collection(collection)
        for field_path, op_string, value in active_filters:
            query = query.where(filter=FieldFilter(field_path, op_string, value))

        docs = query.limit(max(1, min(limit, 500))).stream()
        results: List[Dict[str, Any]] = []
        for snap in docs:
            item = snap.to_dict() or {}
            item.setdefault("id", snap.id)
            visible = self._for_caller(collection, item, ctx)
            if visible is not None:
                results.append(visible)
        return results

    def scan(
        self,
        collection: str,
        ctx: AccessContext,
        *,
        filters: Optional[List[QueryFilter]] = None,
        fields: Optional[List[str]] = None,
        limit: int = 200,
        after_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Read one document-ID-ordered page for editorial and catalogue services."""
        ctx.authorize(collection, "query")
        if ctx.actor_role == "citizen" or collection in CITIZEN_COLLECTIONS:
            raise AccessDeniedError("scan() is restricted to catalogue services.")

        root = self._client().collection(collection)
        query: Any = root
        for field_path, op_string, value in filters or []:
            query = query.where(filter=FieldFilter(field_path, op_string, value))
        query = query.order_by("__name__")
        if after_id:
            query = query.start_after({"__name__": root.document(after_id)})
        if fields:
            query = query.select(fields)
        return [
            {**(snap.to_dict() or {}), "id": snap.id}
            for snap in query.limit(max(1, min(limit, 500))).stream()
        ]

    def run_unit_of_work(self, fn: Callable[[CatalogueUnitOfWork], T]) -> T:
        """Run a governed mutation atomically, then invalidate the public cache."""
        client = self._client()
        attempts: List[CatalogueUnitOfWork] = []

        def _attempt(tx: Any) -> T:
            uow = CatalogueUnitOfWork(client, tx)
            attempts.append(uow)
            return fn(uow)

        result = self.run_transaction(_attempt)
        for collection, doc_id in attempts[-1].touched:
            self._invalidate(collection, doc_id)
        return result

    def run_transaction(self, fn: Callable[[Any], Any]) -> Any:
        client = self._client()
        transaction = client.transaction()

        @firestore.transactional
        def _wrapped(tx: Any) -> Any:
            return fn(tx)

        return _wrapped(transaction)
