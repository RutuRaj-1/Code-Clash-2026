"""Bounded LRU + TTL cache strictly for public catalogue collections."""

import copy
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from app.repositories.boundary import CATALOGUE_COLLECTIONS

# "/" cannot occur in a Firestore document ID, so query keys never collide with documents.
_QUERY_PREFIX = "query/"


@dataclass
class CacheStats:
    """Telemetry counters for bounded public catalogue caching."""

    hits: int = 0
    misses: int = 0
    evictions: int = 0
    invalidations: int = 0


class BoundedCatalogueCache:
    """Thread-safe bounded LRU+TTL cache that refuses private citizen data."""

    def __init__(self, max_entries: int = 512, ttl_seconds: int = 60) -> None:
        self._max_entries = max(1, max_entries)
        self._ttl_seconds = max(0, ttl_seconds)
        self._lock = threading.Lock()
        self._entries: OrderedDict[Tuple[str, str], Tuple[float, Dict[str, Any]]] = (
            OrderedDict()
        )
        self.stats = CacheStats()

    @staticmethod
    def _assert_public_collection(collection: str) -> None:
        if collection not in CATALOGUE_COLLECTIONS:
            raise ValueError(
                f"Refusing to cache non-catalogue collection '{collection}'."
            )

    def get(self, collection: str, doc_id: str) -> Optional[Dict[str, Any]]:
        """Return a deep copy of a cached public catalogue document, or None."""
        self._assert_public_collection(collection)
        if self._ttl_seconds == 0:
            self.stats.misses += 1
            return None

        key = (collection, doc_id)
        now = time.monotonic()
        with self._lock:
            item = self._entries.get(key)
            if item is None:
                self.stats.misses += 1
                return None

            expires_at, payload = item
            if now >= expires_at:
                del self._entries[key]
                self.stats.misses += 1
                return None

            self._entries.move_to_end(key)
            self.stats.hits += 1
            return copy.deepcopy(payload)

    def set(self, collection: str, doc_id: str, payload: Dict[str, Any]) -> None:
        """Store a deep copy of a public catalogue document."""
        self._assert_public_collection(collection)
        if self._ttl_seconds == 0:
            return

        key = (collection, doc_id)
        expires_at = time.monotonic() + self._ttl_seconds
        with self._lock:
            if key in self._entries:
                self._entries.move_to_end(key)
            self._entries[key] = (expires_at, copy.deepcopy(payload))
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)
                self.stats.evictions += 1

    def invalidate(self, collection: str, doc_id: str) -> None:
        """Remove a specific public catalogue document from cache."""
        self._assert_public_collection(collection)
        with self._lock:
            if (collection, doc_id) in self._entries:
                del self._entries[(collection, doc_id)]
                self.stats.invalidations += 1

    def get_query(self, collection: str, query_key: str) -> Optional[Dict[str, Any]]:
        """Return a cached public query result (document IDs and cursor only)."""
        return self.get(collection, f"{_QUERY_PREFIX}{query_key}")

    def set_query(
        self, collection: str, query_key: str, payload: Dict[str, Any]
    ) -> None:
        """Cache a public query result within the same LRU/TTL bound."""
        self.set(collection, f"{_QUERY_PREFIX}{query_key}", payload)

    def invalidate_queries(self, collection: str) -> None:
        """Drop every cached query result for a collection after it changes."""
        self._assert_public_collection(collection)
        with self._lock:
            stale = [
                key
                for key in self._entries
                if key[0] == collection and key[1].startswith(_QUERY_PREFIX)
            ]
            for key in stale:
                del self._entries[key]
            self.stats.invalidations += len(stale)

    def clear(self) -> None:
        """Flush all cached entries."""
        with self._lock:
            self._entries.clear()
