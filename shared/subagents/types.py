"""Sub-agent type definitions for parallel execution.

This module provides unified types for both simple and LLM-powered sub-agents,
consolidating patterns from code_review_agent and log_analysis_agent.
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Awaitable, Literal


class SkillLoadLevel(Enum):
    """Skill loading levels for progressive disclosure."""

    METADATA = "metadata"  # Just name, description, tags
    CORE = "core"          # Add instructions and examples
    FULL = "full"          # Add supplementary files and scripts


@dataclass
class SkillMetadata:
    """Skill metadata from YAML frontmatter.

    Attributes:
        name: Human-readable skill name
        description: Brief description of what the skill does
        version: Skill version (semver)
        tags: Categorization tags for filtering
        triggers: Keywords that trigger this skill
        priority: Priority when multiple skills match (higher = first)
        requires: List of required dependencies or capabilities
        author: Skill author
        subagent_prompt: System prompt for sub-agent
        tool_name: Name of the tool to use
        parallel: Can run in parallel with others
        input_type: Type of input (file_paths, log_paths, codebase_only)
        requires_codebase: Whether this skill needs codebase access
    """

    name: str
    description: str
    version: str = "1.0.0"
    tags: list[str] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)
    priority: int = 0
    requires: list[str] = field(default_factory=list)
    author: str = ""

    # Sub-agent specific
    subagent_prompt: str = ""
    tool_name: str = ""
    parallel: bool = True

    # Input configuration
    input_type: Literal["file_paths", "log_paths", "file_path", "codebase_only"] = "file_paths"
    requires_codebase: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SkillMetadata":
        """Create from parsed YAML dict."""
        return cls(
            name=data.get("name", "Unnamed Skill"),
            description=data.get("description", ""),
            version=data.get("version", "1.0.0"),
            tags=data.get("tags", []),
            triggers=data.get("triggers", []),
            priority=data.get("priority", 0),
            requires=data.get("requires", []),
            author=data.get("author", ""),
            subagent_prompt=data.get("subagent_prompt", ""),
            tool_name=data.get("tool_name", ""),
            parallel=data.get("parallel", True),
            input_type=data.get("input_type", "file_paths"),
            requires_codebase=data.get("requires_codebase", False),
        )


@dataclass
class Skill:
    """A skill that can spawn a sub-agent.

    Skills extend agent capabilities with:
    - Instructions: Guidance on when and how to use the skill
    - Examples: Sample interactions demonstrating skill usage
    - Tool functions: Async callables for execution

    Attributes:
        id: Unique skill identifier (directory name)
        path: Path to skill directory
        metadata: Parsed YAML frontmatter
        instructions: Main skill instructions (from SKILL.md body)
        examples: Usage examples
        load_level: Current loading level
        tool_func: The actual async tool function to execute
    """

    id: str
    path: Path
    metadata: SkillMetadata
    instructions: str = ""
    examples: list[str] = field(default_factory=list)
    load_level: SkillLoadLevel = SkillLoadLevel.METADATA

    # The actual tool function to execute
    tool_func: Callable[..., Awaitable[str]] | None = None

    @property
    def name(self) -> str:
        """Get skill name from metadata."""
        return self.metadata.name

    @property
    def description(self) -> str:
        """Get skill description from metadata."""
        return self.metadata.description

    @property
    def tags(self) -> list[str]:
        """Get skill tags from metadata."""
        return self.metadata.tags

    def get_subagent_prompt(self) -> str:
        """Get the system prompt for the sub-agent."""
        parts = [
            f"You are a specialized {self.name} sub-agent.",
            "",
            self.metadata.description,
            "",
            "## Instructions",
            "",
            self.instructions or self.metadata.subagent_prompt,
        ]

        if self.examples:
            parts.extend([
                "",
                "## Examples",
                "",
            ])
            for i, example in enumerate(self.examples, 1):
                parts.append(f"**Example {i}:**")
                parts.append(example)
                parts.append("")

        return "\n".join(parts)

    def matches_trigger(self, text: str) -> bool:
        """Check if text matches any skill triggers.

        Args:
            text: Input text to check

        Returns:
            True if any trigger keyword is found in text
        """
        text_lower = text.lower()
        return any(
            trigger.lower() in text_lower
            for trigger in self.metadata.triggers
        )

    def to_prompt_section(self) -> str:
        """Convert skill to a prompt section."""
        lines = [
            f"### {self.metadata.name}",
            f"**Description:** {self.metadata.description}",
        ]

        if self.metadata.tags:
            lines.append(f"**Tags:** {', '.join(self.metadata.tags)}")

        if self.metadata.tool_name:
            lines.append(f"**Tool:** {self.metadata.tool_name}")

        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Skill(id='{self.id}', name='{self.name}')"


@dataclass
class SubAgentResult:
    """Result from a simple sub-agent execution.

    Attributes:
        skill_id: Unique identifier of the skill
        skill_name: Human-readable skill name
        success: Whether execution succeeded
        output: Output from the tool execution
        error: Error message if failed
        issues_found: Number of issues detected
        execution_time: Time taken in seconds
        metadata: Additional metadata
    """

    skill_id: str
    skill_name: str
    success: bool
    output: str = ""
    error: str = ""
    issues_found: int = 0
    execution_time: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        status = "success" if self.success else "failed"
        return f"SubAgentResult({self.skill_name}: {status}, issues={self.issues_found})"


@dataclass
class LLMSubAgentResult:
    """Result from an LLM-powered sub-agent execution.

    Extends SubAgentResult with LLM-specific metrics.

    Attributes:
        skill_id: Unique identifier of the skill
        skill_name: Human-readable skill name
        success: Whether execution succeeded
        analysis: LLM's analysis and insights
        raw_tool_output: Raw output from tool executions
        error: Error message if failed
        issues_found: Number of issues detected
        execution_time: Time taken in seconds
        llm_tokens_used: Total tokens used by LLM
        tool_calls_made: Number of tool invocations
        metadata: Additional metadata
    """

    skill_id: str
    skill_name: str
    success: bool
    analysis: str = ""
    raw_tool_output: str = ""
    error: str = ""
    issues_found: int = 0
    execution_time: float = 0.0
    llm_tokens_used: int = 0
    tool_calls_made: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        status = "success" if self.success else "failed"
        return f"LLMSubAgentResult({self.skill_name}: {status}, issues={self.issues_found})"
