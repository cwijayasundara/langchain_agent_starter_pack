"""Custom callback handlers for agent monitoring."""

from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from langchain_core.outputs import LLMResult

from app.core.logging import get_logger

logger = get_logger(__name__)


class LoggingCallbackHandler(BaseCallbackHandler):
    """Callback handler that logs all agent events."""

    def __init__(self, request_id: str | None = None):
        self.request_id = request_id
        self.step_count = 0

    def on_llm_start(
        self,
        serialized: Dict[str, Any],
        prompts: List[str],
        **kwargs: Any,
    ) -> None:
        """Log when LLM starts."""
        logger.info(
            "llm_start",
            request_id=self.request_id,
            model=serialized.get("name", "unknown"),
            prompt_count=len(prompts),
        )

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        """Log when LLM completes."""
        total_tokens = 0
        if response.llm_output:
            usage = response.llm_output.get("token_usage", {})
            total_tokens = usage.get("total_tokens", 0)

        logger.info(
            "llm_end",
            request_id=self.request_id,
            generations=len(response.generations),
            total_tokens=total_tokens,
        )

    def on_llm_error(self, error: Exception, **kwargs: Any) -> None:
        """Log LLM errors."""
        logger.error(
            "llm_error",
            request_id=self.request_id,
            error=str(error),
        )

    def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        **kwargs: Any,
    ) -> None:
        """Log when a tool starts."""
        self.step_count += 1
        logger.info(
            "tool_start",
            request_id=self.request_id,
            tool=serialized.get("name", "unknown"),
            step=self.step_count,
            input_preview=input_str[:100] if input_str else "",
        )

    def on_tool_end(self, output: str, **kwargs: Any) -> None:
        """Log when a tool completes."""
        logger.info(
            "tool_end",
            request_id=self.request_id,
            step=self.step_count,
            output_length=len(output) if output else 0,
        )

    def on_tool_error(self, error: Exception, **kwargs: Any) -> None:
        """Log tool errors."""
        logger.error(
            "tool_error",
            request_id=self.request_id,
            step=self.step_count,
            error=str(error),
        )

    def on_agent_action(self, action: Any, **kwargs: Any) -> None:
        """Log agent actions."""
        logger.debug(
            "agent_action",
            request_id=self.request_id,
            tool=action.tool if hasattr(action, "tool") else "unknown",
        )

    def on_agent_finish(self, finish: Any, **kwargs: Any) -> None:
        """Log when agent finishes."""
        logger.info(
            "agent_finish",
            request_id=self.request_id,
            total_steps=self.step_count,
        )


class StreamingCallbackHandler(BaseCallbackHandler):
    """Callback handler for streaming responses."""

    def __init__(self, queue):
        """Initialize with an async queue for streaming."""
        self.queue = queue
        self.current_tool: str | None = None

    def on_llm_new_token(self, token: str, **kwargs: Any) -> None:
        """Handle new token from LLM."""
        self.queue.put_nowait({
            "type": "token",
            "content": token,
        })

    def on_tool_start(
        self,
        serialized: Dict[str, Any],
        input_str: str,
        **kwargs: Any,
    ) -> None:
        """Handle tool start."""
        self.current_tool = serialized.get("name", "unknown")
        self.queue.put_nowait({
            "type": "tool_start",
            "tool": self.current_tool,
            "input": input_str[:200] if input_str else "",
        })

    def on_tool_end(self, output: str, **kwargs: Any) -> None:
        """Handle tool end."""
        self.queue.put_nowait({
            "type": "tool_end",
            "tool": self.current_tool,
            "output": output[:200] if output else "",
        })
        self.current_tool = None

    def on_agent_finish(self, finish: Any, **kwargs: Any) -> None:
        """Handle agent finish."""
        self.queue.put_nowait({
            "type": "done",
            "output": finish.return_values.get("output", "") if hasattr(finish, "return_values") else "",
        })


class MetricsCallbackHandler(BaseCallbackHandler):
    """Callback handler for collecting metrics."""

    def __init__(self):
        self.llm_calls = 0
        self.tool_calls = 0
        self.total_tokens = 0
        self.errors = 0

    def on_llm_start(self, *args, **kwargs) -> None:
        self.llm_calls += 1

    def on_llm_end(self, response: LLMResult, **kwargs) -> None:
        if response.llm_output:
            usage = response.llm_output.get("token_usage", {})
            self.total_tokens += usage.get("total_tokens", 0)

    def on_tool_start(self, *args, **kwargs) -> None:
        self.tool_calls += 1

    def on_llm_error(self, *args, **kwargs) -> None:
        self.errors += 1

    def on_tool_error(self, *args, **kwargs) -> None:
        self.errors += 1

    def get_metrics(self) -> dict:
        return {
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "total_tokens": self.total_tokens,
            "errors": self.errors,
        }
