"""Enhance command - add infrastructure to existing projects."""

import shutil
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class CICDType(str, Enum):
    """CI/CD provider types."""
    GITHUB = "github"
    CLOUDBUILD = "cloudbuild"


@dataclass
class ProjectDetectionResult:
    """Results from project detection."""
    has_terraform: bool = False
    has_github_actions: bool = False
    has_cloudbuild: bool = False
    has_docker: bool = False
    has_docker_compose: bool = False
    has_monitoring: bool = False
    has_harness: bool = False
    has_requirements: bool = False
    has_pyproject: bool = False
    project_type: Optional[str] = None  # langchain, langgraph, deepagents
    detected_files: list = field(default_factory=list)


class ProjectDetector:
    """Analyzes existing project to detect infrastructure components."""

    def __init__(self, project_dir: Path):
        self.project_dir = project_dir

    def detect(self) -> ProjectDetectionResult:
        """Detect existing infrastructure in the project.

        Returns:
            ProjectDetectionResult with detection findings
        """
        result = ProjectDetectionResult()

        # Check for Terraform
        terraform_paths = [
            self.project_dir / "terraform",
            self.project_dir / "infrastructure" / "terraform",
            self.project_dir / "infra" / "terraform",
        ]
        for tf_path in terraform_paths:
            if tf_path.exists() and list(tf_path.glob("*.tf")):
                result.has_terraform = True
                result.detected_files.append(str(tf_path))
                break

        # Check for GitHub Actions
        github_workflows = self.project_dir / ".github" / "workflows"
        if github_workflows.exists() and list(github_workflows.glob("*.yml")):
            result.has_github_actions = True
            result.detected_files.append(str(github_workflows))

        # Check for Cloud Build
        cloudbuild_files = list(self.project_dir.glob("cloudbuild*.yaml"))
        if cloudbuild_files:
            result.has_cloudbuild = True
            result.detected_files.extend([str(f) for f in cloudbuild_files])

        # Check for Docker
        if (self.project_dir / "Dockerfile").exists():
            result.has_docker = True
            result.detected_files.append("Dockerfile")

        if (self.project_dir / "docker-compose.yml").exists() or \
           (self.project_dir / "docker-compose.yaml").exists():
            result.has_docker_compose = True
            result.detected_files.append("docker-compose.yml")

        # Check for monitoring
        monitoring_paths = [
            self.project_dir / "monitoring",
            self.project_dir / "infrastructure" / "monitoring",
            self.project_dir / "app" / "core" / "monitoring.py",
        ]
        for mon_path in monitoring_paths:
            if mon_path.exists():
                result.has_monitoring = True
                result.detected_files.append(str(mon_path))
                break

        # Check for harness
        harness_paths = [
            self.project_dir / "app" / "shared" / "harness",
            self.project_dir / "shared" / "harness",
        ]
        for harness_path in harness_paths:
            if harness_path.exists():
                result.has_harness = True
                result.detected_files.append(str(harness_path))
                break

        # Check for Python project files
        result.has_requirements = (self.project_dir / "requirements.txt").exists()
        result.has_pyproject = (self.project_dir / "pyproject.toml").exists()

        # Detect project type
        result.project_type = self._detect_project_type()

        return result

    def _detect_project_type(self) -> Optional[str]:
        """Detect the type of agent project.

        Returns:
            Project type string or None
        """
        # Check requirements.txt or pyproject.toml for dependencies
        req_file = self.project_dir / "requirements.txt"
        pyproject_file = self.project_dir / "pyproject.toml"

        content = ""
        if req_file.exists():
            content = req_file.read_text().lower()
        elif pyproject_file.exists():
            content = pyproject_file.read_text().lower()

        # Check for specific patterns
        app_dir = self.project_dir / "app"

        if "deepagents" in content or (app_dir / "agents" / "middleware").exists():
            return "deepagents"
        elif "langgraph" in content or (app_dir / "graphs").exists():
            return "langgraph"
        elif "langchain" in content:
            return "langchain"

        return None


def get_shared_dir() -> Path:
    """Get the shared infrastructure directory path."""
    return Path(__file__).parent.parent.parent / "shared"


