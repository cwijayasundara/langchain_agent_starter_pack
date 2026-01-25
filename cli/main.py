"""Agent Starter Pack CLI - Main entry point."""

import os
import shutil
import subprocess
import sys
from enum import Enum
from pathlib import Path
from typing import Optional, List

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt

# Add parent directory to path for shared imports
sys.path.insert(0, str(Path(__file__).parent.parent))

app = typer.Typer(
    name="agent-starter",
    help="Ship AI Agents to Google Cloud in minutes. Production-ready templates with CI/CD and observability.",
    add_completion=False,
)
console = Console()


class Template(str, Enum):
    """Available agent templates."""

    LANGCHAIN_BASE = "langchain_base"
    LANGGRAPH_BASE = "langgraph_base"
    DEEPAGENTS_BASE = "deepagents_base"


class Pattern(str, Enum):
    """Available multi-agent patterns."""

    SINGLE = "single"               # Default: single agent
    SUPERVISOR = "supervisor"       # Supervisor + workers
    PARALLEL = "parallel"           # Parallel swarm
    HIERARCHICAL = "hierarchical"   # Multi-level
    NETWORK = "network"             # A2A mesh
    HUMAN_IN_LOOP = "human-in-loop" # With approval gates


class Environment(str, Enum):
    """Deployment environments."""

    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class CICDProvider(str, Enum):
    """CI/CD providers."""

    GITHUB = "github"
    CLOUDBUILD = "cloudbuild"


# Pattern-template compatibility matrix
PATTERN_TEMPLATE_COMPATIBILITY = {
    Pattern.SINGLE: [Template.LANGCHAIN_BASE, Template.LANGGRAPH_BASE],
    Pattern.SUPERVISOR: [Template.LANGGRAPH_BASE, Template.DEEPAGENTS_BASE],
    Pattern.PARALLEL: [Template.DEEPAGENTS_BASE, Template.LANGGRAPH_BASE],
    Pattern.HIERARCHICAL: [Template.LANGGRAPH_BASE],
    Pattern.NETWORK: [Template.LANGGRAPH_BASE, Template.LANGCHAIN_BASE, Template.DEEPAGENTS_BASE],
    Pattern.HUMAN_IN_LOOP: [Template.LANGGRAPH_BASE],
}


def get_templates_dir() -> Path:
    """Get the templates directory path."""
    return Path(__file__).parent.parent / "templates"


def get_shared_dir() -> Path:
    """Get the shared infrastructure directory path."""
    return Path(__file__).parent.parent / "shared"


def validate_pattern_template(pattern: Pattern, template: Template) -> bool:
    """Validate that pattern is compatible with template.

    Args:
        pattern: The selected pattern
        template: The selected template

    Returns:
        True if compatible, False otherwise
    """
    compatible = PATTERN_TEMPLATE_COMPATIBILITY.get(pattern, [])
    return template in compatible


def _run_pattern_suggester() -> Pattern:
    """Run interactive pattern suggester.

    Returns:
        Selected pattern
    """
    console.print()
    console.print(Panel.fit(
        "[bold blue]Interactive Pattern Suggestion[/bold blue]\n"
        "[dim]Describe your requirements to get pattern recommendations[/dim]",
        border_style="blue",
    ))

    requirements = Prompt.ask("\n[bold]Describe your agent requirements[/bold]")

    try:
        from shared.patterns import suggest_pattern_interactive, get_pattern

        console.print()
        result = suggest_pattern_interactive(requirements)
        console.print(result)

        # Ask user to select
        console.print()
        pattern_id = Prompt.ask(
            "[bold]Select a pattern[/bold]",
            choices=["supervisor", "parallel", "hierarchical", "network", "human-in-loop", "single"],
            default="single",
        )

        return Pattern(pattern_id)

    except ImportError:
        console.print("[yellow]Pattern suggester not available. Using default.[/yellow]")
        return Pattern.SINGLE


