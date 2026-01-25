"""State definitions for LangGraph agents.

This module defines state schemas for different agent patterns:
- AgentState: Single ReAct agent
- MultiAgentState: Multi-agent coordination
- SupervisorState: Supervisor pattern with workers
- ParallelState: Parallel swarm pattern

Import pattern-specific states from app.graphs.patterns for full implementations.
"""

from typing import Annotated, Sequence, Any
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


class SupervisorState(TypedDict):
    """State for the supervisor pattern.

    The supervisor routes tasks to specialized workers
    and coordinates their execution.
    """

    # Conversation history
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # Next worker to route to (None = end)
    next_worker: str | None

    # Results from worker executions
    task_results: dict[str, Any]

    # Current routing iteration
    iteration: int


class ParallelState(TypedDict):
    """State for parallel swarm pattern.

    Multiple analyzers run concurrently and results are aggregated.
    """

    # Conversation history
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # Input data to analyze
    input_data: str

    # Results from each analyzer
    results: dict[str, Any]

    # Combined analysis result
    aggregated_result: str | None

    # Current execution phase
    phase: str


class HumanInLoopState(TypedDict):
    """State for human-in-the-loop pattern.

    Execution pauses at approval gates for human review.
    """

    # Conversation history
    messages: Annotated[Sequence[BaseMessage], add_messages]

    # Action pending approval
    pending_action: dict | None

    # Approval status
    approval_status: str | None  # pending, approved, rejected

    # Execution result
    result: str | None
