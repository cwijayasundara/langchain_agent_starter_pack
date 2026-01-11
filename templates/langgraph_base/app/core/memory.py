"""Long-term memory using LangGraph Store."""

from typing import Any
from datetime import datetime

from app.core.logging import get_logger

logger = get_logger(__name__)


class MemoryStore:
    """Simple in-memory store for long-term memory.

    For production, replace with LangGraph's PostgresStore or
    another persistent store implementation.

    Stores memories per user/namespace with automatic timestamping.
    """

    def __init__(self):
        self._store: dict[str, dict[str, Any]] = {}

    def _get_namespace_key(self, namespace: tuple[str, ...]) -> str:
        """Convert namespace tuple to string key."""
        return "/".join(namespace)

    async def put(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
    ) -> None:
        """Store a memory.

        Args:
            namespace: Hierarchical namespace (e.g., ("user", "123", "memories"))
            key: Memory key
            value: Memory content
        """
        ns_key = self._get_namespace_key(namespace)
        if ns_key not in self._store:
            self._store[ns_key] = {}

        self._store[ns_key][key] = {
            "value": value,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        logger.debug("memory_stored", namespace=ns_key, key=key)

    async def get(
        self,
        namespace: tuple[str, ...],
        key: str,
    ) -> dict[str, Any] | None:
        """Retrieve a memory.

        Args:
            namespace: Hierarchical namespace
            key: Memory key

        Returns:
            Memory content or None
        """
        ns_key = self._get_namespace_key(namespace)
        ns_store = self._store.get(ns_key, {})
        item = ns_store.get(key)
        return item["value"] if item else None

    async def search(
        self,
        namespace: tuple[str, ...],
        filter_dict: dict[str, Any] | None = None,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """Search memories in a namespace.

        Args:
            namespace: Hierarchical namespace
            filter_dict: Optional filter criteria
            limit: Maximum results

        Returns:
            List of matching memories
        """
        ns_key = self._get_namespace_key(namespace)
        ns_store = self._store.get(ns_key, {})

        results = []
        for key, item in ns_store.items():
            if filter_dict:
                # Simple filter matching
                match = all(
                    item["value"].get(k) == v
                    for k, v in filter_dict.items()
                )
                if not match:
                    continue

            results.append({
                "key": key,
                **item,
            })

            if len(results) >= limit:
                break

        return results

    async def delete(
        self,
        namespace: tuple[str, ...],
        key: str,
    ) -> bool:
        """Delete a memory.

        Args:
            namespace: Hierarchical namespace
            key: Memory key

        Returns:
            True if deleted, False if not found
        """
        ns_key = self._get_namespace_key(namespace)
        ns_store = self._store.get(ns_key, {})

        if key in ns_store:
            del ns_store[key]
            logger.debug("memory_deleted", namespace=ns_key, key=key)
            return True
        return False

    async def list_namespaces(
        self,
        prefix: tuple[str, ...] | None = None,
    ) -> list[tuple[str, ...]]:
        """List all namespaces, optionally filtered by prefix.

        Args:
            prefix: Optional namespace prefix to filter by

        Returns:
            List of namespace tuples
        """
        namespaces = []
        prefix_str = self._get_namespace_key(prefix) if prefix else ""

        for ns_key in self._store.keys():
            if not prefix_str or ns_key.startswith(prefix_str):
                namespaces.append(tuple(ns_key.split("/")))

        return namespaces


# Global memory store instance
memory_store = MemoryStore()


# Utility functions for common patterns
async def remember_user_preference(
    user_id: str,
    preference_key: str,
    preference_value: Any,
) -> None:
    """Store a user preference."""
    await memory_store.put(
        namespace=("users", user_id, "preferences"),
        key=preference_key,
        value={"value": preference_value},
    )


async def get_user_preference(
    user_id: str,
    preference_key: str,
) -> Any | None:
    """Get a user preference."""
    result = await memory_store.get(
        namespace=("users", user_id, "preferences"),
        key=preference_key,
    )
    return result.get("value") if result else None


async def remember_fact(
    user_id: str,
    fact_key: str,
    fact_content: str,
    source: str | None = None,
) -> None:
    """Store a learned fact about the user."""
    await memory_store.put(
        namespace=("users", user_id, "facts"),
        key=fact_key,
        value={
            "content": fact_content,
            "source": source,
        },
    )


async def get_user_facts(
    user_id: str,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Get learned facts about a user."""
    return await memory_store.search(
        namespace=("users", user_id, "facts"),
        limit=limit,
    )
