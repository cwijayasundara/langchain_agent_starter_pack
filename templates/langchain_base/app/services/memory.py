"""Memory service for conversation persistence."""

from typing import Any
from datetime import datetime
import json

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage

from app.core.logging import get_logger

logger = get_logger(__name__)


class ConversationMemory:
    """In-memory conversation storage.

    For production, replace with Redis or database-backed storage.
    """

    def __init__(self):
        self._conversations: dict[str, list[dict]] = {}
        self._metadata: dict[str, dict] = {}

    def get_history(self, conversation_id: str) -> list[BaseMessage]:
        """Get conversation history as LangChain messages."""
        messages = self._conversations.get(conversation_id, [])
        result = []
        for msg in messages:
            if msg["role"] == "user":
                result.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                result.append(AIMessage(content=msg["content"]))
            elif msg["role"] == "system":
                result.append(SystemMessage(content=msg["content"]))
        return result

    def add_message(
        self,
        conversation_id: str,
        role: str,
        content: str,
        metadata: dict | None = None,
    ) -> None:
        """Add a message to conversation history."""
        if conversation_id not in self._conversations:
            self._conversations[conversation_id] = []
            self._metadata[conversation_id] = {
                "created_at": datetime.utcnow().isoformat(),
                "message_count": 0,
            }

        self._conversations[conversation_id].append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
        })
        self._metadata[conversation_id]["message_count"] += 1
        self._metadata[conversation_id]["updated_at"] = datetime.utcnow().isoformat()

    def add_exchange(
        self,
        conversation_id: str,
        user_message: str,
        assistant_message: str,
    ) -> None:
        """Add a user-assistant exchange."""
        self.add_message(conversation_id, "user", user_message)
        self.add_message(conversation_id, "assistant", assistant_message)

    def get_recent_messages(
        self,
        conversation_id: str,
        limit: int = 10,
    ) -> list[dict]:
        """Get recent messages from conversation."""
        messages = self._conversations.get(conversation_id, [])
        return messages[-limit:]

    def clear_conversation(self, conversation_id: str) -> bool:
        """Clear a conversation's history."""
        if conversation_id in self._conversations:
            del self._conversations[conversation_id]
            del self._metadata[conversation_id]
            return True
        return False

    def get_conversation_info(self, conversation_id: str) -> dict | None:
        """Get metadata about a conversation."""
        return self._metadata.get(conversation_id)

    def list_conversations(self, limit: int = 50) -> list[dict]:
        """List all conversations with metadata."""
        result = []
        for conv_id, meta in list(self._metadata.items())[:limit]:
            result.append({
                "id": conv_id,
                **meta,
            })
        return result

    def summarize_if_needed(
        self,
        conversation_id: str,
        max_messages: int = 20,
    ) -> bool:
        """Check if conversation needs summarization.

        Returns True if summarization is recommended.
        """
        messages = self._conversations.get(conversation_id, [])
        return len(messages) > max_messages


# Global memory instance
conversation_memory = ConversationMemory()


# Utility functions
def get_or_create_conversation(conversation_id: str) -> list[BaseMessage]:
    """Get conversation history, creating if needed."""
    return conversation_memory.get_history(conversation_id)


def save_exchange(
    conversation_id: str,
    user_message: str,
    assistant_message: str,
) -> None:
    """Save a conversation exchange."""
    conversation_memory.add_exchange(conversation_id, user_message, assistant_message)
