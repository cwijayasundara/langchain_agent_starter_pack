"""Harness middleware components.

This module provides middleware for agent operations:

- **FilesystemMiddleware**: File operations wrapper around storage backends
- **TodoListMiddleware**: Task planning and progress tracking
- **SummarizationMiddleware**: Context compression for long-running agents

These middleware components help manage agent state, context, and
file operations in a consistent way across different agent frameworks.

Example usage:
    from shared.harness.middleware import (
        FilesystemMiddleware,
        TodoListMiddleware,
        SummarizationMiddleware,
    )
    from shared.harness.backends import FilesystemBackend

    # Set up filesystem middleware
    backend = FilesystemBackend(base_path="./workspace")
    fs = FilesystemMiddleware(backend=backend)

    # Set up task tracking
    todo = TodoListMiddleware()
    task = todo.add_task("Implement feature X", priority=10)
    todo.update_status(task.id, TaskStatus.IN_PROGRESS)

    # Set up context summarization
    summarizer = SummarizationMiddleware(
        max_tokens=128000,
        threshold_ratio=0.85,
    )
"""

from shared.harness.middleware.filesystem_middleware import FilesystemMiddleware
from shared.harness.middleware.todo_list import (
    TodoListMiddleware,
    Task,
    TaskStatus,
)
from shared.harness.middleware.summarization import SummarizationMiddleware

__all__ = [
    "FilesystemMiddleware",
    "TodoListMiddleware",
    "Task",
    "TaskStatus",
    "SummarizationMiddleware",
]
