"""In-memory checkpointer for LangGraph state persistence.

Provides non-persistent checkpointing for development and testing.
"""

import structlog

logger = structlog.get_logger(__name__)


def get_memory_checkpointer():
    """Get an in-memory checkpointer for LangGraph.

    This provides non-persistent checkpointing for development,
    testing, and scenarios where persistence is not required.

    Returns:
        MemorySaver instance or None if LangGraph is not installed

    Example:
        from shared.harness.checkpointing import get_memory_checkpointer

        checkpointer = get_memory_checkpointer()
        graph = workflow.compile(checkpointer=checkpointer)
    """
    try:
        from langgraph.checkpoint.memory import MemorySaver

        checkpointer = MemorySaver()
        logger.info("memory_checkpointer_initialized")
        return checkpointer

    except ImportError:
        logger.error(
            "checkpointer_import_failed",
            message="langgraph not installed. Install with: pip install langgraph",
        )
        return None


class MemoryCheckpointerManager:
    """Manager for in-memory checkpointer.

    Provides consistent interface with PostgresCheckpointerManager
    for applications that may use either.

    Example:
        manager = MemoryCheckpointerManager()
        checkpointer = manager.initialize()

        # Use checkpointer...

        manager.close()
    """

    def __init__(self):
        """Initialize memory checkpointer manager."""
        self._checkpointer = None
        self._initialized = False

    def initialize(self):
        """Initialize the checkpointer.

        Returns:
            MemorySaver instance or None
        """
        if not self._initialized:
            self._checkpointer = get_memory_checkpointer()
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

    def close(self):
        """Close the checkpointer (no-op for memory)."""
        self._checkpointer = None
        self._initialized = False
        logger.info("memory_checkpointer_closed")