@app.command()
def create(
    name: Optional[str] = typer.Argument(
        None,
        help="Name of the new project (launches wizard if not provided)",
    ),
    template: Template = typer.Option(
        Template.LANGGRAPH_BASE,
        "--template",
        "-t",
        help="Template to use for the project",
    ),
    pattern: Optional[Pattern] = typer.Option(
        None,
        "--pattern",
        help="Multi-agent pattern to use (supervisor, parallel, hierarchical, network, human-in-loop, single)",
    ),
    suggest_pattern: bool = typer.Option(
        False,
        "--suggest-pattern",
        help="Interactive pattern suggestion based on requirements",
    ),
    skills: bool = typer.Option(
        False,
        "--skills",
        help="Include skills framework for sub-agent execution",
    ),
    harness: bool = typer.Option(
        False,
        "--harness",
        help="Include harness components (filesystem tools, storage backends, middleware, checkpointing)",
    ),
    output_dir: Optional[Path] = typer.Option(
        None,
        "--output",
        "-o",
        help="Output directory (default: current directory)",
    ),
    project_id: Optional[str] = typer.Option(
        None,
        "--project-id",
        "-p",
        help="GCP project ID",
    ),
    region: str = typer.Option(
        "us-central1",
        "--region",
        "-r",
        help="GCP region",
    ),
    with_rag: bool = typer.Option(
        True,
        "--with-rag/--no-rag",
        help="Include Vertex AI Search RAG integration",
    ),
    with_langsmith: bool = typer.Option(
        True,
        "--with-langsmith/--no-langsmith",
        help="Include LangSmith tracing integration",
    ),
) -> None:
    """Create a new agent project from a template.

    Examples:
        # Single agent (default)
        agent-starter create my-app --template langchain_base

        # Multi-agent with supervisor pattern
        agent-starter create my-app --template langgraph_base --pattern supervisor

        # With skills framework
        agent-starter create my-app --template deepagents_base --skills

        # Interactive pattern suggestion
        agent-starter create my-app --suggest-pattern

        # Launch interactive wizard
        agent-starter create
    """
    # Initialize harness_config (will be populated by wizard or CLI flags)
    harness_config = None

    # Launch wizard if no name provided
    if name is None:
        from cli.commands.wizard import run_interactive_wizard

        config = run_interactive_wizard()
        if config is None:
            raise typer.Exit(0)

        # Extract config from wizard
        name = config["name"]
        template = Template(config["template"])
        pattern = Pattern(config["pattern"])
        skills = config["skills"]
        harness = config.get("harness", False)
        harness_config = {
            "filesystem_tools": config.get("harness_filesystem_tools", False),
            "storage_backends": config.get("harness_storage_backends", False),
            "middleware": config.get("harness_middleware", False),
            "checkpointing": config.get("harness_checkpointing", False),
            "subagents": config.get("harness_subagents", False),
        }
        project_id = config["project_id"]
        region = config["region"]
        with_rag = config["with_rag"]
        with_langsmith = config["with_langsmith"]

    # Initialize harness_config for CLI (non-wizard) mode
    # When using --harness flag, all components are enabled
    if harness_config is None:
        harness_config = {
            "filesystem_tools": harness,
            "storage_backends": harness,
            "middleware": harness,
            "checkpointing": harness,
            "subagents": harness,
        }

    # Handle interactive pattern suggestion
    if suggest_pattern:
        pattern = _run_pattern_suggester()
        console.print(f"\n[green]Selected pattern: {pattern.value}[/green]\n")

    # Default pattern
    if pattern is None:
        pattern = Pattern.SINGLE

    # Validate pattern-template compatibility
    if not validate_pattern_template(pattern, template):
        compatible_templates = PATTERN_TEMPLATE_COMPATIBILITY.get(pattern, [])
        console.print(
            f"[red]Pattern '{pattern.value}' is not compatible with template '{template.value}'[/red]"
        )
        console.print(
            f"[dim]Compatible templates for {pattern.value}: "
            f"{', '.join(t.value for t in compatible_templates)}[/dim]"
        )
        raise typer.Exit(1)

    # Display project info
    pattern_info = f"Pattern: {pattern.value}" if pattern != Pattern.SINGLE else "Single agent"
    skills_info = " + Skills" if skills else ""

    # Build harness info based on selected components
    any_harness = any(harness_config.values()) if harness_config else harness
    harness_components = []
    if harness_config:
        if harness_config.get("filesystem_tools"):
            harness_components.append("FS Tools")
        if harness_config.get("storage_backends"):
            harness_components.append("Backends")
        if harness_config.get("middleware"):
            harness_components.append("Middleware")
        if harness_config.get("checkpointing"):
            harness_components.append("Checkpointing")
        if harness_config.get("subagents"):
            harness_components.append("Subagents")
    harness_info = f" + Harness ({', '.join(harness_components)})" if harness_components else ""

    console.print(
        Panel.fit(
            f"[bold blue]Creating new agent project:[/bold blue] {name}\n"
            f"[dim]Template: {template.value}[/dim]\n"
            f"[dim]{pattern_info}{skills_info}{harness_info}[/dim]",
            border_style="blue",
        )
    )

    templates_dir = get_templates_dir()
    shared_dir = get_shared_dir()
    template_path = templates_dir / template.value
    output_path = (output_dir or Path.cwd()) / name

    if not template_path.exists():
        console.print(f"[red]Template not found: {template.value}[/red]")
        raise typer.Exit(1)

    if output_path.exists():
        console.print(f"[red]Directory already exists: {output_path}[/red]")
        raise typer.Exit(1)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        # Copy template
        task = progress.add_task("Copying template files...", total=None)
        shutil.copytree(template_path, output_path)
        progress.update(task, completed=True)

        # Copy shared infrastructure
        task = progress.add_task("Setting up infrastructure...", total=None)
        shared_dest = output_path / "infrastructure"
        shutil.copytree(shared_dir / "terraform", shared_dest / "terraform")
        shutil.copytree(shared_dir / "ci_cd", shared_dest / "ci_cd")
        progress.update(task, completed=True)

        # Copy shared subagents if skills enabled or multi-agent pattern
        if skills or pattern != Pattern.SINGLE:
            task = progress.add_task("Setting up multi-agent components...", total=None)
            _setup_multiagent_components(output_path, shared_dir, pattern, skills)
            progress.update(task, completed=True)

        # Set up harness components if enabled (any component selected)
        any_harness = any(harness_config.values()) if harness_config else harness
        if any_harness:
            task = progress.add_task("Setting up harness components...", total=None)
            _scaffold_harness(output_path, shared_dir, template, harness_config)
            progress.update(task, completed=True)

        # Set up pattern-specific files
        if pattern != Pattern.SINGLE:
            task = progress.add_task(f"Scaffolding {pattern.value} pattern...", total=None)
            _scaffold_pattern(output_path, template, pattern)
            progress.update(task, completed=True)

        # Update configuration
        task = progress.add_task("Configuring project...", total=None)
        _configure_project(
            output_path,
            name=name,
            project_id=project_id,
            region=region,
            with_rag=with_rag,
            with_langsmith=with_langsmith,
            pattern=pattern,
            skills=skills,
            harness=harness,
            harness_config=harness_config,
        )
        progress.update(task, completed=True)

    # Build next steps based on pattern
    next_steps = _get_next_steps(name, pattern, skills)

    console.print()
    console.print(Panel.fit(
        f"[bold green]Project created successfully![/bold green]\n\n"
        f"[dim]Location:[/dim] {output_path}\n"
        f"[dim]Pattern:[/dim] {pattern.value}\n\n"
        f"[bold]Next steps:[/bold]\n{next_steps}",
        border_style="green",
    ))