def _add_terraform(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add Terraform modules to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    terraform_src = shared_dir / "terraform"
    terraform_dest = project_dir / "infrastructure" / "terraform"

    if not terraform_src.exists():
        console.print("[yellow]Terraform modules not found in shared directory[/yellow]")
        return []

    added_files = []

    if dry_run:
        # List files that would be added
        for tf_file in terraform_src.rglob("*"):
            if tf_file.is_file():
                rel_path = tf_file.relative_to(terraform_src)
                dest_path = terraform_dest / rel_path
                if not dest_path.exists():
                    added_files.append(f"infrastructure/terraform/{rel_path}")
    else:
        # Actually copy files
        terraform_dest.mkdir(parents=True, exist_ok=True)
        for item in terraform_src.iterdir():
            dest_item = terraform_dest / item.name
            if item.is_dir():
                if not dest_item.exists():
                    shutil.copytree(item, dest_item)
                    added_files.append(f"infrastructure/terraform/{item.name}/")
            else:
                if not dest_item.exists():
                    shutil.copy2(item, dest_item)
                    added_files.append(f"infrastructure/terraform/{item.name}")

    return added_files


def _add_cicd_github(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add GitHub Actions workflows to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    github_src = shared_dir / "ci_cd" / "github_actions"
    github_dest = project_dir / ".github" / "workflows"

    if not github_src.exists():
        console.print("[yellow]GitHub Actions templates not found[/yellow]")
        return []

    added_files = []

    if dry_run:
        for yml_file in github_src.glob("*.yml"):
            dest_file = github_dest / yml_file.name
            if not dest_file.exists():
                added_files.append(f".github/workflows/{yml_file.name}")
    else:
        github_dest.mkdir(parents=True, exist_ok=True)
        for yml_file in github_src.glob("*.yml"):
            dest_file = github_dest / yml_file.name
            if not dest_file.exists():
                shutil.copy2(yml_file, dest_file)
                added_files.append(f".github/workflows/{yml_file.name}")

    return added_files


def _add_cicd_cloudbuild(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add Cloud Build configuration to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    cloudbuild_src = shared_dir / "ci_cd" / "cloud_build"

    if not cloudbuild_src.exists():
        console.print("[yellow]Cloud Build templates not found[/yellow]")
        return []

    added_files = []

    if dry_run:
        for yaml_file in cloudbuild_src.glob("*.yaml"):
            dest_file = project_dir / yaml_file.name
            if not dest_file.exists():
                added_files.append(yaml_file.name)
    else:
        for yaml_file in cloudbuild_src.glob("*.yaml"):
            dest_file = project_dir / yaml_file.name
            if not dest_file.exists():
                shutil.copy2(yaml_file, dest_file)
                added_files.append(yaml_file.name)

    return added_files


def _add_monitoring(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add monitoring configuration to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()

    added_files = []

    # Add monitoring terraform module reference
    monitoring_tf_src = shared_dir / "terraform" / "modules" / "monitoring"
    if monitoring_tf_src.exists():
        monitoring_dest = project_dir / "infrastructure" / "terraform" / "modules" / "monitoring"
        if dry_run:
            if not monitoring_dest.exists():
                added_files.append("infrastructure/terraform/modules/monitoring/")
        else:
            if not monitoring_dest.exists():
                monitoring_dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(monitoring_tf_src, monitoring_dest)
                added_files.append("infrastructure/terraform/modules/monitoring/")

    # Add monitoring Python module
    monitoring_py_content = '''"""Cloud Monitoring integration for agent observability."""

import functools
import time
from typing import Any, Callable

import structlog
from google.cloud import monitoring_v3
from google.protobuf import timestamp_pb2

logger = structlog.get_logger(__name__)


class AgentMetrics:
    """Agent metrics collector for Cloud Monitoring."""

    def __init__(self, project_id: str, service_name: str = "agent-service"):
        self.project_id = project_id
        self.service_name = service_name
        self.client = monitoring_v3.MetricServiceClient()
        self.project_name = f"projects/{project_id}"

    def record_latency(self, operation: str, latency_ms: float) -> None:
        """Record operation latency metric.

        Args:
            operation: Name of the operation
            latency_ms: Latency in milliseconds
        """
        try:
            series = monitoring_v3.TimeSeries()
            series.metric.type = f"custom.googleapis.com/{self.service_name}/latency"
            series.metric.labels["operation"] = operation
            series.resource.type = "global"

            now = time.time()
            seconds = int(now)
            nanos = int((now - seconds) * 10 ** 9)

            interval = monitoring_v3.TimeInterval()
            interval.end_time.seconds = seconds
            interval.end_time.nanos = nanos

            point = monitoring_v3.Point()
            point.interval = interval
            point.value.double_value = latency_ms
            series.points.append(point)

            self.client.create_time_series(
                name=self.project_name,
                time_series=[series],
            )
        except Exception as e:
            logger.warning("Failed to record latency metric", error=str(e))

    def record_token_usage(self, model: str, input_tokens: int, output_tokens: int) -> None:
        """Record token usage metric.

        Args:
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
        """
        try:
            for token_type, count in [("input", input_tokens), ("output", output_tokens)]:
                series = monitoring_v3.TimeSeries()
                series.metric.type = f"custom.googleapis.com/{self.service_name}/tokens"
                series.metric.labels["model"] = model
                series.metric.labels["type"] = token_type
                series.resource.type = "global"

                now = time.time()
                interval = monitoring_v3.TimeInterval()
                interval.end_time.seconds = int(now)
                interval.end_time.nanos = int((now - int(now)) * 10 ** 9)

                point = monitoring_v3.Point()
                point.interval = interval
                point.value.int64_value = count
                series.points.append(point)

                self.client.create_time_series(
                    name=self.project_name,
                    time_series=[series],
                )
        except Exception as e:
            logger.warning("Failed to record token metric", error=str(e))


def track_latency(metrics: AgentMetrics, operation: str) -> Callable:
    """Decorator to track operation latency.

    Args:
        metrics: AgentMetrics instance
        operation: Operation name

    Returns:
        Decorated function
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                return await func(*args, **kwargs)
            finally:
                latency_ms = (time.time() - start) * 1000
                metrics.record_latency(operation, latency_ms)

        @functools.wraps(func)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.time()
            try:
                return func(*args, **kwargs)
            finally:
                latency_ms = (time.time() - start) * 1000
                metrics.record_latency(operation, latency_ms)

        import asyncio
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        return sync_wrapper

    return decorator
'''

    monitoring_py_dest = project_dir / "app" / "core" / "monitoring.py"
    if dry_run:
        if not monitoring_py_dest.exists():
            added_files.append("app/core/monitoring.py")
    else:
        if not monitoring_py_dest.exists():
            monitoring_py_dest.parent.mkdir(parents=True, exist_ok=True)
            monitoring_py_dest.write_text(monitoring_py_content)
            added_files.append("app/core/monitoring.py")

    return added_files


def _add_docker(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add Dockerfile and docker-compose.yml to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    added_files = []

    dockerfile_content = '''# Production Dockerfile for Agent Service
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd -m -u 1000 agent && chown -R agent:agent /app
USER agent

# Expose port
EXPOSE 8080

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \\
    CMD curl -f http://localhost:8080/health || exit 1

# Run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
'''

    docker_compose_content = '''version: '3.8'

services:
  agent:
    build: .
    ports:
      - "8080:8080"
    environment:
      - LLM_PROVIDER=${LLM_PROVIDER:-vertexai}
      - LLM_MODEL=${LLM_MODEL:-gemini-2.0-flash-exp}
      - GCP_PROJECT_ID=${GCP_PROJECT_ID}
      - LANGSMITH_TRACING=${LANGSMITH_TRACING:-false}
      - LANGSMITH_API_KEY=${LANGSMITH_API_KEY:-}
    volumes:
      - ./workspace:/app/workspace
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # Optional: PostgreSQL for LangGraph checkpointing
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_USER: agent
      POSTGRES_PASSWORD: agent
      POSTGRES_DB: agent
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data
    profiles:
      - with-db

volumes:
  postgres_data:
'''

    dockerfile_dest = project_dir / "Dockerfile"
    compose_dest = project_dir / "docker-compose.yml"

    if dry_run:
        if not dockerfile_dest.exists():
            added_files.append("Dockerfile")
        if not compose_dest.exists():
            added_files.append("docker-compose.yml")
    else:
        if not dockerfile_dest.exists():
            dockerfile_dest.write_text(dockerfile_content)
            added_files.append("Dockerfile")
        if not compose_dest.exists():
            compose_dest.write_text(docker_compose_content)
            added_files.append("docker-compose.yml")

    return added_files


def _add_harness(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add harness components to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    harness_src = shared_dir / "harness"
    harness_dest = project_dir / "app" / "shared" / "harness"

    if not harness_src.exists():
        console.print("[yellow]Harness module not found in shared directory[/yellow]")
        return []

    added_files = []

    if dry_run:
        for harness_file in harness_src.rglob("*"):
            if harness_file.is_file():
                rel_path = harness_file.relative_to(harness_src)
                dest_path = harness_dest / rel_path
                if not dest_path.exists():
                    added_files.append(f"app/shared/harness/{rel_path}")
    else:
        harness_dest.parent.mkdir(parents=True, exist_ok=True)
        if not harness_dest.exists():
            shutil.copytree(harness_src, harness_dest)
            added_files.append("app/shared/harness/")

    return added_files


def _add_harness_tools(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add just harness tools to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    added_files = []

    # We need backends + tools + middleware (tools depend on middleware)
    components = ["backends", "tools", "middleware"]

    for component in components:
        src = shared_dir / "harness" / component
        dest = project_dir / "app" / "shared" / "harness" / component

        if not src.exists():
            continue

        if dry_run:
            if not dest.exists():
                added_files.append(f"app/shared/harness/{component}/")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copytree(src, dest)
                added_files.append(f"app/shared/harness/{component}/")

    # Copy the harness __init__.py and config.py
    for file in ["__init__.py", "config.py"]:
        src = shared_dir / "harness" / file
        dest = project_dir / "app" / "shared" / "harness" / file

        if src.exists():
            if dry_run:
                if not dest.exists():
                    added_files.append(f"app/shared/harness/{file}")
            else:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    shutil.copy2(src, dest)
                    added_files.append(f"app/shared/harness/{file}")

    return added_files


def _add_harness_backends(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add just harness backends to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    src = shared_dir / "harness" / "backends"
    dest = project_dir / "app" / "shared" / "harness" / "backends"

    if not src.exists():
        console.print("[yellow]Backends module not found[/yellow]")
        return []

    added_files = []

    if dry_run:
        if not dest.exists():
            added_files.append("app/shared/harness/backends/")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copytree(src, dest)
            added_files.append("app/shared/harness/backends/")

    return added_files


def _add_harness_middleware(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add just harness middleware to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    added_files = []

    # Middleware needs backends
    for component in ["backends", "middleware"]:
        src = shared_dir / "harness" / component
        dest = project_dir / "app" / "shared" / "harness" / component

        if not src.exists():
            continue

        if dry_run:
            if not dest.exists():
                added_files.append(f"app/shared/harness/{component}/")
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copytree(src, dest)
                added_files.append(f"app/shared/harness/{component}/")

    return added_files


def _add_harness_checkpointing(project_dir: Path, dry_run: bool = False) -> list[str]:
    """Add just harness checkpointing to project.

    Args:
        project_dir: Project directory
        dry_run: If True, only show what would be added

    Returns:
        List of files that would be/were added
    """
    shared_dir = get_shared_dir()
    src = shared_dir / "harness" / "checkpointing"
    dest = project_dir / "app" / "shared" / "harness" / "checkpointing"

    if not src.exists():
        console.print("[yellow]Checkpointing module not found[/yellow]")
        return []

    added_files = []

    if dry_run:
        if not dest.exists():
            added_files.append("app/shared/harness/checkpointing/")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists():
            shutil.copytree(src, dest)
            added_files.append("app/shared/harness/checkpointing/")

    return added_files


def run_enhance(
    project_dir: Path,
    cicd: Optional[CICDType] = None,
    terraform: bool = False,
    monitoring: bool = False,
    docker: bool = False,
    harness: bool = False,
    harness_tools: bool = False,
    harness_backends: bool = False,
    harness_middleware: bool = False,
    harness_checkpointing: bool = False,
    all_components: bool = False,
    dry_run: bool = False,
) -> None:
    """Run the enhance command to add infrastructure to existing projects.

    Args:
        project_dir: Project directory to enhance
        cicd: CI/CD provider to add
        terraform: Add Terraform modules
        monitoring: Add monitoring configuration
        docker: Add Docker configuration
        all_components: Add all components
        dry_run: Preview without making changes
    """
    if not project_dir.exists():
        console.print(f"[red]Directory not found: {project_dir}[/red]")
        raise typer.Exit(1)

    # Detect existing infrastructure
    detector = ProjectDetector(project_dir)
    detection = detector.detect()

    # Display current state
    console.print(Panel.fit(
        f"[bold blue]Project Analysis[/bold blue]\n"
        f"[dim]Directory:[/dim] {project_dir}\n"
        f"[dim]Type:[/dim] {detection.project_type or 'Unknown'}",
        border_style="blue",
    ))

    # Show detection table
    table = Table(title="Current Infrastructure")
    table.add_column("Component", style="cyan")
    table.add_column("Status", style="white")

    table.add_row("Terraform", "✓ Found" if detection.has_terraform else "✗ Missing")
    table.add_row("GitHub Actions", "✓ Found" if detection.has_github_actions else "✗ Missing")
    table.add_row("Cloud Build", "✓ Found" if detection.has_cloudbuild else "✗ Missing")
    table.add_row("Dockerfile", "✓ Found" if detection.has_docker else "✗ Missing")
    table.add_row("docker-compose", "✓ Found" if detection.has_docker_compose else "✗ Missing")
    table.add_row("Monitoring", "✓ Found" if detection.has_monitoring else "✗ Missing")
    table.add_row("Harness", "✓ Found" if detection.has_harness else "✗ Missing")

    console.print(table)
    console.print()

    # Determine what to add
    if all_components:
        terraform = True
        cicd = cicd or CICDType.GITHUB
        monitoring = True
        docker = True
        harness = True

    # Check if nothing to do
    if not any([cicd, terraform, monitoring, docker, harness, harness_tools, harness_backends, harness_middleware, harness_checkpointing]):
        console.print("[yellow]No components specified. Use --help to see options.[/yellow]")
        console.print("[dim]Example: agent-starter enhance --all[/dim]")
        return

    # Preview or execute
    mode_label = "[bold yellow]DRY RUN[/bold yellow] - " if dry_run else ""
    console.print(f"\n{mode_label}[bold]Components to add:[/bold]")

    all_added_files = []

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        disable=dry_run,
    ) as progress:

        if terraform and not detection.has_terraform:
            task = progress.add_task("Adding Terraform modules...", total=None)
            files = _add_terraform(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if cicd == CICDType.GITHUB and not detection.has_github_actions:
            task = progress.add_task("Adding GitHub Actions...", total=None)
            files = _add_cicd_github(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if cicd == CICDType.CLOUDBUILD and not detection.has_cloudbuild:
            task = progress.add_task("Adding Cloud Build...", total=None)
            files = _add_cicd_cloudbuild(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if monitoring and not detection.has_monitoring:
            task = progress.add_task("Adding monitoring...", total=None)
            files = _add_monitoring(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if docker and not (detection.has_docker and detection.has_docker_compose):
            task = progress.add_task("Adding Docker configuration...", total=None)
            files = _add_docker(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        # Harness components
        if harness and not detection.has_harness:
            task = progress.add_task("Adding harness components...", total=None)
            files = _add_harness(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if harness_tools and not detection.has_harness:
            task = progress.add_task("Adding harness tools...", total=None)
            files = _add_harness_tools(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if harness_backends and not detection.has_harness:
            task = progress.add_task("Adding harness backends...", total=None)
            files = _add_harness_backends(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if harness_middleware and not detection.has_harness:
            task = progress.add_task("Adding harness middleware...", total=None)
            files = _add_harness_middleware(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

        if harness_checkpointing and not detection.has_harness:
            task = progress.add_task("Adding harness checkpointing...", total=None)
            files = _add_harness_checkpointing(project_dir, dry_run)
            all_added_files.extend(files)
            progress.update(task, completed=True)
            for f in files:
                console.print(f"  [green]+[/green] {f}")

    if not all_added_files:
        console.print("\n[yellow]All requested components already exist.[/yellow]")
        return

    # Summary
    console.print()
    if dry_run:
        console.print(Panel.fit(
            f"[bold yellow]Dry run complete[/bold yellow]\n\n"
            f"Would add {len(all_added_files)} file(s).\n\n"
            f"[dim]Run without --dry-run to apply changes.[/dim]",
            border_style="yellow",
        ))
    else:
        console.print(Panel.fit(
            f"[bold green]Enhancement complete![/bold green]\n\n"
            f"Added {len(all_added_files)} file(s) to your project.\n\n"
            f"[dim]Next steps:[/dim]\n"
            f"  1. Review the added files\n"
            f"  2. Configure environment variables\n"
            f"  3. Run: terraform init (if Terraform was added)",
            border_style="green",
        ))
