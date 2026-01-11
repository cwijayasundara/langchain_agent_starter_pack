"""A2A Protocol type definitions.

This module defines the core types used in the A2A protocol for
agent-to-agent communication.

Reference: https://a2a-protocol.org/latest/specification/
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
import json
import uuid


class TaskState(str, Enum):
    """Task lifecycle states."""

    SUBMITTED = "submitted"
    WORKING = "working"
    INPUT_REQUIRED = "input_required"
    AUTH_REQUIRED = "auth_required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class MessageRole(str, Enum):
    """Message sender role."""

    USER = "user"
    AGENT = "agent"


@dataclass
class MessagePart:
    """Smallest unit of content in a message.

    Attributes:
        type: Part type (text, file, data)
        text: Text content (for type=text)
        file_uri: File URI (for type=file)
        mime_type: MIME type (for file or data)
        data: Structured data (for type=data)
    """

    type: str = "text"
    text: str | None = None
    file_uri: str | None = None
    mime_type: str | None = None
    data: dict | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        result = {"type": self.type}
        if self.text is not None:
            result["text"] = self.text
        if self.file_uri is not None:
            result["fileUri"] = self.file_uri
        if self.mime_type is not None:
            result["mimeType"] = self.mime_type
        if self.data is not None:
            result["data"] = self.data
        return result

    @classmethod
    def from_dict(cls, data: dict) -> "MessagePart":
        """Create from dictionary."""
        return cls(
            type=data.get("type", "text"),
            text=data.get("text"),
            file_uri=data.get("fileUri"),
            mime_type=data.get("mimeType"),
            data=data.get("data"),
        )

    @classmethod
    def text_part(cls, text: str) -> "MessagePart":
        """Create a text part."""
        return cls(type="text", text=text)

    @classmethod
    def file_part(cls, uri: str, mime_type: str) -> "MessagePart":
        """Create a file part."""
        return cls(type="file", file_uri=uri, mime_type=mime_type)

    @classmethod
    def data_part(cls, data: dict, mime_type: str = "application/json") -> "MessagePart":
        """Create a data part."""
        return cls(type="data", data=data, mime_type=mime_type)


@dataclass
class Message:
    """A communication turn between client and agent.

    Attributes:
        role: Message sender role (user or agent)
        parts: Content parts
        message_id: Unique message identifier
        context_id: Optional context reference
        task_id: Optional task reference
        timestamp: Message timestamp
    """

    role: MessageRole
    parts: list[MessagePart]
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    context_id: str | None = None
    task_id: str | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "role": self.role.value,
            "parts": [p.to_dict() for p in self.parts],
            "messageId": self.message_id,
            "contextId": self.context_id,
            "taskId": self.task_id,
            "timestamp": self.timestamp.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        """Create from dictionary."""
        return cls(
            role=MessageRole(data.get("role", "user")),
            parts=[MessagePart.from_dict(p) for p in data.get("parts", [])],
            message_id=data.get("messageId", str(uuid.uuid4())),
            context_id=data.get("contextId"),
            task_id=data.get("taskId"),
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else datetime.utcnow(),
        )

    @classmethod
    def user_message(cls, text: str, **kwargs) -> "Message":
        """Create a user message with text content."""
        return cls(
            role=MessageRole.USER,
            parts=[MessagePart.text_part(text)],
            **kwargs,
        )

    @classmethod
    def agent_message(cls, text: str, **kwargs) -> "Message":
        """Create an agent message with text content."""
        return cls(
            role=MessageRole.AGENT,
            parts=[MessagePart.text_part(text)],
            **kwargs,
        )

    @property
    def text(self) -> str:
        """Get concatenated text from all text parts."""
        return " ".join(p.text for p in self.parts if p.text)


@dataclass
class Task:
    """A task being processed by an agent.

    Attributes:
        task_id: Unique task identifier
        state: Current task state
        messages: Task message history
        artifacts: Task outputs
        created_at: Creation timestamp
        updated_at: Last update timestamp
        metadata: Additional task metadata
    """

    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    state: TaskState = TaskState.SUBMITTED
    messages: list[Message] = field(default_factory=list)
    artifacts: list[dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "taskId": self.task_id,
            "state": self.state.value,
            "messages": [m.to_dict() for m in self.messages],
            "artifacts": self.artifacts,
            "createdAt": self.created_at.isoformat(),
            "updatedAt": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Task":
        """Create from dictionary."""
        return cls(
            task_id=data.get("taskId", str(uuid.uuid4())),
            state=TaskState(data.get("state", "submitted")),
            messages=[Message.from_dict(m) for m in data.get("messages", [])],
            artifacts=data.get("artifacts", []),
            created_at=datetime.fromisoformat(data["createdAt"]) if "createdAt" in data else datetime.utcnow(),
            updated_at=datetime.fromisoformat(data["updatedAt"]) if "updatedAt" in data else datetime.utcnow(),
            metadata=data.get("metadata", {}),
        )

    def add_message(self, message: Message) -> None:
        """Add a message to the task."""
        message.task_id = self.task_id
        self.messages.append(message)
        self.updated_at = datetime.utcnow()

    def add_artifact(self, artifact: dict) -> None:
        """Add an artifact to the task."""
        self.artifacts.append(artifact)
        self.updated_at = datetime.utcnow()

    def update_state(self, state: TaskState) -> None:
        """Update the task state."""
        self.state = state
        self.updated_at = datetime.utcnow()

    @property
    def is_terminal(self) -> bool:
        """Check if task is in a terminal state."""
        return self.state in (
            TaskState.COMPLETED,
            TaskState.FAILED,
            TaskState.CANCELLED,
            TaskState.REJECTED,
        )


@dataclass
class Skill:
    """A discrete functionality offered by an agent.

    Attributes:
        id: Unique skill identifier
        name: Human-readable name
        description: Detailed description
        tags: Categorization tags
        examples: Example prompts
        input_modes: Supported input types
        output_modes: Supported output types
    """

    id: str
    name: str
    description: str
    tags: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)
    input_modes: list[str] = field(default_factory=lambda: ["text"])
    output_modes: list[str] = field(default_factory=lambda: ["text"])

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "tags": self.tags,
            "examples": self.examples,
            "inputModes": self.input_modes,
            "outputModes": self.output_modes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Skill":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            description=data["description"],
            tags=data.get("tags", []),
            examples=data.get("examples", []),
            input_modes=data.get("inputModes", ["text"]),
            output_modes=data.get("outputModes", ["text"]),
        )


@dataclass
class AgentCard:
    """Self-describing manifest for an A2A agent.

    The Agent Card is published by A2A servers to advertise their
    capabilities to potential clients.

    Attributes:
        name: Agent name
        description: Agent description
        version: Agent version
        url: Base URL for the agent
        skills: List of agent skills
        supported_protocols: Supported protocol bindings
        authentication: Supported authentication schemes
        metadata: Additional agent metadata
    """

    name: str
    description: str
    version: str = "1.0.0"
    url: str | None = None
    skills: list[Skill] = field(default_factory=list)
    supported_protocols: list[str] = field(default_factory=lambda: ["json-rpc"])
    authentication: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "url": self.url,
            "skills": [s.to_dict() for s in self.skills],
            "supportedProtocols": self.supported_protocols,
            "authentication": self.authentication,
            "metadata": self.metadata,
        }

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_dict(cls, data: dict) -> "AgentCard":
        """Create from dictionary."""
        return cls(
            name=data["name"],
            description=data["description"],
            version=data.get("version", "1.0.0"),
            url=data.get("url"),
            skills=[Skill.from_dict(s) for s in data.get("skills", [])],
            supported_protocols=data.get("supportedProtocols", ["json-rpc"]),
            authentication=data.get("authentication", []),
            metadata=data.get("metadata", {}),
        )

    @classmethod
    def from_json(cls, json_str: str) -> "AgentCard":
        """Create from JSON string."""
        return cls.from_dict(json.loads(json_str))


@dataclass
class SendMessageRequest:
    """Request to send a message to an agent.

    Attributes:
        message: Message to send
        task_id: Optional existing task ID
        stream: Whether to stream the response
    """

    message: Message
    task_id: str | None = None
    stream: bool = False

    def to_dict(self) -> dict:
        """Convert to JSON-RPC request format."""
        params = {
            "message": self.message.to_dict(),
        }
        if self.task_id:
            params["taskId"] = self.task_id
        if self.stream:
            params["stream"] = self.stream

        return {
            "jsonrpc": "2.0",
            "method": "SendMessage",
            "params": params,
            "id": str(uuid.uuid4()),
        }


@dataclass
class SendMessageResponse:
    """Response from sending a message.

    Attributes:
        task: Task object (for task-based responses)
        message: Direct message response
        error: Error if failed
    """

    task: Task | None = None
    message: Message | None = None
    error: dict | None = None

    @classmethod
    def from_dict(cls, data: dict) -> "SendMessageResponse":
        """Create from JSON-RPC response."""
        if "error" in data:
            return cls(error=data["error"])

        result = data.get("result", {})

        task = None
        message = None

        if "taskId" in result:
            task = Task.from_dict(result)
        elif "messageId" in result or "parts" in result:
            message = Message.from_dict(result)

        return cls(task=task, message=message)

    @property
    def is_error(self) -> bool:
        """Check if response is an error."""
        return self.error is not None

    @property
    def text(self) -> str | None:
        """Get response text."""
        if self.message:
            return self.message.text
        if self.task and self.task.messages:
            # Get last agent message
            for msg in reversed(self.task.messages):
                if msg.role == MessageRole.AGENT:
                    return msg.text
        return None