def _setup_multiagent_components(
    output_path: Path,
    shared_dir: Path,
    pattern: Pattern,
    skills: bool,
) -> None:
    """Set up multi-agent components in the project.

    Args:
        output_path: Project output directory
        shared_dir: Shared components directory
        pattern: Selected pattern
        skills: Whether skills framework is enabled
    """
    # Copy subagents module
    subagents_src = shared_dir / "subagents"
    if subagents_src.exists():
        subagents_dest = output_path / "app" / "shared" / "subagents"
        subagents_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(subagents_src, subagents_dest)

    # Copy patterns module
    patterns_src = shared_dir / "patterns"
    if patterns_src.exists():
        patterns_dest = output_path / "app" / "shared" / "patterns"
        patterns_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(patterns_src, patterns_dest)

    # Copy skills module if skills enabled
    if skills:
        skills_src = shared_dir / "skills"
        if skills_src.exists():
            skills_dest = output_path / "app" / "shared" / "skills"
            skills_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(skills_src, skills_dest)

        # Create skills directory for skill definitions
        skills_defs = output_path / "skills"
        skills_defs.mkdir(exist_ok=True)

        # Create example skill
        example_skill = skills_defs / "example_analyzer"
        example_skill.mkdir(exist_ok=True)
        (example_skill / "SKILL.md").write_text("""---
name: Example Analyzer
description: Example skill for demonstration
version: 1.0.0
tags: [example, demo]
triggers: [example, demo, analyze]
priority: 5
tool_name: analyze_example
parallel: true
---

# Example Analyzer

This is an example skill that demonstrates the skills framework.

## Instructions

When triggered, this skill will:
1. Process the input files
2. Generate analysis results
3. Return findings in markdown format

## Output Format

```markdown
## Analysis Results
- Finding 1
- Finding 2
```
""")


def _scaffold_harness(
    output_path: Path,
    shared_dir: Path,
    template: Template,
    harness_config: Optional[dict] = None,
) -> None:
    """Scaffold harness components based on template and config.

    Copies the shared harness module to the project and sets up
    appropriate defaults based on the template and selected components.

    Args:
        output_path: Project output directory
        shared_dir: Shared components directory
        template: Selected template
        harness_config: Dict of component selections (e.g., {"filesystem_tools": True})
    """
    if harness_config is None:
        harness_config = {
            "filesystem_tools": True,
            "storage_backends": True,
            "middleware": True,
            "checkpointing": True,
            "subagents": True,
        }

    harness_src = shared_dir / "harness"
    harness_dest = output_path / "app" / "shared" / "harness"

    if not harness_src.exists():
        return

    harness_dest.mkdir(parents=True, exist_ok=True)

    # Copy harness __init__.py and config
    shutil.copy(harness_src / "__init__.py", harness_dest / "__init__.py")
    if (harness_src / "config.py").exists():
        shutil.copy(harness_src / "config.py", harness_dest / "config.py")
    if (harness_src / "README.md").exists():
        shutil.copy(harness_src / "README.md", harness_dest / "README.md")

    # Copy backends if storage_backends, filesystem_tools, or middleware selected
    # (middleware and tools depend on backends)
    if (harness_config.get("storage_backends") or
        harness_config.get("filesystem_tools") or
        harness_config.get("middleware")):
        backends_src = harness_src / "backends"
        if backends_src.exists():
            shutil.copytree(backends_src, harness_dest / "backends")

    # Copy tools if filesystem_tools selected
    if harness_config.get("filesystem_tools"):
        tools_src = harness_src / "tools"
        if tools_src.exists():
            shutil.copytree(tools_src, harness_dest / "tools")

    # Copy middleware if middleware selected
    if harness_config.get("middleware"):
        middleware_src = harness_src / "middleware"
        if middleware_src.exists():
            shutil.copytree(middleware_src, harness_dest / "middleware")

    # Copy checkpointing if checkpointing selected
    if harness_config.get("checkpointing"):
        checkpointing_src = harness_src / "checkpointing"
        if checkpointing_src.exists():
            shutil.copytree(checkpointing_src, harness_dest / "checkpointing")

    # Copy subagents if subagents selected
    if harness_config.get("subagents"):
        subagents_dest = output_path / "app" / "shared" / "subagents"
        if not subagents_dest.exists():
            subagents_src = shared_dir / "subagents"
            if subagents_src.exists():
                shutil.copytree(subagents_src, subagents_dest)

        # Also copy skills framework with subagents
        skills_dest = output_path / "app" / "shared" / "skills"
        if not skills_dest.exists():
            skills_src = shared_dir / "skills"
            if skills_src.exists():
                shutil.copytree(skills_src, skills_dest)

        # Create skills directory for skill definitions
        skills_defs = output_path / "skills"
        if not skills_defs.exists():
            skills_defs.mkdir(exist_ok=True)


