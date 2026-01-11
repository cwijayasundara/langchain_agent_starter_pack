"""State definitions for LangGraph agents."""

from typing import Annotated, Sequence
from typing_extensions import TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    """State for the ReAct agent graph."""

    # Messages in the conversation
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # Current step in the agent loop
    step_count: int

    # Whether to continue processing
    should_continue: bool

    # Final output (set when agent is done)
    final_output: str | None


class MultiAgentState(TypedDict):
    """State for multi-agent coordination."""

    # Shared messages
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # Current active agent
    active_agent: str

    # Agent outputs
    agent_outputs: dict[str, str]

    # Task assignment
    task: str | None

    # Whether workflow is complete
    is_complete: bool
