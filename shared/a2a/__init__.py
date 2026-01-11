"""Agent-to-Agent (A2A) Protocol implementation.

This module provides A2A protocol support for building interoperable agents
that can communicate with other A2A-compliant agents.

Reference: https://a2a-protocol.org/latest/specification/
GitHub: https://github.com/a2aproject/A2A
"""

from shared.a2a.types import (
    AgentCard,
    Skill,
    Message,
    MessagePart,
    Task,
    TaskState,
    SendMessageRequest,
    SendMessageResponse,
)
from shared.a2a.server import (
    A2AServer,
    A2AAgentHandler,
)
from shared.a2a.client import (
    A2AClient,
    discover_agent,
)

__all__ = [
    # Types
    "AgentCard",
    "Skill",
    "Message",
    "MessagePart",
    "Task",
    "TaskState",
    "SendMessageRequest",
    "SendMessageResponse",
    # Server
    "A2AServer",
    "A2AAgentHandler",
    # Client
    "A2AClient",
    "discover_agent",
]