def _scaffold_pattern(output_path: Path, template: Template, pattern: Pattern) -> None:
    """Scaffold pattern-specific files.

    Args:
        output_path: Project output directory
        template: Selected template
        pattern: Selected pattern
    """
    if pattern == Pattern.SUPERVISOR:
        _scaffold_supervisor_pattern(output_path, template)
    elif pattern == Pattern.PARALLEL:
        _scaffold_parallel_pattern(output_path, template)
    elif pattern == Pattern.HIERARCHICAL:
        _scaffold_hierarchical_pattern(output_path, template)
    elif pattern == Pattern.HUMAN_IN_LOOP:
        _scaffold_human_in_loop_pattern(output_path, template)
    elif pattern == Pattern.NETWORK:
        _scaffold_network_pattern(output_path, template)


def _scaffold_supervisor_pattern(output_path: Path, template: Template) -> None:
    """Scaffold supervisor pattern files."""
    # Create workers directory
    workers_dir = output_path / "app" / "agents" / "workers"
    workers_dir.mkdir(parents=True, exist_ok=True)

    # Create __init__.py
    (workers_dir / "__init__.py").write_text('"""Worker agents for supervisor pattern."""\n')

    # Create base worker
    (workers_dir / "base_worker.py").write_text('''"""Base worker agent class."""

from abc import ABC, abstractmethod
from typing import Any


class BaseWorker(ABC):
    """Base class for worker agents.

    Workers are specialized agents that perform specific tasks
    as directed by the supervisor.
    """

    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description

    @abstractmethod
    async def process(self, task: dict[str, Any]) -> dict[str, Any]:
        """Process a task assigned by the supervisor.

        Args:
            task: Task details from supervisor

        Returns:
            Processing result
        """
        pass

    def to_tool_description(self) -> str:
        """Convert worker to tool description for supervisor."""
        return f"{self.name}: {self.description}"
''')

    # Create example workers
    (workers_dir / "example_worker.py").write_text('''"""Example worker implementation."""

from typing import Any
from app.agents.workers.base_worker import BaseWorker


class ResearchWorker(BaseWorker):
    """Worker that performs research tasks."""

    def __init__(self):
        super().__init__(
            name="research_worker",
            description="Researches information and gathers relevant data"
        )

    async def process(self, task: dict[str, Any]) -> dict[str, Any]:
        """Process a research task."""
        query = task.get("query", "")
        # Implement research logic here
        return {
            "status": "completed",
            "findings": f"Research results for: {query}",
        }


class AnalysisWorker(BaseWorker):
    """Worker that performs analysis tasks."""

    def __init__(self):
        super().__init__(
            name="analysis_worker",
            description="Analyzes data and provides insights"
        )

    async def process(self, task: dict[str, Any]) -> dict[str, Any]:
        """Process an analysis task."""
        data = task.get("data", {})
        # Implement analysis logic here
        return {
            "status": "completed",
            "analysis": f"Analysis of provided data",
        }
''')

    # Create supervisor graph if langgraph template
    if template == Template.LANGGRAPH_BASE:
        graphs_dir = output_path / "app" / "graphs" / "patterns"
        graphs_dir.mkdir(parents=True, exist_ok=True)

        (graphs_dir / "__init__.py").write_text('"""Pattern graph implementations."""\n')

        (graphs_dir / "supervisor.py").write_text('''"""Supervisor pattern graph implementation."""

from typing import Annotated, Literal, TypedDict
from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage

from app.agents.workers.example_worker import ResearchWorker, AnalysisWorker


class SupervisorState(TypedDict):
    """State for supervisor pattern."""
    messages: Annotated[list[BaseMessage], "The conversation messages"]
    next_worker: str | None
    task_result: dict | None


# Initialize workers
WORKERS = {
    "research": ResearchWorker(),
    "analysis": AnalysisWorker(),
}


def supervisor_node(state: SupervisorState) -> dict:
    """Supervisor decides which worker to call.

    In a real implementation, this would use an LLM to decide.
    """
    messages = state["messages"]
    last_message = messages[-1] if messages else None

    # Simple routing logic (replace with LLM-based routing)
    if last_message and "research" in last_message.content.lower():
        return {"next_worker": "research"}
    elif last_message and "analyze" in last_message.content.lower():
        return {"next_worker": "analysis"}
    else:
        return {"next_worker": None}


async def research_node(state: SupervisorState) -> dict:
    """Research worker node."""
    worker = WORKERS["research"]
    messages = state["messages"]
    query = messages[-1].content if messages else ""

    result = await worker.process({"query": query})
    return {
        "task_result": result,
        "messages": messages + [AIMessage(content=str(result["findings"]))],
    }


async def analysis_node(state: SupervisorState) -> dict:
    """Analysis worker node."""
    worker = WORKERS["analysis"]
    result = await worker.process({"data": state.get("task_result", {})})
    return {
        "task_result": result,
        "messages": state["messages"] + [AIMessage(content=str(result["analysis"]))],
    }


def route_to_worker(state: SupervisorState) -> Literal["research", "analysis", "end"]:
    """Route to appropriate worker or end."""
    next_worker = state.get("next_worker")
    if next_worker in WORKERS:
        return next_worker
    return "end"


def create_supervisor_graph() -> StateGraph:
    """Create the supervisor pattern graph."""
    workflow = StateGraph(SupervisorState)

    # Add nodes
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("research", research_node)
    workflow.add_node("analysis", analysis_node)

    # Set entry point
    workflow.set_entry_point("supervisor")

    # Add conditional routing from supervisor
    workflow.add_conditional_edges(
        "supervisor",
        route_to_worker,
        {
            "research": "research",
            "analysis": "analysis",
            "end": END,
        }
    )

    # Workers return to supervisor
    workflow.add_edge("research", "supervisor")
    workflow.add_edge("analysis", "supervisor")

    return workflow.compile()
''')


