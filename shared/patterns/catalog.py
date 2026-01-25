"""Multi-agent pattern catalog and definitions.

This module defines the available multi-agent patterns and their characteristics
for the langchain-starter CLI pattern selection and suggestion features.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Literal


class PatternComplexity(str, Enum):
    """Pattern implementation complexity levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class PatternCategory(str, Enum):
    """Categories of multi-agent patterns."""

    ORCHESTRATION = "orchestration"  # Central coordinator patterns
    PARALLEL = "parallel"             # Parallel execution patterns
    HIERARCHICAL = "hierarchical"    # Multi-level patterns
    DISTRIBUTED = "distributed"       # Peer-to-peer patterns
    HUMAN_IN_LOOP = "human_in_loop"  # Human oversight patterns
    SINGLE_AGENT = "single_agent"     # Traditional single agent


@dataclass
class AgentPattern:
    """Definition of a multi-agent pattern.

    Attributes:
        id: Unique pattern identifier (e.g., "supervisor")
        name: Human-readable pattern name
        description: Detailed description of the pattern
        category: Pattern category
        use_cases: List of appropriate use cases
        anti_patterns: List of when NOT to use this pattern
        complexity: Implementation complexity level
        templates: Compatible project templates
        required_components: Required code components
        example_apps: Example applications using this pattern
        characteristics: Key characteristics for pattern matching
    """

    id: str
    name: str
    description: str
    category: PatternCategory
    use_cases: list[str] = field(default_factory=list)
    anti_patterns: list[str] = field(default_factory=list)
    complexity: PatternComplexity = PatternComplexity.MEDIUM
    templates: list[str] = field(default_factory=list)
    required_components: list[str] = field(default_factory=list)
    example_apps: list[str] = field(default_factory=list)
    characteristics: dict[str, bool] = field(default_factory=dict)

    def matches_requirements(self, requirements: dict[str, bool]) -> float:
        """Calculate how well this pattern matches given requirements.

        Args:
            requirements: Dictionary of requirement characteristics

        Returns:
            Score from 0.0 to 1.0 indicating match quality
        """
        if not self.characteristics:
            return 0.5  # Neutral score if no characteristics defined

        matches = 0
        total = len(requirements)

        for key, required in requirements.items():
            if key in self.characteristics:
                if self.characteristics[key] == required:
                    matches += 1

        return matches / total if total > 0 else 0.5

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "use_cases": self.use_cases,
            "anti_patterns": self.anti_patterns,
            "complexity": self.complexity.value,
            "templates": self.templates,
            "required_components": self.required_components,
            "example_apps": self.example_apps,
        }


# =============================================================================
# Pattern Definitions
# =============================================================================

SUPERVISOR_PATTERN = AgentPattern(
    id="supervisor",
    name="Supervisor Pattern",
    description="""One supervisor agent routes work to specialized worker agents.
The supervisor decides which worker to call based on the current task,
manages worker results, and coordinates the overall workflow.""",
    category=PatternCategory.ORCHESTRATION,
    use_cases=[
        "Task delegation to specialized workers",
        "Workflow orchestration with multiple steps",
        "Dynamic routing based on input type",
        "Managing agents with different capabilities",
        "Customer service with specialized departments",
    ],
    anti_patterns=[
        "When all agents need to see all data (use parallel instead)",
        "When there's no clear task routing logic",
        "For simple single-purpose agents",
        "When workers need to communicate directly with each other",
    ],
    complexity=PatternComplexity.MEDIUM,
    templates=["langgraph_base", "deepagents_base"],
    required_components=[
        "supervisor_node",
        "worker_agents",
        "routing_logic",
        "state_management",
    ],
    example_apps=["customer_support", "document_processor", "task_router"],
    characteristics={
        "needs_central_coordinator": True,
        "workers_independent": True,
        "parallel_execution": False,
        "human_oversight": False,
        "multiple_agent_types": True,
        "sequential_workflow": True,
    },
)

