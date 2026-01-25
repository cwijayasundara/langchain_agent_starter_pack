"""Parallel swarm pattern graph implementation.

The parallel swarm pattern executes multiple analyzers concurrently
and aggregates their results. Useful for multi-perspective analysis.

Example:
    analyzers = [
        Analyzer("security", "Security analysis", security_fn),
        Analyzer("performance", "Performance analysis", perf_fn),
    ]
    graph = create_parallel_graph(analyzers)
    result = await graph.ainvoke({"input_data": "code to analyze"})
"""

import asyncio
from typing import Annotated, Sequence, TypedDict, Callable, Any
from dataclasses import dataclass

from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage, AIMessage

import structlog

logger = structlog.get_logger(__name__)


class ParallelState(TypedDict):
    """State for parallel swarm pattern.

    Attributes:
        messages: Conversation history
        input_data: Data to analyze
        results: Results from each analyzer
        aggregated_result: Combined analysis result
        phase: Current execution phase
    """
    messages: Annotated[Sequence[BaseMessage], add_messages]
    input_data: str
    results: dict[str, Any]
    aggregated_result: str | None
    phase: str


@dataclass
class Analyzer:
    """An analyzer that runs in the parallel swarm.

    Attributes:
        name: Unique identifier
        description: What this analyzer does
        analyze: Async function that performs analysis
    """
    name: str
    description: str
    analyze: Callable[[str], Any]


def create_parallel_graph(
    analyzers: list[Analyzer],
    max_concurrent: int = 5,
    timeout: int = 120,
) -> StateGraph:
    """Create a parallel swarm pattern graph.

    Args:
        analyzers: List of analyzers to run in parallel
        max_concurrent: Maximum concurrent analyzers
        timeout: Timeout per analyzer in seconds

    Returns:
        Compiled StateGraph
    """
    analyzer_map = {a.name: a for a in analyzers}

    def prepare_node(state: ParallelState) -> dict:
        """Prepare data for parallel analysis."""
        return {
            "phase": "analyzing",
            "results": {},
        }

    async def parallel_analysis_node(state: ParallelState) -> dict:
        """Run all analyzers in parallel."""
        input_data = state.get("input_data", "")
        semaphore = asyncio.Semaphore(max_concurrent)

        async def run_analyzer(analyzer: Analyzer) -> tuple[str, Any]:
            async with semaphore:
                try:
                    result = await asyncio.wait_for(
                        analyzer.analyze(input_data),
                        timeout=timeout,
                    )
                    logger.info("analyzer_completed", name=analyzer.name)
                    return analyzer.name, {"success": True, "result": result}
                except asyncio.TimeoutError:
                    logger.warning("analyzer_timeout", name=analyzer.name)
                    return analyzer.name, {"success": False, "error": "Timeout"}
                except Exception as e:
                    logger.error("analyzer_failed", name=analyzer.name, error=str(e))
                    return analyzer.name, {"success": False, "error": str(e)}

        # Run all analyzers in parallel
        tasks = [run_analyzer(a) for a in analyzers]
        results_list = await asyncio.gather(*tasks)

        # Collect results
        results = dict(results_list)

        return {
            "results": results,
            "phase": "aggregating",
        }

    def aggregate_node(state: ParallelState) -> dict:
        """Aggregate results from all analyzers."""
        results = state.get("results", {})

        # Build aggregated report
        lines = ["# Parallel Analysis Report", ""]

        successful = sum(1 for r in results.values() if r.get("success"))
        failed = len(results) - successful

        lines.extend([
            f"**Analyzers Run:** {len(results)}",
            f"**Successful:** {successful}",
            f"**Failed:** {failed}",
            "",
            "## Results by Analyzer",
            "",
        ])

        for name, result in results.items():
            lines.append(f"### {name}")
            if result.get("success"):
                lines.append(f"**Status:** Success")
                lines.append(f"**Output:**\n{result.get('result', 'No output')}")
            else:
                lines.append(f"**Status:** Failed")
                lines.append(f"**Error:** {result.get('error', 'Unknown error')}")
            lines.append("")

        aggregated = "\n".join(lines)

        return {
            "aggregated_result": aggregated,
            "messages": [AIMessage(content=aggregated)],
            "phase": "complete",
        }

    # Build the graph
    workflow = StateGraph(ParallelState)

    # Add nodes
    workflow.add_node("prepare", prepare_node)
    workflow.add_node("analyze", parallel_analysis_node)
    workflow.add_node("aggregate", aggregate_node)

    # Set entry point and edges
    workflow.set_entry_point("prepare")
    workflow.add_edge("prepare", "analyze")
    workflow.add_edge("analyze", "aggregate")
    workflow.add_edge("aggregate", END)

    return workflow.compile()


# Example analyzers
async def example_security_analyzer(data: str) -> str:
    """Example security analyzer."""
    # Simulate analysis
    await asyncio.sleep(0.1)
    return f"Security analysis of {len(data)} characters: No critical issues found."


async def example_complexity_analyzer(data: str) -> str:
    """Example complexity analyzer."""
    # Simulate analysis
    await asyncio.sleep(0.1)
    lines = data.count('\n') + 1
    return f"Complexity analysis: {lines} lines, moderate complexity."


async def example_performance_analyzer(data: str) -> str:
    """Example performance analyzer."""
    # Simulate analysis
    await asyncio.sleep(0.1)
    return f"Performance analysis: Consider optimizing large loops."


def create_example_parallel_graph() -> StateGraph:
    """Create an example parallel graph with demo analyzers."""
    analyzers = [
        Analyzer(
            name="security",
            description="Analyzes code for security vulnerabilities",
            analyze=example_security_analyzer,
        ),
        Analyzer(
            name="complexity",
            description="Analyzes code complexity metrics",
            analyze=example_complexity_analyzer,
        ),
        Analyzer(
            name="performance",
            description="Analyzes code for performance issues",
            analyze=example_performance_analyzer,
        ),
    ]
    return create_parallel_graph(analyzers)
