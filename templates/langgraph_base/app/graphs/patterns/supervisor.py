"""Supervisor pattern graph implementation.

The supervisor pattern uses a central coordinator that routes tasks
to specialized worker agents based on the task requirements.

Example:
    workers = [
        WorkerAgent("research", "Researches topics", research_fn),
        WorkerAgent("analyze", "Analyzes data", analyze_fn),
    ]
    graph = create_supervisor_graph(workers, llm)
    result = await graph.ainvoke({"messages": [HumanMessage("Research AI trends")]})
"""

from typing import Annotated, Literal, Sequence, TypedDict, Callable, Any
from dataclasses import dataclass

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.language_models import BaseChatModel

import structlog

logger = structlog.get_logger(__name__)


class SupervisorState(TypedDict):
    """State for the supervisor pattern.

    Attributes:
        messages: Conversation history
        next_worker: The worker to route to (or None to end)
        task_results: Results from worker executions
        iteration: Current iteration count
    """
    messages: Annotated[Sequence[BaseMessage], add_messages]
    next_worker: str | None
    task_results: dict[str, Any]
    iteration: int


@dataclass
class WorkerAgent:
    """A worker agent that can be called by the supervisor.

    Attributes:
        name: Unique identifier for the worker
        description: What this worker does (used for routing)
        execute: Async function that processes tasks
    """
    name: str
    description: str
    execute: Callable[[dict], Any]

    def to_tool_spec(self) -> dict:
        """Convert worker to tool specification for routing."""
        return {
            "name": self.name,
            "description": self.description,
        }


def create_supervisor_graph(
    workers: list[WorkerAgent],
    supervisor_llm: BaseChatModel,
    max_iterations: int = 10,
) -> StateGraph:
    """Create a supervisor pattern graph.

    Args:
        workers: List of worker agents
        supervisor_llm: LLM for the supervisor to use for routing
        max_iterations: Maximum routing iterations

    Returns:
        Compiled StateGraph
    """
    worker_map = {w.name: w for w in workers}
    worker_names = list(worker_map.keys())

    # Build supervisor system prompt
    worker_descriptions = "\n".join(
        f"- {w.name}: {w.description}" for w in workers
    )

    supervisor_prompt = f"""You are a supervisor coordinating a team of specialized workers.

Available workers:
{worker_descriptions}

Based on the user's request, decide which worker to delegate to.
If the task is complete, respond with "DONE".
If you need a specific worker, respond with their name exactly.

Your response must be exactly one of: {', '.join(worker_names)}, or DONE"""

    def supervisor_node(state: SupervisorState) -> dict:
        """Supervisor decides which worker to call next."""
        messages = list(state["messages"])

        # Add supervisor system message
        system_msg = SystemMessage(content=supervisor_prompt)

        # Call LLM for routing decision
        response = supervisor_llm.invoke([system_msg] + messages)
        decision = response.content.strip().upper()

        logger.info("supervisor_decision", decision=decision, iteration=state.get("iteration", 0))

        # Parse decision
        if "DONE" in decision:
            return {
                "next_worker": None,
                "iteration": state.get("iteration", 0) + 1,
            }

        # Find matching worker
        for worker_name in worker_names:
            if worker_name.upper() in decision:
                return {
                    "next_worker": worker_name,
                    "iteration": state.get("iteration", 0) + 1,
                }

        # Default to first worker if unclear
        return {
            "next_worker": worker_names[0] if worker_names else None,
            "iteration": state.get("iteration", 0) + 1,
        }

    def create_worker_node(worker: WorkerAgent):
        """Create a node function for a worker."""
        async def worker_node(state: SupervisorState) -> dict:
            messages = state["messages"]
            task_results = state.get("task_results", {})

            # Get the latest user message as the task
            task = ""
            for msg in reversed(messages):
                if isinstance(msg, HumanMessage):
                    task = msg.content
                    break

            logger.info("worker_executing", worker=worker.name, task=task[:100])

            # Execute worker
            try:
                result = await worker.execute({"task": task, "context": task_results})
                result_str = str(result) if not isinstance(result, str) else result

                # Update results
                task_results[worker.name] = result_str

                return {
                    "messages": [AIMessage(content=f"[{worker.name}] {result_str}")],
                    "task_results": task_results,
                }
            except Exception as e:
                logger.error("worker_failed", worker=worker.name, error=str(e))
                return {
                    "messages": [AIMessage(content=f"[{worker.name}] Error: {str(e)}")],
                    "task_results": task_results,
                }

        return worker_node

    def route_to_worker(state: SupervisorState) -> str:
        """Route to the selected worker or end."""
        next_worker = state.get("next_worker")
        iteration = state.get("iteration", 0)

        # Check iteration limit
        if iteration >= max_iterations:
            return "end"

        if next_worker and next_worker in worker_map:
            return next_worker

        return "end"

    # Build the graph
    workflow = StateGraph(SupervisorState)

    # Add supervisor node
    workflow.add_node("supervisor", supervisor_node)

    # Add worker nodes
    for worker in workers:
        workflow.add_node(worker.name, create_worker_node(worker))

    # Set entry point
    workflow.set_entry_point("supervisor")

    # Add conditional routing from supervisor
    routing_map = {w.name: w.name for w in workers}
    routing_map["end"] = END
    workflow.add_conditional_edges("supervisor", route_to_worker, routing_map)

    # All workers return to supervisor
    for worker in workers:
        workflow.add_edge(worker.name, "supervisor")

    return workflow.compile()


# Example usage
async def example_research_worker(task: dict) -> str:
    """Example research worker implementation."""
    return f"Researched: {task.get('task', 'unknown topic')}"


async def example_analysis_worker(task: dict) -> str:
    """Example analysis worker implementation."""
    return f"Analyzed: {task.get('task', 'unknown data')}"


def create_example_supervisor_graph(llm: BaseChatModel) -> StateGraph:
    """Create an example supervisor graph with demo workers."""
    workers = [
        WorkerAgent(
            name="research",
            description="Researches topics, gathers information from knowledge bases",
            execute=example_research_worker,
        ),
        WorkerAgent(
            name="analysis",
            description="Analyzes data, identifies patterns and insights",
            execute=example_analysis_worker,
        ),
    ]
    return create_supervisor_graph(workers, llm)
