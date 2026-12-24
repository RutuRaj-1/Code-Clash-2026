"""Firestore-backed repository with boundary checks and public catalogue caching."""

from typing import Any, Callable, Dict, List, Optional

from firebase_admin import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from app.config import Settings, get_settings
from app.repositories.base import QueryFilter, RepositoryInterface
from app.repositories.boundary import (
    CATALOGUE_COLLECTIONS,
    CITIZEN_COLLECTIONS,
    AccessContext,
)
from app.repositories.cache import BoundedCatalogueCache
from app.repositories.firebase_client import get_firestore_client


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

    def _client(self) -> Any:
        return get_firestore_client(self._settings)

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
                return cached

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

        return data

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

        self._client().collection(collection).document(doc_id).set(payload, merge=merge)

        if collection in CATALOGUE_COLLECTIONS:
            self._cache.invalidate(collection, doc_id)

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

        self._client().collection(collection).document(doc_id).delete()

        if collection in CATALOGUE_COLLECTIONS:
            self._cache.invalidate(collection, doc_id)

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

        query: Any = self._client().collection(collection)
        for field_path, op_string, value in active_filters:
            query = query.where(filter=FieldFilter(field_path, op_string, value))

        docs = query.limit(max(1, min(limit, 500))).stream()
        results: List[Dict[str, Any]] = []
        for snap in docs:
            item = snap.to_dict() or {}
            item.setdefault("id", snap.id)
            results.append(item)
        return results

    def run_transaction(self, fn: Callable[[Any], Any]) -> Any:
        client = self._client()
        transaction = client.transaction()

        @firestore.transactional
        def _wrapped(tx: Any) -> Any:
            return fn(tx)

        return _wrapped(transaction)
