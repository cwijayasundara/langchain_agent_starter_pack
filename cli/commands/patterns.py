"""Pattern management commands for langchain-starter CLI.

Provides commands for listing and suggesting multi-agent patterns.
"""

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

# Add parent directory to path for shared imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from shared.patterns import (
    get_all_patterns,
    get_pattern,
    get_patterns_for_template,
    PatternComplexity,
    suggest_pattern_interactive,
)

patterns_app = typer.Typer(
    name="patterns",
    help="Multi-agent pattern management commands.",
    no_args_is_help=True,
)
console = Console()


@patterns_app.command("list")
def list_patterns(
    template: str = typer.Option(
        None,
        "--template",
        "-t",
        help="Filter patterns by compatible template",
    ),
    complexity: str = typer.Option(
        None,
        "--complexity",
        "-c",
        help="Filter by complexity (low, medium, high)",
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose",
        "-v",
        help="Show detailed pattern information",
    ),
) -> None:
    """List available multi-agent patterns."""
    # Get patterns
    if template:
        patterns = get_patterns_for_template(template)
        if not patterns:
            console.print(f"[yellow]No patterns found for template: {template}[/yellow]")
            console.print("[dim]Available templates: langchain_base, langgraph_base, deepagents_base[/dim]")
            raise typer.Exit(1)
    else:
        patterns = get_all_patterns()

    # Filter by complexity
    if complexity:
        try:
            complexity_level = PatternComplexity(complexity.lower())
            patterns = [p for p in patterns if p.complexity == complexity_level]
        except ValueError:
            console.print(f"[red]Invalid complexity level: {complexity}[/red]")
            console.print("[dim]Valid levels: low, medium, high[/dim]")
            raise typer.Exit(1)

    if not patterns:
        console.print("[yellow]No patterns match the specified filters.[/yellow]")
        raise typer.Exit(0)

    console.print()
    console.print(Panel.fit(
        "[bold blue]Multi-Agent Patterns[/bold blue]\n"
        "[dim]Choose a pattern based on your architecture needs[/dim]",
        border_style="blue",
    ))
    console.print()

    if verbose:
        _list_patterns_verbose(patterns)
    else:
        _list_patterns_table(patterns)


def _list_patterns_table(patterns: list) -> None:
    """Display patterns in a compact table."""
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("ID", style="green", width=12)
    table.add_column("Name", style="white", width=25)
    table.add_column("Complexity", style="yellow", width=10)
    table.add_column("Category", style="dim", width=15)
    table.add_column("Templates", style="dim", width=30)

    for pattern in patterns:
        table.add_row(
            pattern.id,
            pattern.name,
            pattern.complexity.value,
            pattern.category.value,
            ", ".join(pattern.templates),
        )

    console.print(table)
    console.print()
    console.print("[dim]Use --verbose for detailed information about each pattern.[/dim]")
    console.print("[dim]Use 'langchain-starter patterns suggest' to get recommendations.[/dim]")


def _list_patterns_verbose(patterns: list) -> None:
    """Display detailed pattern information."""
    for pattern in patterns:
        console.print(Panel(
            f"[bold]{pattern.name}[/bold] ({pattern.id})\n\n"
            f"[dim]Complexity:[/dim] {pattern.complexity.value}\n"
            f"[dim]Category:[/dim] {pattern.category.value}\n"
            f"[dim]Templates:[/dim] {', '.join(pattern.templates)}\n\n"
            f"{pattern.description}\n\n"
            f"[bold green]Use Cases:[/bold green]\n" +
            "\n".join(f"  • {uc}" for uc in pattern.use_cases[:4]) + "\n\n"
            f"[bold red]Anti-Patterns:[/bold red]\n" +
            "\n".join(f"  • {ap}" for ap in pattern.anti_patterns[:3]),
            title=f"[cyan]{pattern.id}[/cyan]",
            border_style="blue",
        ))
        console.print()


@patterns_app.command("suggest")
def suggest_pattern(
    requirements: str = typer.Argument(
        ...,
        help="Description of your requirements (e.g., 'parallel code analysis with multiple analyzers')",
    ),
    template: str = typer.Option(
        None,
        "--template",
        "-t",
        help="Preferred template",
    ),
    use_llm: bool = typer.Option(
        False,
        "--llm",
        help="Use LLM for intelligent suggestions (requires API key)",
    ),
) -> None:
    """Get pattern recommendations based on your requirements.

    Examples:
        langchain-starter patterns suggest "parallel code analysis"
        langchain-starter patterns suggest "customer support with departments" --template langgraph_base
        langchain-starter patterns suggest "safety-critical workflow" --llm
    """
    console.print()
    console.print(Panel.fit(
        f"[bold blue]Analyzing Requirements[/bold blue]\n"
        f"[dim]{requirements[:100]}{'...' if len(requirements) > 100 else ''}[/dim]",
        border_style="blue",
    ))
    console.print()

    if use_llm:
        _suggest_with_llm(requirements, template)
    else:
        _suggest_rule_based(requirements)


