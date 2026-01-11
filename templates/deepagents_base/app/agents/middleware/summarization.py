"""Context summarization middleware."""

import tiktoken
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage

from app.core.config import get_settings
from app.services.llm import get_llm


class SummarizationMiddleware:
    """Middleware for managing context size through summarization.

    When context exceeds the threshold, older messages are summarized
    to reduce token count while preserving important information.
    """

    SUMMARIZATION_PROMPT = """Summarize the following conversation history concisely.
Focus on:
1. Key decisions made
2. Important information discovered
3. Tasks completed and their outcomes
4. Current state and context needed going forward

Keep the summary under 2000 tokens while preserving critical details.

Conversation to summarize:
{conversation}

Summary:"""

    def __init__(
        self,
        max_tokens: int | None = None,
        threshold_tokens: int | None = None,
        model: str = "cl100k_base",
    ):
        settings = get_settings()
        self.max_tokens = max_tokens or settings.max_context_tokens
        self.threshold_tokens = threshold_tokens or settings.summarization_threshold
        self._encoding = tiktoken.get_encoding(model)

    def count_tokens(self, text: str) -> int:
        """Count tokens in text."""
        return len(self._encoding.encode(text))

    def count_messages_tokens(self, messages: list[BaseMessage]) -> int:
        """Count tokens in message list."""
        total = 0
        for msg in messages:
            content = msg.content if isinstance(msg.content, str) else str(msg.content)
            total += self.count_tokens(content)
            # Add overhead for message structure
            total += 4  # role, separators, etc.
        return total

    def needs_summarization(self, messages: list[BaseMessage]) -> bool:
        """Check if messages need summarization."""
        return self.count_messages_tokens(messages) > self.threshold_tokens

    async def summarize(
        self,
        messages: list[BaseMessage],
        keep_recent: int = 5,
    ) -> list[BaseMessage]:
        """Summarize older messages to reduce context size.

        Args:
            messages: Full message history
            keep_recent: Number of recent messages to keep unmodified

        Returns:
            Compressed message list with summary
        """
        if not self.needs_summarization(messages):
            return messages

        # Split messages
        system_messages = [m for m in messages if isinstance(m, SystemMessage)]
        non_system = [m for m in messages if not isinstance(m, SystemMessage)]

        if len(non_system) <= keep_recent:
            return messages

        to_summarize = non_system[:-keep_recent]
        to_keep = non_system[-keep_recent:]

        # Format conversation for summarization
        conversation_text = self._format_for_summary(to_summarize)

        # Generate summary
        llm = get_llm(temperature=0.3, max_tokens=2000)
        prompt = self.SUMMARIZATION_PROMPT.format(conversation=conversation_text)

        response = await llm.ainvoke([HumanMessage(content=prompt)])
        summary = response.content if isinstance(response.content, str) else str(response.content)

        # Build new message list
        result = system_messages.copy()
        result.append(SystemMessage(
            content=f"[Previous conversation summary]\n{summary}\n[End of summary]"
        ))
        result.extend(to_keep)

        return result

    def _format_for_summary(self, messages: list[BaseMessage]) -> str:
        """Format messages for summarization prompt."""
        lines = []
        for msg in messages:
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            content = msg.content if isinstance(msg.content, str) else str(msg.content)
            # Truncate very long messages
            if len(content) > 1000:
                content = content[:1000] + "... [truncated]"
            lines.append(f"{role}: {content}")
        return "\n\n".join(lines)

    def should_evict_result(self, result: str) -> bool:
        """Check if a tool result should be evicted to storage.

        Large results (>20k tokens) should be written to file
        and replaced with a reference.
        """
        settings = get_settings()
        return self.count_tokens(result) > settings.large_result_threshold

    def create_eviction_reference(self, path: str, preview: str) -> str:
        """Create a reference for an evicted result."""
        return f"[Result written to {path}]\nPreview: {preview[:500]}..."
