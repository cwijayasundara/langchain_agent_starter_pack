"""Multi-agent pattern graph implementations.

Available patterns:
- supervisor: Central coordinator with specialized workers
- parallel_swarm: Concurrent execution with result aggregation
- hierarchical: Multi-level supervisor hierarchy

Usage:
    from app.graphs.patterns.supervisor import create_supervisor_graph
    graph = create_supervisor_graph(workers, supervisor_llm)
"""

from app.graphs.patterns.supervisor import (
    create_supervisor_graph,
    SupervisorState,
)
from app.graphs.patterns.parallel_swarm import (
    create_parallel_graph,
    ParallelState,
)

__all__ = [
    "create_supervisor_graph",
    "SupervisorState",
    "create_parallel_graph",
    "ParallelState",
]
