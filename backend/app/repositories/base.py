"""Abstract repository interface for document persistence."""

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.repositories.boundary import AccessContext

QueryFilter = Tuple[str, str, Any]  # (field_path, op_string, value)


class RepositoryInterface(ABC):
    """Contract for bounded, access-controlled document repositories."""

    @abstractmethod
    def get_doc(
        self,
        collection: str,
        doc_id: str,
        ctx: AccessContext,
    ) -> Optional[Dict[str, Any]]:
        """Fetch a single document if permitted by AccessContext."""

    @abstractmethod
    def set_doc(
        self,
        collection: str,
        doc_id: str,
        data: Dict[str, Any],
        ctx: AccessContext,
        *,
        merge: bool = False,
    ) -> None:
        """Create or overwrite a document if permitted by AccessContext."""

    @abstractmethod
    def delete_doc(
        self,
        collection: str,
        doc_id: str,
        ctx: AccessContext,
    ) -> None:
        """Delete a document if permitted by AccessContext."""

    @abstractmethod
    def query_docs(
        self,
        collection: str,
        ctx: AccessContext,
        *,
        filters: Optional[List[QueryFilter]] = None,
        limit: int = 50,
    ) -> List[Dict[str, Any]]:
        """Query documents within the caller's authorized boundary."""

    @abstractmethod
    def run_transaction(self, fn: Callable[[Any], Any]) -> Any:
        """Execute a callable inside a Firestore transaction."""