def _scaffold_parallel_pattern(output_path: Path, template: Template) -> None:
    """Scaffold parallel swarm pattern files."""
    agents_dir = output_path / "app" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)

    (agents_dir / "parallel_orchestrator.py").write_text('''"""Parallel swarm orchestrator."""

import asyncio
from typing import Any

import structlog

logger = structlog.get_logger(__name__)


class ParallelOrchestrator:
    """Orchestrates parallel execution of multiple analyzers.

    Uses semaphore-controlled concurrency for efficient parallel execution.
    """

    def __init__(self, max_concurrent: int = 10, timeout: int = 120):
        self.max_concurrent = max_concurrent
        self.timeout = timeout

    async def run_parallel(
        self,
        analyzers: list[callable],
        input_data: Any,
    ) -> list[dict]:
        """Run analyzers in parallel.

        Args:
            analyzers: List of async analyzer functions
            input_data: Input data to pass to each analyzer

        Returns:
            List of results from each analyzer
        """
        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def run_with_semaphore(analyzer):
            async with semaphore:
                try:
                    result = await asyncio.wait_for(
                        analyzer(input_data),
                        timeout=self.timeout,
                    )
                    return {"success": True, "result": result}
                except asyncio.TimeoutError:
                    return {"success": False, "error": "Timeout"}
                except Exception as e:
                    return {"success": False, "error": str(e)}

        results = await asyncio.gather(
            *[run_with_semaphore(a) for a in analyzers],
            return_exceptions=True,
        )

        return results

    def compile_report(self, results: list[dict]) -> str:
        """Compile results into a report.

        Args:
            results: List of analyzer results

        Returns:
            Compiled markdown report
        """
        lines = ["# Parallel Analysis Report", ""]
        successful = sum(1 for r in results if r.get("success"))
        lines.append(f"**Analyzers Run:** {len(results)}")
        lines.append(f"**Successful:** {successful}")
        lines.append("")

        for i, result in enumerate(results, 1):
            lines.append(f"## Analyzer {i}")
            if result.get("success"):
                lines.append(f"**Status:** Success")
                lines.append(f"**Result:** {result.get('result')}")
            else:
                lines.append(f"**Status:** Failed")
                lines.append(f"**Error:** {result.get('error')}")
            lines.append("")

        return "\\n".join(lines)
''')


def _scaffold_hierarchical_pattern(output_path: Path, template: Template) -> None:
    """Scaffold hierarchical pattern files."""
    agents_dir = output_path / "app" / "agents"
    agents_dir.mkdir(parents=True, exist_ok=True)

    (agents_dir / "hierarchical_supervisor.py").write_text('''"""Hierarchical multi-level supervisor pattern."""

from typing import Any


class TeamLead:
    """Mid-level supervisor that manages a team of workers."""

    def __init__(self, name: str, domain: str, workers: list):
        self.name = name
        self.domain = domain
        self.workers = workers

    async def delegate(self, task: dict[str, Any]) -> dict:
        """Delegate task to appropriate worker."""
        # Implement delegation logic
        return {"team_lead": self.name, "status": "delegated"}


class TopSupervisor:
    """Top-level supervisor that coordinates team leads."""

    def __init__(self, team_leads: list[TeamLead]):
        self.team_leads = {tl.domain: tl for tl in team_leads}

    async def route(self, task: dict[str, Any]) -> dict:
        """Route task to appropriate team lead."""
        domain = task.get("domain", "default")
        team_lead = self.team_leads.get(domain)

        if team_lead:
            return await team_lead.delegate(task)
        else:
            return {"error": f"No team lead for domain: {domain}"}
''')