PARALLEL_SWARM_PATTERN = AgentPattern(
    id="parallel",
    name="Parallel Swarm Pattern",
    description="""Multiple agents run in parallel with semaphore-controlled concurrency.
Each agent has focused context and executes independently.
Results are aggregated after all agents complete.""",
    category=PatternCategory.PARALLEL,
    use_cases=[
        "Parallel analysis of the same data from different perspectives",
        "Batch processing with multiple analyzers",
        "When speed is critical and tasks are independent",
        "Code review with multiple specialized analyzers",
        "Log analysis with multiple detectors",
    ],
    anti_patterns=[
        "When agents need to share state or context",
        "When results depend on previous agent outputs",
        "For sequential workflows",
        "When you need central coordination logic",
    ],
    complexity=PatternComplexity.LOW,
    templates=["deepagents_base", "langgraph_base"],
    required_components=[
        "subagent_class",
        "semaphore_control",
        "result_aggregation",
        "parallel_executor",
    ],
    example_apps=["code_review_agent", "log_analysis_agent", "multi_analyzer"],
    characteristics={
        "needs_central_coordinator": False,
        "workers_independent": True,
        "parallel_execution": True,
        "human_oversight": False,
        "multiple_agent_types": True,
        "sequential_workflow": False,
    },
)

HIERARCHICAL_PATTERN = AgentPattern(
    id="hierarchical",
    name="Hierarchical Pattern",
    description="""Multi-level agent hierarchy with supervisor -> team leads -> workers.
Useful for complex workflows that need multiple levels of coordination
and specialized sub-teams.""",
    category=PatternCategory.HIERARCHICAL,
    use_cases=[
        "Complex workflows with multiple domains",
        "Large organizations with department structure",
        "When workers need mid-level coordination",
        "Multi-stage pipelines with sub-workflows",
        "Enterprise applications with many specialized agents",
    ],
    anti_patterns=[
        "Simple workflows with few agents",
        "When flat structure is sufficient",
        "For quick prototyping",
        "When you need maximum speed (adds latency)",
    ],
    complexity=PatternComplexity.HIGH,
    templates=["langgraph_base"],
    required_components=[
        "top_supervisor",
        "team_leads",
        "worker_agents",
        "multi_level_routing",
        "nested_state_management",
    ],
    example_apps=["enterprise_workflow", "multi_department_support"],
    characteristics={
        "needs_central_coordinator": True,
        "workers_independent": False,
        "parallel_execution": False,
        "human_oversight": False,
        "multiple_agent_types": True,
        "sequential_workflow": True,
        "multi_level_hierarchy": True,
    },
)

NETWORK_MESH_PATTERN = AgentPattern(
    id="network",
    name="Network/Mesh Pattern",
    description="""Agents communicate peer-to-peer via the A2A (Agent-to-Agent) protocol.
Each agent is autonomous and can discover and communicate with other agents.
Suitable for distributed systems and microservices architectures.""",
    category=PatternCategory.DISTRIBUTED,
    use_cases=[
        "Distributed systems with autonomous agents",
        "Microservices-style agent architecture",
        "When agents need direct peer communication",
        "Multi-service orchestration",
        "Cross-system integration",
    ],
    anti_patterns=[
        "When you need centralized control",
        "Simple workflows that don't need distribution",
        "When agents don't need to discover each other",
        "For single-machine deployments",
    ],
    complexity=PatternComplexity.HIGH,
    templates=["langgraph_base", "langchain_base", "deepagents_base"],
    required_components=[
        "a2a_server",
        "a2a_client",
        "agent_discovery",
        "message_routing",
        "distributed_state",
    ],
    example_apps=["distributed_agents", "multi_service_orchestrator"],
    characteristics={
        "needs_central_coordinator": False,
        "workers_independent": True,
        "parallel_execution": True,
        "human_oversight": False,
        "multiple_agent_types": True,
        "sequential_workflow": False,
        "distributed": True,
    },
)

