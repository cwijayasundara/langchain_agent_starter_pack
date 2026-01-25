"""PostgreSQL checkpointer for LangGraph state persistence."""

import structlog

logger = structlog.get_logger(__name__)


async def get_postgres_checkpointer(database_url: str):
    """Get a PostgreSQL checkpointer for LangGraph state persistence.

    This provides persistent checkpointing for LangGraph agents,
    allowing them to resume conversations and maintain state across
    restarts.

    Args:
        database_url: PostgreSQL connection string
                     (e.g., postgresql://user:pass@localhost/db)

    Returns:
        AsyncPostgresSaver instance or None if setup fails

    Example:
        from shared.harness.checkpointing import get_postgres_checkpointer

        checkpointer = await get_postgres_checkpointer(
            "postgresql://user:pass@localhost/agent_db"
        )

        if checkpointer:
            graph = workflow.compile(checkpointer=checkpointer)
    """
    try:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

        checkpointer = AsyncPostgresSaver.from_conn_string(database_url)

        # Set up the checkpointer tables
        await checkpointer.setup()

        logger.info("postgres_checkpointer_initialized")
        return checkpointer

    except ImportError:
        logger.error(
            "checkpointer_import_failed",
            message="langgraph-checkpoint-postgres not installed. "
            "Install with: pip install langgraph-checkpoint-postgres",
        )
        return None
    except Exception as e:
        logger.error("checkpointer_init_failed", error=str(e))
        return None


class PostgresCheckpointerManager:
    """Manager for PostgreSQL checkpointer lifecycle.

    Provides lazy initialization and cleanup for the checkpointer.

    Example:
        manager = PostgresCheckpointerManager(database_url)
        checkpointer = await manager.initialize()

        # Use checkpointer...

        await manager.close()
    """

    def __init__(self, database_url: str | None = None):
        """Initialize checkpointer manager.

        Args:
            database_url: PostgreSQL connection string
        """
        self.database_url = database_url
        self._checkpointer = None
        self._initialized = False

    async def initialize(self):
        """Initialize the checkpointer.

        Returns:
            AsyncPostgresSaver instance or None
        """
        if not self._initialized and self.database_url:
            self._checkpointer = await get_postgres_checkpointer(self.database_url)
            self._initialized = True
        return self._checkpointer

    @property
    def checkpointer(self):
        """Get the checkpointer instance."""
        return self._checkpointer

    @property
    def is_initialized(self) -> bool:
        """Check if checkpointer is initialized."""
        return self._initialized

    async def close(self):
        """Close the checkpointer connection."""
        if self._checkpointer:
            # Close connection if needed
            self._checkpointer = None
            self._initialized = False
            logger.info("postgres_checkpointer_closed")
