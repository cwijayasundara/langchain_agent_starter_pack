"""Services module."""

from app.services.llm import get_llm, LLMProvider
from app.services.memory import conversation_memory, save_exchange, get_or_create_conversation
from app.services.callbacks import LoggingCallbackHandler, StreamingCallbackHandler, MetricsCallbackHandler
from app.services.output_parsers import (
    get_structured_output,
    get_json_output,
    create_extraction_chain,
    get_structured_with_schema,
    AnalysisResult,
    ActionPlan,
    EntityExtraction,
)

__all__ = [
    # LLM
    "get_llm",
    "LLMProvider",
    # Memory
    "conversation_memory",
    "save_exchange",
    "get_or_create_conversation",
    # Callbacks
    "LoggingCallbackHandler",
    "StreamingCallbackHandler",
    "MetricsCallbackHandler",
    # Output Parsers
    "get_structured_output",
    "get_json_output",
    "create_extraction_chain",
    "get_structured_with_schema",
    "AnalysisResult",
    "ActionPlan",
    "EntityExtraction",
]
