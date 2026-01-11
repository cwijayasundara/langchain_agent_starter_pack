"""API schemas for DeepAgents."""

from typing import Any, Literal
from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    """Request to execute a task."""
    message: str = Field(..., min_length=1, max_length=50000)
    task_id: str | None = Field(default=None, description="Optional task ID for tracking")
    provider: Literal["vertexai", "anthropic", "openai"] | None = None
    model: str | None = None
    max_steps: int = Field(default=50, ge=1, le=200)


class TaskResponse(BaseModel):
    """Response from task execution."""
    output: str
    task_id: str
    steps_taken: int
    todo_list: str


class StreamEvent(BaseModel):
    """Streaming event."""
    type: Literal["token", "tool_start", "tool_end", "progress", "done", "error"]
    content: str | None = None
    tool: str | None = None
    output: str | None = None
    task_id: str | None = None


class TodoItem(BaseModel):
    """A todo item."""
    id: str
    content: str
    status: Literal["pending", "in_progress", "completed", "blocked"]
    priority: int = 0


class TodoListResponse(BaseModel):
    """Todo list response."""
    task_id: str
    items: list[TodoItem]
    markdown: str


class FileRequest(BaseModel):
    """Request for file operations."""
    path: str
    content: str | None = None


class FileResponse(BaseModel):
    """Response from file operations."""
    success: bool
    path: str
    content: str | None = None
    error: str | None = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: Literal["healthy", "unhealthy"]
    version: str
    environment: str
    storage_backend: str
