"""LangGraph graphs package.

This package provides graph implementations for different agent patterns:

Single Agent:
- react_graph: ReAct reasoning loop with tool calling
- human_in_loop: Human oversight with interrupt points

Multi-Agent Patterns (in patterns/):
- supervisor: Central coordinator with specialized workers
- parallel_swarm: Concurrent execution with result aggregation

Example:
    from app.graphs.react_graph import create_react_graph
    from app.graphs.patterns import create_supervisor_graph

    # Single agent
    graph = create_react_graph(llm, tools)

    # Multi-agent
    graph = create_supervisor_graph(workers, supervisor_llm)
"""

from app.graphs.state import (
    AgentState,
    MultiAgentState,
    SupervisorState,
    ParallelState,
    HumanInLoopState,
)

__all__ = [
    "AgentState",
    "MultiAgentState",
    "SupervisorState",
    "ParallelState",
    "HumanInLoopState",
]
