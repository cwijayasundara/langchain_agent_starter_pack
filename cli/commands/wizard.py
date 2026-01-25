"""Interactive wizard for project creation."""

import re
from dataclasses import dataclass
from typing import Optional

import questionary
from rich.console import Console
from rich.panel import Panel

console = Console()

# ASCII banner for wizard
BANNER = """
╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║     █████╗  ██████╗ ███████╗███╗   ██╗████████╗                   ║
║    ██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝                   ║
║    ███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║                      ║
║    ██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║                      ║
║    ██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║                      ║
║    ╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝                      ║
║                                                                   ║
║    ███████╗████████╗ █████╗ ██████╗ ████████╗███████╗██████╗      ║
║    ██╔════╝╚══██╔══╝██╔══██╗██╔══██╗╚══██╔══╝██╔════╝██╔══██╗     ║
║    ███████╗   ██║   ███████║██████╔╝   ██║   █████╗  ██████╔╝     ║
║    ╚════██║   ██║   ██╔══██║██╔══██╗   ██║   ██╔══╝  ██╔══██╗     ║
║    ███████║   ██║   ██║  ██║██║  ██║   ██║   ███████╗██║  ██║     ║
║    ╚══════╝   ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   ╚══════╝╚═╝  ╚═╝     ║
║                                                                   ║
║    Ship AI Agents to Google Cloud in minutes                      ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝
"""

# Template descriptions
TEMPLATES = {
    "langchain_base": {
        "name": "LangChain ReAct Agent",
        "description": "Traditional ReAct agent with middleware, multi-provider LLM, and RAG support",
        "features": ["Middleware pipeline", "Multi-provider LLM", "Vertex AI Search RAG"],
    },
    "langgraph_base": {
        "name": "LangGraph Stateful Agent",
        "description": "Graph-based agent with state persistence and advanced multi-agent patterns",
        "features": ["StateGraph workflows", "PostgreSQL checkpointing", "Streaming", "Multi-agent patterns"],
    },
    "deepagents_base": {
        "name": "DeepAgents Autonomous Agent",
        "description": "Batteries-included framework for long-running autonomous agents",
        "features": ["Task planning", "Context summarization", "Filesystem backends", "Parallel execution"],
    },
}

# Pattern descriptions
PATTERNS = {
    "single": {
        "name": "Single Agent",
        "description": "Traditional ReAct + Tools pattern",
        "compatible": ["langchain_base", "langgraph_base"],
    },
    "supervisor": {
        "name": "Supervisor Pattern",
        "description": "Central coordinator routes tasks to specialized workers",
        "compatible": ["langgraph_base", "deepagents_base"],
    },
    "parallel": {
        "name": "Parallel Swarm",
        "description": "Concurrent execution with semaphore-controlled parallelism",
        "compatible": ["deepagents_base", "langgraph_base"],
    },
    "hierarchical": {
        "name": "Hierarchical Pattern",
        "description": "Multi-level supervisor hierarchy for complex organizations",
        "compatible": ["langgraph_base"],
    },
    "network": {
        "name": "Network/A2A Pattern",
        "description": "Peer-to-peer Agent-to-Agent protocol communication",
        "compatible": ["langgraph_base", "langchain_base", "deepagents_base"],
    },
    "human-in-loop": {
        "name": "Human-in-the-Loop",
        "description": "Human approval gates for critical decisions",
        "compatible": ["langgraph_base"],
    },
}

# GCP regions
GCP_REGIONS = [
    "us-central1",
    "us-east1",
    "us-west1",
    "europe-west1",
    "europe-west2",
    "asia-east1",
    "asia-northeast1",
    "australia-southeast1",
]


@dataclass
class WizardConfig:
    """Configuration from wizard."""
    name: str
    template: str
    pattern: str
    skills: bool
    a2a: bool
    monitoring: bool
    project_id: Optional[str]
    region: str
    with_rag: bool
    with_langsmith: bool
    # Harness components
    harness_filesystem_tools: bool = False
    harness_storage_backends: bool = False
    harness_middleware: bool = False
    harness_checkpointing: bool = False
    harness_subagents: bool = False


# Harness component descriptions
HARNESS_COMPONENTS = {
    "filesystem_tools": {
        "name": "Filesystem Tools",
        "description": "ls, read, write, edit, glob, grep tools for agents",
    },
    "storage_backends": {
        "name": "Storage Backends",
        "description": "State, Filesystem, GCS, Composite storage backends",
    },
    "middleware": {
        "name": "Middleware Stack",
        "description": "Todo list, summarization, filesystem eviction middleware",
    },
    "checkpointing": {
        "name": "PostgreSQL Checkpointing",
        "description": "State persistence with PostgreSQL",
    },
    "subagents": {
        "name": "Subagent Framework",
        "description": "Parallel execution with SubAgent orchestration",
    },
}


