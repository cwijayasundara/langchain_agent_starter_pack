"""Graph tools module."""

from langchain_core.tools import BaseTool

from app.graphs.tools.calculator import calculator_tool
from app.graphs.tools.search import search_tool
from app.graphs.tools.rag import rag_search_tool
from app.core.config import get_settings


def get_tools() -> list[BaseTool]:
    """Get all available tools for the agent."""
    settings = get_settings()

    tools = [calculator_tool, search_tool]

    # Add RAG tool if configured
    if settings.search_engine_id:
        tools.append(rag_search_tool)

    return tools


__all__ = [
    "calculator_tool",
    "search_tool",
    "rag_search_tool",
    "get_tools",
]