def _suggest_rule_based(requirements: str) -> None:
    """Suggest patterns using rule-based matching."""
    result = suggest_pattern_interactive(requirements)
    console.print(Markdown(result))

    console.print()
    console.print(Panel.fit(
        "[dim]This is a rule-based suggestion. For more intelligent recommendations,\n"
        "use the --llm flag with a configured API key.[/dim]",
        border_style="dim",
    ))


def _suggest_with_llm(requirements: str, template: str | None) -> None:
    """Suggest patterns using LLM (requires API key)."""
    try:
        import os
        from shared.patterns import PatternSuggesterAgent

        # Try to get an LLM
        llm = None

        if os.getenv("OPENAI_API_KEY"):
            try:
                from langchain_openai import ChatOpenAI
                llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.2)
            except ImportError:
                pass

        if llm is None and os.getenv("ANTHROPIC_API_KEY"):
            try:
                from langchain_anthropic import ChatAnthropic
                llm = ChatAnthropic(model="claude-3-haiku-20240307", temperature=0.2)
            except ImportError:
                pass

        if llm is None:
            console.print("[yellow]No LLM API key found. Falling back to rule-based suggestion.[/yellow]")
            console.print("[dim]Set OPENAI_API_KEY or ANTHROPIC_API_KEY for LLM suggestions.[/dim]")
            console.print()
            _suggest_rule_based(requirements)
            return

        import asyncio
        from rich.progress import Progress, SpinnerColumn, TextColumn

        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
        ) as progress:
            task = progress.add_task("Analyzing with LLM...", total=None)

            suggester = PatternSuggesterAgent(llm=llm)
            result = asyncio.run(
                suggester.suggest(requirements, template=template or "any")
            )
            progress.update(task, completed=True)

        # Display results
        console.print()
        console.print("[bold green]Recommendations:[/bold green]")
        console.print()

        for i, rec in enumerate(result.recommendations[:3], 1):
            confidence_color = "green" if rec.confidence > 0.7 else "yellow" if rec.confidence > 0.4 else "red"
            console.print(Panel(
                f"[bold]{rec.pattern.name}[/bold]\n\n"
                f"[dim]Confidence:[/dim] [{confidence_color}]{rec.confidence:.0%}[/{confidence_color}]\n"
                f"[dim]Complexity:[/dim] {rec.pattern.complexity.value}\n\n"
                f"[bold]Rationale:[/bold]\n{rec.rationale}\n\n"
                f"[bold]Use with:[/bold]\n"
                f"  langchain-starter create my-app --template {rec.pattern.templates[0]} --pattern {rec.pattern.id}",
                title=f"[cyan]#{i} Recommendation[/cyan]",
                border_style="green" if i == 1 else "blue",
            ))
            console.print()

        if result.clarifying_questions:
            console.print("[bold yellow]Clarifying Questions:[/bold yellow]")
            for q in result.clarifying_questions:
                console.print(f"  • {q}")

    except ImportError as e:
        console.print(f"[red]Missing dependency for LLM suggestion: {e}[/red]")
        console.print("[dim]Install langchain-openai or langchain-anthropic[/dim]")
        _suggest_rule_based(requirements)


@patterns_app.command("show")
def show_pattern(
    pattern_id: str = typer.Argument(
        ...,
        help="Pattern ID to show (e.g., 'supervisor', 'parallel')",
    ),
) -> None:
    """Show detailed information about a specific pattern."""
    pattern = get_pattern(pattern_id)

    if pattern is None:
        console.print(f"[red]Pattern not found: {pattern_id}[/red]")
        console.print()
        console.print("[dim]Available patterns:[/dim]")
        for p in get_all_patterns():
            console.print(f"  • {p.id}")
        raise typer.Exit(1)

    console.print()
    console.print(Panel(
        f"[bold]{pattern.name}[/bold]\n\n"
        f"{pattern.description}\n\n"
        f"[bold cyan]Metadata[/bold cyan]\n"
        f"  [dim]ID:[/dim] {pattern.id}\n"
        f"  [dim]Category:[/dim] {pattern.category.value}\n"
        f"  [dim]Complexity:[/dim] {pattern.complexity.value}\n"
        f"  [dim]Templates:[/dim] {', '.join(pattern.templates)}\n\n"
        f"[bold green]Use Cases[/bold green]\n" +
        "\n".join(f"  • {uc}" for uc in pattern.use_cases) + "\n\n"
        f"[bold red]Anti-Patterns (When NOT to Use)[/bold red]\n" +
        "\n".join(f"  • {ap}" for ap in pattern.anti_patterns) + "\n\n"
        f"[bold yellow]Required Components[/bold yellow]\n" +
        "\n".join(f"  • {c}" for c in pattern.required_components) + "\n\n"
        f"[bold magenta]Example Applications[/bold magenta]\n" +
        "\n".join(f"  • {ea}" for ea in pattern.example_apps),
        title=f"[bold blue]{pattern.name}[/bold blue]",
        border_style="blue",
    ))

    console.print()
    console.print("[dim]Create a project with this pattern:[/dim]")
    console.print(f"  langchain-starter create my-app --template {pattern.templates[0]} --pattern {pattern.id}")


if __name__ == "__main__":
    patterns_app()
