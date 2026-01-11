"""LangChain Agent Starter Pack CLI - Main entry point."""

import os
import shutil
import subprocess
from enum import Enum
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

app = typer.Typer(
    name="langchain-starter",
    help="Ship AI Agents to Google Cloud in minutes. Production-ready templates with CI/CD and observability.",
    add_completion=False,
)
console = Console()


class Template(str, Enum):
    """Available agent templates."""

    LANGCHAIN_BASE = "langchain_base"
    LANGGRAPH_BASE = "langgraph_base"
    DEEPAGENTS_BASE = "deepagents_base"


class Environment(str, Enum):
    """Deployment environments."""

    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class CICDProvider(str, Enum):
    """CI/CD providers."""

    GITHUB = "github"
    CLOUDBUILD = "cloudbuild"


def get_templates_dir() -> Path:
    """Get the templates directory path."""
    return Path(__file__).parent.parent / "templates"


def get_shared_dir() -> Path:
    """Get the shared infrastructure directory path."""
    return Path(__file__).parent.parent / "shared"


@app.command()
def create(
    name: str = typer.Argument(..., help="Name of the new project"),
    template: Template = typer.Option(
        Template.LANGGRAPH_BASE,
        "--template",
        "-t",
        help="Template to use for the project",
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
    """Create a new agent project from a template."""
    console.print(
        Panel.fit(
            f"[bold blue]Creating new agent project:[/bold blue] {name}\n"
            f"[dim]Template: {template.value}[/dim]",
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

        # Update configuration
        task = progress.add_task("Configuring project...", total=None)
        _configure_project(
            output_path,
            name=name,
            project_id=project_id,
            region=region,
            with_rag=with_rag,
            with_langsmith=with_langsmith,
        )
        progress.update(task, completed=True)

    console.print()
    console.print(Panel.fit(
        f"[bold green]Project created successfully![/bold green]\n\n"
        f"[dim]Location:[/dim] {output_path}\n\n"
        f"[bold]Next steps:[/bold]\n"
        f"  1. cd {name}\n"
        f"  2. cp .env.example .env  [dim]# Configure environment[/dim]\n"
        f"  3. docker-compose up -d  [dim]# Start locally[/dim]\n"
        f"  4. langchain-starter deploy --env dev  [dim]# Deploy to GCP[/dim]",
        border_style="green",
    ))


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
    from cli import __version__
    console.print(f"langchain-agent-starter-pack v{__version__}")


def _configure_project(
    path: Path,
    name: str,
    project_id: Optional[str],
    region: str,
    with_rag: bool,
    with_langsmith: bool,
) -> None:
    """Configure the project with provided settings."""
    env_example = path / ".env.example"

    if env_example.exists():
        content = env_example.read_text()
        content = content.replace("PROJECT_NAME=my-agent", f"PROJECT_NAME={name}")
        if project_id:
            content = content.replace("PROJECT_ID=your-project-id", f"PROJECT_ID={project_id}")
        content = content.replace("REGION=us-central1", f"REGION={region}")

        if not with_langsmith:
            content = content.replace("LANGSMITH_TRACING=true", "LANGSMITH_TRACING=false")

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


if __name__ == "__main__":
    app()
