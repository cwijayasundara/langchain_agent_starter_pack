"""Checkpointing module for LangGraph state persistence.

This module provides checkpointers for maintaining agent state:

- **PostgreSQL**: Persistent checkpointing for production
- **Memory**: In-memory checkpointing for development/testing

Example usage:
    from shared.harness.checkpointing import (
        get_postgres_checkpointer,
        get_memory_checkpointer,
        get_checkpointer,
    )

    # Get PostgreSQL checkpointer
    checkpointer = await get_postgres_checkpointer(
        "postgresql://user:pass@localhost/db"
    )

    # Or get memory checkpointer
    checkpointer = get_memory_checkpointer()

    # Or use factory based on backend type
    checkpointer = await get_checkpointer(
        backend="postgres",
        database_url="postgresql://user:pass@localhost/db"
    )

    # Use with LangGraph
    graph = workflow.compile(checkpointer=checkpointer)
"""

from typing import Literal

from shared.harness.checkpointing.postgres import (
    get_postgres_checkpointer,
    PostgresCheckpointerManager,
)
from shared.harness.checkpointing.memory import (
    get_memory_checkpointer,
    MemoryCheckpointerManager,
)


async def get_checkpointer(
    backend: Literal["postgres", "memory"] = "memory",
    database_url: str | None = None,
):
    """Factory function to get a checkpointer based on backend type.

    Args:
        backend: Type of checkpointer ("postgres" or "memory")
        database_url: PostgreSQL connection string (required for postgres)

    Returns:
        Checkpointer instance or None if setup fails

    Raises:
        ValueError: If postgres backend is requested without database_url
    """
    if backend == "postgres":
        if not database_url:
            raise ValueError("database_url is required for postgres checkpointer")
        return await get_postgres_checkpointer(database_url)
    else:
        return get_memory_checkpointer()


__all__ = [
    "get_postgres_checkpointer",
    "PostgresCheckpointerManager",
    "get_memory_checkpointer",
    "MemoryCheckpointerManager",
    "get_checkpointer",
]
