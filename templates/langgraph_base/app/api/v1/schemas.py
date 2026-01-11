"""API schemas for LangGraph agent."""

from typing import Any, Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A chat message."""
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    """Chat request body."""
    message: str = Field(..., min_length=1, max_length=10000)
    history: list[ChatMessage] = Field(default=[])
    thread_id: str | None = Field(default=None, description="Thread ID for persistence")
    provider: Literal["vertexai", "anthropic", "openai"] | None = None
    model: str | None = None


class IntermediateStep(BaseModel):
    """Intermediate step in agent reasoning."""
    tool: str
    input: Any
    output: str


class ChatResponse(BaseModel):
    """Chat response."""
    output: str
    thread_id: str
    intermediate_steps: list[IntermediateStep] = []


class StreamEvent(BaseModel):
    """Streaming event."""
    type: Literal["token", "tool_start", "tool_end", "done", "error"]
    content: str | None = None
    tool: str | None = None
    thread_id: str | None = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: Literal["healthy", "unhealthy"]
    version: str
    environment: str
