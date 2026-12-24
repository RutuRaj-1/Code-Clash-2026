"""Storage boundary definitions and fail-closed access control."""

from dataclasses import dataclass
from typing import Any, Dict, FrozenSet, Literal, Optional

ActorRole = Literal["citizen", "reviewer", "admin", "system"]
AccessAction = Literal["read", "write", "delete", "query"]

# Public reviewed catalogue collections (eligible for bounded read caching)
CATALOGUE_COLLECTIONS: FrozenSet[str] = frozenset(
    {
        "schemes",
        "scheme_versions",
        "services",
        "service_versions",
        "sources",
        "source_versions",
        "document_types",
        "document_groups",
        "prerequisite_edges",
        "eligibility_rules",
    }
)

# Citizens may only reach the canonical heads (visibility-filtered by the repository).
# Versions and supporting records reach them solely through PublicCatalogueService.
CITIZEN_READABLE_CATALOGUE: FrozenSet[str] = frozenset({"schemes", "services"})

# Editorial workflow records (never cached, never citizen-readable)
GOVERNANCE_COLLECTIONS: FrozenSet[str] = frozenset(
    {"catalogue_drafts", "catalogue_guards", "review_decisions", "import_batches"}
)

# Mutated only inside CataloguePublicationService transactions, for every role.
SERVICE_MANAGED_COLLECTIONS: FrozenSet[str] = GOVERNANCE_COLLECTIONS | frozenset(
    {"scheme_versions", "service_versions", "sources", "source_versions"}
)

# Private citizen / session-scoped collections (NEVER globally cached)
CITIZEN_COLLECTIONS: FrozenSet[str] = frozenset(
    {
        "sessions",
        "facts",
        "evaluations",
        "document_checks",
        "plans",
        "plan_tasks",
        "status_events",
        "conversation_turns",
    }
)

# Internal audit trail collections
AUDIT_COLLECTIONS: FrozenSet[str] = frozenset({"audit_logs"})

ALL_KNOWN_COLLECTIONS: FrozenSet[str] = (
    CATALOGUE_COLLECTIONS
    | CITIZEN_COLLECTIONS
    | AUDIT_COLLECTIONS
    | GOVERNANCE_COLLECTIONS
)


class AccessDeniedError(PermissionError):
    """Raised when an operation violates storage or session boundaries."""


@dataclass(frozen=True)
class AccessContext:
    """Caller identity and scope enforced on every repository operation."""

    actor_role: ActorRole
    session_id: Optional[str] = None
    user_id: Optional[str] = None

    def require_valid(self) -> None:
        if self.actor_role == "citizen" and not (self.session_id and self.session_id.strip()):
            raise AccessDeniedError(
                "Citizen access requires a non-empty session_id."
            )

    def authorize(
        self,
        collection: str,
        action: AccessAction,
        document_data: Optional[Dict[str, Any]] = None,
        document_id: Optional[str] = None,
    ) -> None:
        """Enforce collection-level and session-level boundaries."""
        if collection not in ALL_KNOWN_COLLECTIONS:
            raise AccessDeniedError(f"Unknown collection boundary: '{collection}'.")

        self.require_valid()

        if collection in GOVERNANCE_COLLECTIONS:
            if self.actor_role in ("reviewer", "admin", "system"):
                return
            raise AccessDeniedError(
                f"Role '{self.actor_role}' cannot access governance collection '{collection}'."
            )

        if collection in CATALOGUE_COLLECTIONS:
            if action in ("read", "query"):
                if (
                    self.actor_role == "citizen"
                    and collection not in CITIZEN_READABLE_CATALOGUE
                ):
                    raise AccessDeniedError(
                        f"'{collection}' is only available to citizens through "
                        "published catalogue versions."
                    )
                return
            if self.actor_role in ("reviewer", "admin", "system"):
                return
            raise AccessDeniedError(
                f"Role '{self.actor_role}' cannot mutate catalogue collection '{collection}'."
            )

        if collection in AUDIT_COLLECTIONS:
            if action == "write" and self.actor_role in ("reviewer", "admin", "system"):
                return
            if action in ("read", "query") and self.actor_role in ("admin", "system"):
                return
            raise AccessDeniedError(
                f"Role '{self.actor_role}' is not permitted to {action} '{collection}'."
            )

        # Private citizen collections
        if self.actor_role in ("admin", "system"):
            return

        if self.actor_role != "citizen":
            raise AccessDeniedError(
                f"Role '{self.actor_role}' cannot access citizen collection '{collection}'."
            )

        if action == "query":
            # Queries on citizen collections must always be scoped by caller;
            # repository enforces session_id filter on citizen queries.
            return

        if document_data is not None:
            owner_session = str(document_data.get("session_id", "")).strip()
            if collection == "sessions":
                target_session = owner_session or (document_id or "").strip()
            else:
                target_session = owner_session

            if not target_session or target_session != self.session_id:
                raise AccessDeniedError(
                    "Cross-session access to private citizen data is forbidden."
                )
        elif collection == "sessions" and document_id and document_id != self.session_id:
            raise AccessDeniedError(
                "Cross-session access to another citizen session is forbidden."
            )
