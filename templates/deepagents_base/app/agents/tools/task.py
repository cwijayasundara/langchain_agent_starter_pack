"""Task management tools for agents."""

from typing import Annotated

from langchain_core.tools import tool

from app.agents.middleware.todo_list import TodoListMiddleware, TaskStatus


def get_task_tools(todo: TodoListMiddleware) -> list:
    """Get task management tools bound to a todo list middleware."""

    @tool
    def add_task(
        content: Annotated[str, "Description of the task to add"],
        priority: Annotated[int, "Task priority (higher = more important)"] = 0,
    ) -> str:
        """Add a new task to the todo list."""
        task = todo.add_task(content=content, priority=priority)
        return f"Added task: [{task.id}] {task.content}"

    @tool
    def add_subtask(
        parent_id: Annotated[str, "ID of the parent task"],
        content: Annotated[str, "Description of the subtask"],
    ) -> str:
        """Add a subtask under an existing task."""
        parent = todo.get_task(parent_id)
        if not parent:
            return f"Error: Parent task not found: {parent_id}"

        task = todo.add_task(content=content, parent_id=parent_id)
        return f"Added subtask: [{task.id}] {task.content} under [{parent_id}]"

    @tool
    def start_task(
        task_id: Annotated[str, "ID of the task to start"],
    ) -> str:
        """Mark a task as in progress."""
        if todo.update_status(task_id, TaskStatus.IN_PROGRESS):
            return f"Started task: {task_id}"
        return f"Error: Task not found: {task_id}"

    @tool
    def complete_task(
        task_id: Annotated[str, "ID of the task to complete"],
    ) -> str:
        """Mark a task as completed."""
        if todo.update_status(task_id, TaskStatus.COMPLETED):
            return f"Completed task: {task_id}"
        return f"Error: Task not found: {task_id}"

    @tool
    def block_task(
        task_id: Annotated[str, "ID of the task that is blocked"],
    ) -> str:
        """Mark a task as blocked."""
        if todo.update_status(task_id, TaskStatus.BLOCKED):
            return f"Marked task as blocked: {task_id}"
        return f"Error: Task not found: {task_id}"

    @tool
    def list_tasks() -> str:
        """Get the current todo list in markdown format."""
        if not todo.tasks:
            return "No tasks in the todo list."
        return todo.to_markdown()

    @tool
    def get_next_task() -> str:
        """Get the next pending task to work on (highest priority)."""
        pending = todo.get_pending_tasks()
        if not pending:
            return "No pending tasks."

        task = pending[0]
        return f"Next task: [{task.id}] {task.content} (priority: {task.priority})"

    @tool
    def get_progress() -> str:
        """Get progress summary of all tasks."""
        all_tasks = []

        def collect(tasks):
            for t in tasks:
                all_tasks.append(t)
                collect(t.subtasks)

        collect(todo.tasks)

        if not all_tasks:
            return "No tasks to track."

        completed = sum(1 for t in all_tasks if t.status == TaskStatus.COMPLETED)
        in_progress = sum(1 for t in all_tasks if t.status == TaskStatus.IN_PROGRESS)
        pending = sum(1 for t in all_tasks if t.status == TaskStatus.PENDING)
        blocked = sum(1 for t in all_tasks if t.status == TaskStatus.BLOCKED)
        total = len(all_tasks)

        return (
            f"Progress: {completed}/{total} completed ({completed/total*100:.0f}%)\n"
            f"  - Completed: {completed}\n"
            f"  - In Progress: {in_progress}\n"
            f"  - Pending: {pending}\n"
            f"  - Blocked: {blocked}"
        )

    return [
        add_task,
        add_subtask,
        start_task,
        complete_task,
        block_task,
        list_tasks,
        get_next_task,
        get_progress,
    ]
