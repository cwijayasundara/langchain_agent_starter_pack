"""Todo list planning middleware."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskStatus(str, Enum):
    """Task status enumeration."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"


@dataclass
class Task:
    """A task in the todo list.

    Attributes:
        id: Unique task identifier
        content: Task description
        status: Current status
        priority: Priority level (higher = more important)
        subtasks: Nested subtasks
        metadata: Additional task metadata
    """

    id: str
    content: str
    status: TaskStatus = TaskStatus.PENDING
    priority: int = 0
    subtasks: list["Task"] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Serialize task to dictionary."""
        return {
            "id": self.id,
            "content": self.content,
            "status": self.status.value,
            "priority": self.priority,
            "subtasks": [t.to_dict() for t in self.subtasks],
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Deserialize task from dictionary."""
        return cls(
            id=data["id"],
            content=data["content"],
            status=TaskStatus(data["status"]),
            priority=data.get("priority", 0),
            subtasks=[cls.from_dict(t) for t in data.get("subtasks", [])],
            metadata=data.get("metadata", {}),
        )


class TodoListMiddleware:
    """Middleware for managing task planning and tracking.

    This middleware allows agents to:
    - Break down complex tasks into subtasks
    - Track progress on tasks
    - Prioritize work
    - Provide visibility into what the agent is doing

    Example:
        todo = TodoListMiddleware()
        task = todo.add_task("Implement user authentication", priority=10)
        subtask = todo.add_task("Set up database schema", parent_id=task.id)
        todo.update_status(task.id, TaskStatus.IN_PROGRESS)
    """

    def __init__(self):
        """Initialize todo list middleware."""
        self.tasks: list[Task] = []
        self._task_counter = 0

    def _generate_id(self) -> str:
        """Generate unique task ID."""
        self._task_counter += 1
        return f"task-{self._task_counter}"

    def add_task(
        self,
        content: str,
        priority: int = 0,
        parent_id: str | None = None,
    ) -> Task:
        """Add a new task.

        Args:
            content: Task description
            priority: Task priority (higher = more important)
            parent_id: Parent task ID for subtasks

        Returns:
            Created task
        """
        task = Task(
            id=self._generate_id(),
            content=content,
            priority=priority,
        )

        if parent_id:
            parent = self.get_task(parent_id)
            if parent:
                parent.subtasks.append(task)
        else:
            self.tasks.append(task)

        return task

    def get_task(self, task_id: str) -> Task | None:
        """Get task by ID.

        Args:
            task_id: Task ID to find

        Returns:
            Task if found, None otherwise
        """

        def search(tasks: list[Task]) -> Task | None:
            for task in tasks:
                if task.id == task_id:
                    return task
                found = search(task.subtasks)
                if found:
                    return found
            return None

        return search(self.tasks)

    def update_status(self, task_id: str, status: TaskStatus) -> bool:
        """Update task status.

        Args:
            task_id: Task ID to update
            status: New status

        Returns:
            True if task was found and updated
        """
        task = self.get_task(task_id)
        if task:
            task.status = status
            return True
        return False

    def get_pending_tasks(self) -> list[Task]:
        """Get all pending tasks, sorted by priority.

        Returns:
            List of pending tasks (highest priority first)
        """

        def collect(tasks: list[Task]) -> list[Task]:
            result = []
            for task in tasks:
                if task.status == TaskStatus.PENDING:
                    result.append(task)
                result.extend(collect(task.subtasks))
            return result

        return sorted(collect(self.tasks), key=lambda t: -t.priority)

    def get_in_progress_tasks(self) -> list[Task]:
        """Get tasks currently in progress.

        Returns:
            List of in-progress tasks
        """

        def collect(tasks: list[Task]) -> list[Task]:
            result = []
            for task in tasks:
                if task.status == TaskStatus.IN_PROGRESS:
                    result.append(task)
                result.extend(collect(task.subtasks))
            return result

        return collect(self.tasks)

    def to_markdown(self) -> str:
        """Convert todo list to markdown format.

        Returns:
            Markdown representation of todo list
        """
        lines = ["## Todo List\n"]

        def render(tasks: list[Task], indent: int = 0) -> list[str]:
            result = []
            for task in tasks:
                prefix = "  " * indent
                status_icon = {
                    TaskStatus.PENDING: "[ ]",
                    TaskStatus.IN_PROGRESS: "[~]",
                    TaskStatus.COMPLETED: "[x]",
                    TaskStatus.BLOCKED: "[!]",
                }[task.status]
                result.append(f"{prefix}- {status_icon} {task.content}")
                result.extend(render(task.subtasks, indent + 1))
            return result

        lines.extend(render(self.tasks))
        return "\n".join(lines)

    def get_context_injection(self) -> str:
        """Get context to inject into agent prompts.

        Returns:
            Context string summarizing current task state
        """
        pending = self.get_pending_tasks()
        in_progress = self.get_in_progress_tasks()

        context_parts = []

        if in_progress:
            context_parts.append("Currently working on:")
            for task in in_progress:
                context_parts.append(f"  - {task.content}")

        if pending:
            context_parts.append(f"\nRemaining tasks ({len(pending)}):")
            for task in pending[:5]:  # Show top 5
                context_parts.append(f"  - {task.content}")
            if len(pending) > 5:
                context_parts.append(f"  ... and {len(pending) - 5} more")

        return "\n".join(context_parts) if context_parts else ""

    def clear(self) -> None:
        """Clear all tasks."""
        self.tasks.clear()
        self._task_counter = 0

    def to_dict(self) -> dict:
        """Serialize to dict.

        Returns:
            Dictionary representation for persistence
        """
        return {
            "tasks": [t.to_dict() for t in self.tasks],
            "counter": self._task_counter,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "TodoListMiddleware":
        """Deserialize from dict.

        Args:
            data: Dictionary from to_dict()

        Returns:
            Restored TodoListMiddleware instance
        """
        instance = cls()
        instance.tasks = [Task.from_dict(t) for t in data.get("tasks", [])]
        instance._task_counter = data.get("counter", 0)
        return instance
