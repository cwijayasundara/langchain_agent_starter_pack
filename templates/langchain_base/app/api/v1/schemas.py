"""API schemas using Pydantic models."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """A single chat message."""

    role: Literal["user", "assistant", "system"] = Field(
        description="Role of the message sender"
    )
    content: str = Field(description="Message content")


class ChatRequest(BaseModel):
    """Request body for chat endpoint."""

    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User message to send to the agent",
    )
    history: list[ChatMessage] = Field(
        default=[],
        description="Previous conversation history",
    )
    provider: Literal["vertexai", "anthropic", "openai"] | None = Field(
        default=None,
        description="LLM provider to use (default: from config)",
    )
    model: str | None = Field(
        default=None,
        description="Model name override",
    )


class IntermediateStep(BaseModel):
    """An intermediate step in agent reasoning."""

    tool: str = Field(description="Tool that was called")
    input: Any = Field(description="Input to the tool")
    output: str = Field(description="Output from the tool")


class ChatResponse(BaseModel):
    """Response from chat endpoint."""

    output: str = Field(description="Agent's response")
    intermediate_steps: list[IntermediateStep] = Field(
        default=[],
        description="Intermediate reasoning steps",
    )


class HealthResponse(BaseModel):
    """Health check response."""

    status: Literal["healthy", "unhealthy"] = Field(description="Health status")
    version: str = Field(description="Application version")
    environment: str = Field(description="Current environment")


class ErrorResponse(BaseModel):
    """Error response."""

    error: str = Field(description="Error type")
    message: str = Field(description="Error message")
    request_id: str | None = Field(default=None, description="Request ID for debugging")


class StreamingEvent(BaseModel):
    """A streaming event from the agent."""

    type: Literal["token", "tool_start", "tool_end", "done", "error"] = Field(
        description="Type of streaming event"
    )
    content: str | None = Field(default=None, description="Token content (for type=token)")
    tool: str | None = Field(default=None, description="Tool name (for tool events)")
    input: str | None = Field(default=None, description="Tool input (for tool_start)")
    output: str | None = Field(default=None, description="Tool output or final response")


class StreamRequest(BaseModel):
    """Request body for streaming chat endpoint."""

    message: str = Field(
        ...,
        min_length=1,
        max_length=10000,
        description="User message to send to the agent",
    )
    history: list[ChatMessage] = Field(
        default=[],
        description="Previous conversation history",
    )
    provider: Literal["vertexai", "anthropic", "openai"] | None = Field(
        default=None,
        description="LLM provider to use (default: from config)",
    )
    model: str | None = Field(
        default=None,
        description="Model name override",
    )
    conversation_id: str | None = Field(
        default=None,
        description="Conversation ID for memory persistence",
    )
