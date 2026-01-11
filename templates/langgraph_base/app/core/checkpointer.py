"""Checkpointer configuration for state persistence."""

from functools import lru_cache

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


async def get_checkpointer() -> AsyncPostgresSaver | None:
    """
    Get the PostgreSQL checkpointer for state persistence.

    Returns:
        AsyncPostgresSaver instance or None if not configured
    """
    settings = get_settings()

    if not settings.database_url:
        logger.warning("database_not_configured", message="Checkpointing disabled")
        return None

    try:
        checkpointer = AsyncPostgresSaver.from_conn_string(
            settings.database_url.get_secret_value()
        )

        # Set up the checkpointer tables
        await checkpointer.setup()

        logger.info("checkpointer_initialized")
        return checkpointer

    except Exception as e:
        logger.error("checkpointer_init_failed", error=str(e))
        return None


class CheckpointerManager:
    """Manager for checkpointer lifecycle."""

    def __init__(self):
        self._checkpointer: AsyncPostgresSaver | None = None
        self._initialized = False

    async def initialize(self) -> AsyncPostgresSaver | None:
        """Initialize the checkpointer."""
        if not self._initialized:
            self._checkpointer = await get_checkpointer()
            self._initialized = True
        return self._checkpointer

    @property
    def checkpointer(self) -> AsyncPostgresSaver | None:
        """Get the checkpointer instance."""
        return self._checkpointer

    async def close(self):
        """Close the checkpointer connection."""
        if self._checkpointer:
            # Close connection if needed
            self._checkpointer = None
            self._initialized = False


# Global checkpointer manager
checkpointer_manager = CheckpointerManager()