def validate_project_name(name: str) -> bool | str:
    """Validate project name.

    Args:
        name: Project name to validate

    Returns:
        True if valid, error message if invalid
    """
    if not name:
        return "Project name cannot be empty"

    if not re.match(r'^[a-z][a-z0-9_-]*$', name):
        return "Project name must start with lowercase letter and contain only lowercase letters, numbers, hyphens, and underscores"

    if len(name) < 2:
        return "Project name must be at least 2 characters"

    if len(name) > 63:
        return "Project name must be 63 characters or less"

    return True


def run_interactive_wizard() -> Optional[dict]:
    """Run the interactive project creation wizard.

    Returns:
        Configuration dictionary or None if cancelled
    """
    # Check if running in interactive terminal
    import sys
    if not sys.stdin.isatty():
        console.print("[red]Error: Interactive wizard requires a terminal.[/red]")
        console.print()
        console.print("[dim]Use command-line arguments instead:[/dim]")
        console.print("  agent-starter create my-app --template langgraph_base")
        console.print("  agent-starter create my-app --template langgraph_base --pattern supervisor")
        console.print()
        console.print("[dim]Or use uvx with a real terminal:[/dim]")
        console.print("  uvx langchain-agent-starter create")
        console.print()
        console.print("[dim]Run 'agent-starter create --help' for all options.[/dim]")
        return None

    # Display banner
    console.print(BANNER, style="cyan")
    console.print()

    # Custom questionary style
    custom_style = questionary.Style([
        ('qmark', 'fg:cyan bold'),
        ('question', 'fg:white bold'),
        ('answer', 'fg:green bold'),
        ('pointer', 'fg:cyan bold'),
        ('highlighted', 'fg:cyan bold'),
        ('selected', 'fg:green'),
        ('separator', 'fg:gray'),
        ('instruction', 'fg:gray'),
    ])

    try:
        # 1. Project name
        name = questionary.text(
            "What is your project name?",
            validate=validate_project_name,
            style=custom_style,
        ).ask()

        if name is None:
            return None

        # 2. Template selection
        template_choices = [
            questionary.Choice(
                title=f"{info['name']} - {info['description']}",
                value=key,
            )
            for key, info in TEMPLATES.items()
        ]

        template = questionary.select(
            "Select a template (↑↓ arrows, Enter to select):",
            choices=template_choices,
            style=custom_style,
        ).ask()

        if template is None:
            return None

        # Show template features
        console.print(f"\n[dim]Features: {', '.join(TEMPLATES[template]['features'])}[/dim]\n")

        # 3. Pattern selection (filtered by template compatibility)
        compatible_patterns = {
            k: v for k, v in PATTERNS.items()
            if template in v["compatible"]
        }

        pattern_choices = [
            questionary.Choice(
                title=f"{info['name']} - {info['description']}",
                value=key,
            )
            for key, info in compatible_patterns.items()
        ]

        pattern = questionary.select(
            "Select a multi-agent pattern (↑↓ arrows, Enter to select):",
            choices=pattern_choices,
            style=custom_style,
        ).ask()

        if pattern is None:
            return None

        # 4. Optional features (checkboxes)
        feature_choices = [
            questionary.Choice(title="Skills Framework - Sub-agent execution with SKILL.md definitions", value="skills"),
            questionary.Choice(title="A2A Protocol - Agent-to-Agent communication", value="a2a"),
            questionary.Choice(title="Enhanced Monitoring - Cloud Monitoring dashboards and alerts", value="monitoring"),
        ]

        features = questionary.checkbox(
            "Select optional features (↑↓ arrows, Space to toggle, Enter to confirm):",
            choices=feature_choices,
            style=custom_style,
        ).ask()

        if features is None:
            return None

        # 5. Harness components (with template-aware defaults)
        console.print("\n[bold]Harness Components[/bold]")
        console.print("[dim]Infrastructure for production agents (storage, middleware, tools)[/dim]\n")

        # Set defaults based on template
        # deepagents_base: all enabled by default
        # langgraph_base: checkpointing enabled by default
        # langchain_base: all disabled by default
        default_harness = []
        if template == "deepagents_base":
            default_harness = ["filesystem_tools", "storage_backends", "middleware", "subagents"]
        elif template == "langgraph_base":
            default_harness = ["checkpointing"]

        harness_choices = [
            questionary.Choice(
                title=f"{HARNESS_COMPONENTS['filesystem_tools']['name']} - {HARNESS_COMPONENTS['filesystem_tools']['description']}",
                value="filesystem_tools",
                checked="filesystem_tools" in default_harness,
            ),
            questionary.Choice(
                title=f"{HARNESS_COMPONENTS['storage_backends']['name']} - {HARNESS_COMPONENTS['storage_backends']['description']}",
                value="storage_backends",
                checked="storage_backends" in default_harness,
            ),
            questionary.Choice(
                title=f"{HARNESS_COMPONENTS['middleware']['name']} - {HARNESS_COMPONENTS['middleware']['description']}",
                value="middleware",
                checked="middleware" in default_harness,
            ),
            questionary.Choice(
                title=f"{HARNESS_COMPONENTS['checkpointing']['name']} - {HARNESS_COMPONENTS['checkpointing']['description']}",
                value="checkpointing",
                checked="checkpointing" in default_harness,
            ),
            questionary.Choice(
                title=f"{HARNESS_COMPONENTS['subagents']['name']} - {HARNESS_COMPONENTS['subagents']['description']}",
                value="subagents",
                checked="subagents" in default_harness,
            ),
        ]

        harness_selection = questionary.checkbox(
            "Select harness components (↑↓ arrows, Space to toggle, Enter to confirm):",
            choices=harness_choices,
            style=custom_style,
        ).ask()

        if harness_selection is None:
            return None

        # 6. GCP Configuration
        console.print("\n[bold]GCP Configuration[/bold]")

        project_id = questionary.text(
            "GCP Project ID (leave empty to configure later):",
            style=custom_style,
        ).ask()

        if project_id is None:
            return None

        project_id = project_id.strip() or None

        region = questionary.select(
            "Select GCP region (↑↓ arrows, Enter to select):",
            choices=GCP_REGIONS,
            default="us-central1",
            style=custom_style,
        ).ask()

        if region is None:
            return None

        # 7. Integration options
        with_rag = questionary.confirm(
            "Include Vertex AI Search RAG integration?",
            default=True,
            style=custom_style,
        ).ask()

        if with_rag is None:
            return None

        with_langsmith = questionary.confirm(
            "Include LangSmith tracing integration?",
            default=True,
            style=custom_style,
        ).ask()

        if with_langsmith is None:
            return None

        # 8. Confirmation summary
        skills_enabled = "skills" in features
        a2a_enabled = "a2a" in features
        monitoring_enabled = "monitoring" in features

        # Harness component flags
        harness_filesystem_tools = "filesystem_tools" in harness_selection
        harness_storage_backends = "storage_backends" in harness_selection
        harness_middleware = "middleware" in harness_selection
        harness_checkpointing = "checkpointing" in harness_selection
        harness_subagents = "subagents" in harness_selection
        harness_any = bool(harness_selection)

        summary = f"""
[bold cyan]Project Configuration Summary[/bold cyan]

  [bold]Name:[/bold] {name}
  [bold]Template:[/bold] {TEMPLATES[template]['name']}
  [bold]Pattern:[/bold] {PATTERNS[pattern]['name']}

  [bold]Features:[/bold]
    • Skills Framework: {'✓' if skills_enabled else '✗'}
    • A2A Protocol: {'✓' if a2a_enabled else '✗'}
    • Enhanced Monitoring: {'✓' if monitoring_enabled else '✗'}

  [bold]Harness Components:[/bold]
    • Filesystem Tools: {'✓' if harness_filesystem_tools else '✗'}
    • Storage Backends: {'✓' if harness_storage_backends else '✗'}
    • Middleware Stack: {'✓' if harness_middleware else '✗'}
    • PostgreSQL Checkpointing: {'✓' if harness_checkpointing else '✗'}
    • Subagent Framework: {'✓' if harness_subagents else '✗'}

  [bold]GCP:[/bold]
    • Project ID: {project_id or '(configure later)'}
    • Region: {region}

  [bold]Integrations:[/bold]
    • Vertex AI Search RAG: {'✓' if with_rag else '✗'}
    • LangSmith Tracing: {'✓' if with_langsmith else '✗'}
"""
        console.print(Panel(summary, border_style="cyan"))

        confirmed = questionary.confirm(
            "Create project with these settings?",
            default=True,
            style=custom_style,
        ).ask()

        if not confirmed:
            console.print("[yellow]Project creation cancelled.[/yellow]")
            return None

        # Return configuration
        return {
            "name": name,
            "template": template,
            "pattern": pattern,
            "skills": skills_enabled,
            "a2a": a2a_enabled,
            "monitoring": monitoring_enabled,
            "project_id": project_id,
            "region": region,
            "with_rag": with_rag,
            "with_langsmith": with_langsmith,
            # Harness components
            "harness": harness_any,
            "harness_filesystem_tools": harness_filesystem_tools,
            "harness_storage_backends": harness_storage_backends,
            "harness_middleware": harness_middleware,
            "harness_checkpointing": harness_checkpointing,
            "harness_subagents": harness_subagents,
        }

    except KeyboardInterrupt:
        console.print("\n[yellow]Project creation cancelled.[/yellow]")
        return None
