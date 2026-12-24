"""Transactional unit of work for governed catalogue mutations."""

from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

from google.cloud.firestore_v1.base_query import FieldFilter

from app.repositories.base import QueryFilter

DocKey = Tuple[str, str]  # (collection, document_id)

# Self-imposed bound keeping one atomic commit well inside Firestore's request limits.
MAX_TRANSACTION_WRITES = 450


class TransactionTooLargeError(ValueError):
    """Raised when a mutation cannot fit in one atomic transaction."""


class CatalogueUnitOfWork:
    """Batched reads followed by buffered writes inside one Firestore transaction.

    Instances live for a single transaction attempt; Firestore may retry the attempt.
    """

    def __init__(self, client: Any, transaction: Any) -> None:
        self._client = client
        self._tx = transaction
        self.write_count = 0
        self.touched: Set[DocKey] = set()

    def _ref(self, key: DocKey) -> Any:
        return self._client.collection(key[0]).document(key[1])

    def get_many(self, keys: Iterable[DocKey]) -> Dict[DocKey, Dict[str, Any]]:
        """Read documents in one round trip; missing documents are absent."""
        refs = [self._ref(key) for key in dict.fromkeys(keys)]
        if not refs:
            return {}
        return {
            (snap.reference.parent.id, snap.id): snap.to_dict() or {}
            for snap in self._client.get_all(refs, transaction=self._tx)
            if snap.exists
        }

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        return self.get_many([(collection, doc_id)]).get((collection, doc_id))

    def query(
        self,
        collection: str,
        filters: List[QueryFilter],
        *,
        fields: Optional[List[str]] = None,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        query: Any = self._client.collection(collection)
        for path, op, value in filters:
            query = query.where(filter=FieldFilter(path, op, value))
        if fields:
            query = query.select(fields)
        return [
            {**(snap.to_dict() or {}), "id": snap.id}
            for snap in query.limit(limit).stream(transaction=self._tx)
        ]

    def _record_write(self, key: DocKey) -> None:
        self.write_count += 1
        if self.write_count > MAX_TRANSACTION_WRITES:
            raise TransactionTooLargeError(
                f"More than {MAX_TRANSACTION_WRITES} writes in one transaction; "
                "split the batch (for example, by sector)."
            )
        self.touched.add(key)

    def create(self, collection: str, doc_id: str, data: Dict[str, Any]) -> None:
        """Write a document that must not already exist (immutable records)."""
        self._record_write((collection, doc_id))
        self._tx.create(self._ref((collection, doc_id)), data)

    def set(self, collection: str, doc_id: str, data: Dict[str, Any]) -> None:
        self._record_write((collection, doc_id))
        self._tx.set(self._ref((collection, doc_id)), data)

    def update(self, collection: str, doc_id: str, data: Dict[str, Any]) -> None:
        self._record_write((collection, doc_id))
        self._tx.update(self._ref((collection, doc_id)), data)