def _scaffold_human_in_loop_pattern(output_path: Path, template: Template) -> None:
    """Scaffold human-in-the-loop pattern files."""
    if template != Template.LANGGRAPH_BASE:
        return

    graphs_dir = output_path / "app" / "graphs" / "patterns"
    graphs_dir.mkdir(parents=True, exist_ok=True)

    (graphs_dir / "human_in_loop.py").write_text('''"""Human-in-the-loop pattern with approval gates."""

from typing import Annotated, TypedDict, Literal
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver


class HILState(TypedDict):
    """State for human-in-the-loop pattern."""
    messages: list
    pending_action: dict | None
    approval_status: Literal["pending", "approved", "rejected"] | None
    result: str | None


def process_node(state: HILState) -> dict:
    """Process incoming request."""
    # Analyze request and determine if approval needed
    return {
        "pending_action": {
            "action": "high_risk_operation",
            "details": "This requires human approval",
        },
        "approval_status": "pending",
    }


def approval_gate(state: HILState) -> dict:
    """Gate that waits for human approval.

    This node will interrupt and wait for human input.
    Use graph.update_state() to provide approval.
    """
    # This is an interrupt point - execution pauses here
    return state


def execute_node(state: HILState) -> dict:
    """Execute the approved action."""
    if state["approval_status"] == "approved":
        return {"result": "Action executed successfully"}
    else:
        return {"result": "Action rejected by human reviewer"}


def route_after_approval(state: HILState) -> Literal["execute", "end"]:
    """Route based on approval status."""
    if state["approval_status"] == "approved":
        return "execute"
    return "end"


def create_hil_graph():
    """Create human-in-the-loop graph."""
    workflow = StateGraph(HILState)

    workflow.add_node("process", process_node)
    workflow.add_node("approval_gate", approval_gate)
    workflow.add_node("execute", execute_node)

    workflow.set_entry_point("process")
    workflow.add_edge("process", "approval_gate")

    workflow.add_conditional_edges(
        "approval_gate",
        route_after_approval,
        {"execute": "execute", "end": END},
    )
    workflow.add_edge("execute", END)

    # Use memory checkpointer to persist state during interrupts
    memory = MemorySaver()
    return workflow.compile(
        checkpointer=memory,
        interrupt_before=["approval_gate"],
    )
''')


def _scaffold_network_pattern(output_path: Path, template: Template) -> None:
    """Scaffold network/mesh pattern files."""
    # Copy A2A module
    shared_dir = get_shared_dir()
    a2a_src = shared_dir / "a2a"

    if a2a_src.exists():
        a2a_dest = output_path / "app" / "shared" / "a2a"
        a2a_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(a2a_src, a2a_dest)


def _get_next_steps(name: str, pattern: Pattern, skills: bool) -> str:
    """Get pattern-specific next steps."""
    base_steps = f"""  1. cd {name}
  2. cp .env.example .env  [dim]# Configure environment[/dim]
  3. pip install -r requirements.txt  [dim]# Install dependencies[/dim]"""

    if pattern == Pattern.SINGLE:
        return base_steps + f"""
  4. docker-compose up -d  [dim]# Start locally[/dim]
  5. agent-starter deploy --env dev  [dim]# Deploy to GCP[/dim]"""

    elif pattern == Pattern.SUPERVISOR:
        return base_steps + f"""
  4. [dim]# Customize workers in app/agents/workers/[/dim]
  5. uvicorn app.main:app --reload  [dim]# Start locally[/dim]"""

    elif pattern == Pattern.PARALLEL:
        skills_step = """
  4. [dim]# Add skills in skills/*/SKILL.md[/dim]""" if skills else ""
        return base_steps + skills_step + f"""
  5. uvicorn app.main:app --reload  [dim]# Start locally[/dim]"""

    else:
        return base_steps + f"""
  4. uvicorn app.main:app --reload  [dim]# Start locally[/dim]"""