HUMAN_IN_LOOP_PATTERN = AgentPattern(
    id="human-in-loop",
    name="Human-in-the-Loop Pattern",
    description="""Agents pause for human approval at critical decision points.
Provides safety guardrails for high-stakes decisions while maintaining
automation for routine tasks.""",
    category=PatternCategory.HUMAN_IN_LOOP,
    use_cases=[
        "Safety-critical decisions requiring human approval",
        "Financial transactions above threshold",
        "Content moderation with edge cases",
        "When AI confidence is low",
        "Regulatory compliance requirements",
    ],
    anti_patterns=[
        "Fully automated pipelines",
        "When speed is critical",
        "For routine, low-risk tasks",
        "When human reviewers are not available",
    ],
    complexity=PatternComplexity.MEDIUM,
    templates=["langgraph_base"],
    required_components=[
        "interrupt_nodes",
        "approval_gates",
        "human_interface",
        "state_persistence",
        "resume_logic",
    ],
    example_apps=["approval_workflow", "content_moderation"],
    characteristics={
        "needs_central_coordinator": True,
        "workers_independent": False,
        "parallel_execution": False,
        "human_oversight": True,
        "multiple_agent_types": False,
        "sequential_workflow": True,
    },
)

REACT_TOOLS_PATTERN = AgentPattern(
    id="single",
    name="ReAct + Tools Pattern",
    description="""Single agent with tool bindings using the ReAct (Reasoning + Acting) pattern.
The simplest pattern - one agent reasons about tasks and calls tools as needed.
Best for straightforward autonomous tasks.""",
    category=PatternCategory.SINGLE_AGENT,
    use_cases=[
        "Simple autonomous tasks",
        "Single-purpose agents",
        "Quick prototyping",
        "When one agent can handle all tasks",
        "Chatbots with tool access",
    ],
    anti_patterns=[
        "Complex multi-step workflows",
        "When you need parallel processing",
        "When tasks require specialized expertise",
        "For high-throughput systems",
    ],
    complexity=PatternComplexity.LOW,
    templates=["langchain_base", "langgraph_base"],
    required_components=[
        "llm_with_tools",
        "tool_bindings",
        "react_loop",
    ],
    example_apps=["chatbot", "simple_assistant", "tool_user"],
    characteristics={
        "needs_central_coordinator": False,
        "workers_independent": False,
        "parallel_execution": False,
        "human_oversight": False,
        "multiple_agent_types": False,
        "sequential_workflow": True,
    },
)


# =============================================================================
# Pattern Catalog
# =============================================================================

PATTERN_CATALOG: dict[str, AgentPattern] = {
    "supervisor": SUPERVISOR_PATTERN,
    "parallel": PARALLEL_SWARM_PATTERN,
    "hierarchical": HIERARCHICAL_PATTERN,
    "network": NETWORK_MESH_PATTERN,
    "human-in-loop": HUMAN_IN_LOOP_PATTERN,
    "single": REACT_TOOLS_PATTERN,
}


def get_pattern(pattern_id: str) -> AgentPattern | None:
    """Get a pattern by its ID.

    Args:
        pattern_id: The pattern identifier

    Returns:
        AgentPattern if found, None otherwise
    """
    return PATTERN_CATALOG.get(pattern_id)


def get_all_patterns() -> list[AgentPattern]:
    """Get all available patterns.

    Returns:
        List of all AgentPattern objects
    """
    return list(PATTERN_CATALOG.values())


def get_patterns_for_template(template: str) -> list[AgentPattern]:
    """Get patterns compatible with a specific template.

    Args:
        template: Template name (e.g., "langgraph_base")

    Returns:
        List of compatible patterns
    """
    return [p for p in PATTERN_CATALOG.values() if template in p.templates]


def get_patterns_by_category(category: PatternCategory) -> list[AgentPattern]:
    """Get patterns by category.

    Args:
        category: The pattern category

    Returns:
        List of patterns in that category
    """
    return [p for p in PATTERN_CATALOG.values() if p.category == category]


def get_patterns_by_complexity(complexity: PatternComplexity) -> list[AgentPattern]:
    """Get patterns by complexity level.

    Args:
        complexity: The complexity level

    Returns:
        List of patterns with that complexity
    """
    return [p for p in PATTERN_CATALOG.values() if p.complexity == complexity]