@app.command("list-templates")
def list_templates() -> None:
    """List available templates."""
    table = Table(title="Available Templates")
    table.add_column("Template", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Features", style="dim")

    table.add_row(
        "langchain_base",
        "LangChain ReAct Agent",
        "Middleware, Multi-provider LLM, RAG",
    )
    table.add_row(
        "langgraph_base",
        "LangGraph Stateful Agent",
        "StateGraph, Checkpointing, Streaming, Multi-agent",
    )
    table.add_row(
        "deepagents_base",
        "DeepAgents Harness",
        "Planning, Subagents, Filesystem backends, Long-running tasks",
    )

    console.print(table)


# Import and register patterns subcommand
try:
    from cli.commands.patterns import patterns_app
    app.add_typer(patterns_app, name="patterns")
except ImportError:
    pass  # patterns module not available


@app.command()
def enhance(
    cicd: Optional[str] = typer.Option(
        None,
        "--cicd",
        help="Add CI/CD pipeline (github or cloudbuild)",
    ),
    terraform: bool = typer.Option(
        False,
        "--terraform",
        help="Add Terraform modules",
    ),
    monitoring: bool = typer.Option(
        False,
        "--monitoring",
        help="Add monitoring configuration",
    ),
    docker: bool = typer.Option(
        False,
        "--docker",
        help="Add Dockerfile and docker-compose",
    ),
    harness: bool = typer.Option(
        False,
        "--harness",
        help="Add all harness components (filesystem tools, storage backends, middleware, checkpointing)",
    ),
    harness_tools: bool = typer.Option(
        False,
        "--harness-tools",
        help="Add just filesystem tools (includes backends and middleware)",
    ),
    harness_backends: bool = typer.Option(
        False,
        "--harness-backends",
        help="Add just storage backends",
    ),
    harness_middleware: bool = typer.Option(
        False,
        "--harness-middleware",
        help="Add just middleware components (includes backends)",
    ),
    harness_checkpointing: bool = typer.Option(
        False,
        "--harness-checkpointing",
        help="Add just checkpointing module",
    ),
    all_components: bool = typer.Option(
        False,
        "--all",
        help="Add all infrastructure components including harness",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview changes without applying",
    ),
    directory: Optional[Path] = typer.Option(
        None,
        "--dir",
        "-d",
        help="Project directory (default: current directory)",
    ),
) -> None:
    """Add infrastructure components to an existing project.

    Examples:
        # Preview all changes
        agent-starter enhance --all --dry-run

        # Add GitHub Actions CI/CD
        agent-starter enhance --cicd github

        # Add Terraform and Docker
        agent-starter enhance --terraform --docker

        # Add all harness components
        agent-starter enhance --harness

        # Add just filesystem tools
        agent-starter enhance --harness-tools

        # Add to specific directory
        agent-starter enhance --all --dir ./my-project
    """
    from cli.commands.enhance import run_enhance, CICDType

    project_dir = directory or Path.cwd()

    # Parse CI/CD type
    cicd_type = None
    if cicd:
        try:
            cicd_type = CICDType(cicd.lower())
        except ValueError:
            console.print(f"[red]Invalid CI/CD provider: {cicd}[/red]")
            console.print("[dim]Valid options: github, cloudbuild[/dim]")
            raise typer.Exit(1)

    run_enhance(
        project_dir=project_dir,
        cicd=cicd_type,
        terraform=terraform,
        monitoring=monitoring,
        docker=docker,
        harness=harness,
        harness_tools=harness_tools,
        harness_backends=harness_backends,
        harness_middleware=harness_middleware,
        harness_checkpointing=harness_checkpointing,
        all_components=all_components,
        dry_run=dry_run,
    )


@app.command()
def deploy(
    env: Environment = typer.Option(
        Environment.DEV,
        "--env",
        "-e",
        help="Deployment environment",
    ),
    auto_approve: bool = typer.Option(
        False,
        "--auto-approve",
        "-y",
        help="Skip confirmation prompts",
    ),
) -> None:
    """Deploy the agent to GCP."""
    console.print(f"[bold]Deploying to {env.value} environment...[/bold]")

    tf_dir = Path.cwd() / "infrastructure" / "terraform" / "environments" / env.value

    if not tf_dir.exists():
        console.print(f"[red]Terraform directory not found: {tf_dir}[/red]")
        raise typer.Exit(1)

    # Initialize Terraform
    console.print("[dim]Initializing Terraform...[/dim]")
    result = subprocess.run(
        ["terraform", "init"],
        cwd=tf_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Terraform init failed:[/red]\n{result.stderr}")
        raise typer.Exit(1)

    # Plan
    console.print("[dim]Planning changes...[/dim]")
    result = subprocess.run(
        ["terraform", "plan", "-out=tfplan"],
        cwd=tf_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Terraform plan failed:[/red]\n{result.stderr}")
        raise typer.Exit(1)

    console.print(result.stdout)

    # Confirm and apply
    if not auto_approve:
        confirmed = typer.confirm("Apply these changes?")
        if not confirmed:
            console.print("[yellow]Deployment cancelled.[/yellow]")
            raise typer.Exit(0)

    console.print("[dim]Applying changes...[/dim]")
    result = subprocess.run(
        ["terraform", "apply", "tfplan"],
        cwd=tf_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        console.print(f"[red]Terraform apply failed:[/red]\n{result.stderr}")
        raise typer.Exit(1)

    console.print(result.stdout)
    console.print(f"[bold green]Deployed to {env.value} successfully![/bold green]")


@app.command("setup-cicd")
def setup_cicd(
    provider: CICDProvider = typer.Option(
        CICDProvider.GITHUB,
        "--provider",
        "-p",
        help="CI/CD provider to use",
    ),
) -> None:
    """Set up CI/CD pipeline for the project."""
    console.print(f"[bold]Setting up {provider.value} CI/CD...[/bold]")

    cicd_source = Path.cwd() / "infrastructure" / "ci_cd"

    if provider == CICDProvider.GITHUB:
        dest = Path.cwd() / ".github" / "workflows"
        source = cicd_source / "github_actions"
    else:
        dest = Path.cwd()
        source = cicd_source / "cloud_build"

    if not source.exists():
        console.print(f"[red]CI/CD templates not found: {source}[/red]")
        raise typer.Exit(1)

    dest.mkdir(parents=True, exist_ok=True)

    for file in source.glob("*.yml" if provider == CICDProvider.GITHUB else "*.yaml"):
        shutil.copy(file, dest / file.name)
        console.print(f"  [dim]Created:[/dim] {dest / file.name}")

    console.print(f"[bold green]CI/CD setup complete![/bold green]")

    if provider == CICDProvider.GITHUB:
        console.print(
            "\n[dim]Configure the following secrets in GitHub:[/dim]\n"
            "  - GCP_PROJECT_ID\n"
            "  - GCP_WORKLOAD_IDENTITY_PROVIDER\n"
            "  - GCP_SERVICE_ACCOUNT"
        )


@app.command()
def version() -> None:
    """Show version information."""
    try:
        from cli import __version__
        console.print(f"langchain-agent-starter v{__version__}")
    except ImportError:
        console.print("langchain-agent-starter v0.2.0")


def _configure_project(
    path: Path,
    name: str,
    project_id: Optional[str],
    region: str,
    with_rag: bool,
    with_langsmith: bool,
    pattern: Pattern = Pattern.SINGLE,
    skills: bool = False,
    harness: bool = False,
    harness_config: Optional[dict] = None,
) -> None:
    """Configure the project with provided settings."""
    env_example = path / ".env.example"

    if harness_config is None:
        harness_config = {}

    if env_example.exists():
        content = env_example.read_text()
        content = content.replace("PROJECT_NAME=my-agent", f"PROJECT_NAME={name}")
        if project_id:
            content = content.replace("PROJECT_ID=your-project-id", f"PROJECT_ID={project_id}")
        content = content.replace("REGION=us-central1", f"REGION={region}")

        if not with_langsmith:
            content = content.replace("LANGSMITH_TRACING=true", "LANGSMITH_TRACING=false")

        # Add pattern configuration
        content += f"\n# Multi-agent configuration\n"
        content += f"AGENT_PATTERN={pattern.value}\n"
        if skills:
            content += "SKILLS_ENABLED=true\n"

        # Add harness configuration based on individual component selections
        any_harness = any(harness_config.values()) if harness_config else harness
        if any_harness:
            content += "\n# Harness configuration\n"
            content += f"HARNESS_ENABLED={str(harness).lower()}\n"

            # Filesystem tools
            fs_tools = harness_config.get("filesystem_tools", harness)
            content += f"FILESYSTEM_TOOLS_ENABLED={str(fs_tools).lower()}\n"

            # Storage backends
            storage = harness_config.get("storage_backends", harness)
            if storage:
                content += "STORAGE_BACKEND=filesystem\n"
                content += "WORKSPACE_PATH=./workspace\n"

            # Middleware
            middleware = harness_config.get("middleware", harness)
            content += f"MIDDLEWARE_ENABLED={str(middleware).lower()}\n"
            if middleware:
                content += "MAX_CONTEXT_TOKENS=128000\n"
                content += "SUMMARIZATION_THRESHOLD=0.85\n"

            # Checkpointing
            checkpointing = harness_config.get("checkpointing", False)
            content += f"CHECKPOINTING_ENABLED={str(checkpointing).lower()}\n"
            if checkpointing:
                content += "CHECKPOINTING_BACKEND=postgres\n"
                content += "# DATABASE_URL=postgresql://user:pass@localhost/db\n"

            # Subagents
            subagents = harness_config.get("subagents", harness)
            content += f"SUBAGENTS_ENABLED={str(subagents).lower()}\n"
            if subagents:
                content += "MAX_CONCURRENT_SUBAGENTS=10\n"
                content += "SUBAGENT_TIMEOUT=120\n"

        env_example.write_text(content)

    # Update terraform variables
    tfvars_files = list((path / "infrastructure" / "terraform" / "environments").rglob("*.tfvars"))
    for tfvars in tfvars_files:
        if tfvars.exists():
            content = tfvars.read_text()
            content = content.replace('project_name = "my-agent"', f'project_name = "{name}"')
            if project_id:
                content = content.replace(
                    'project_id = "your-project-id"',
                    f'project_id = "{project_id}"'
                )
            content = content.replace('region = "us-central1"', f'region = "{region}"')
            tfvars.write_text(content)

    # Create shared __init__.py
    shared_dir = path / "app" / "shared"
    if shared_dir.exists():
        (shared_dir / "__init__.py").write_text('"""Shared modules for multi-agent patterns."""\n')


if __name__ == "__main__":
    app()
