"""Skill type definitions.

Skills use progressive disclosure:
1. METADATA - Loads at startup (name, description, tags)
2. CORE - Loads when skill is relevant (instructions, examples)
3. FULL - Loads on demand (supplementary files, scripts)
"""

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any


class SkillLoadLevel(Enum):
    """Skill loading levels for progressive disclosure."""

    METADATA = "metadata"  # Just name, description, tags
    CORE = "core"          # Add instructions and examples
    FULL = "full"          # Add supplementary files and scripts


@dataclass
class SkillScript:
    """A bundled script within a skill.

    Scripts provide deterministic operations that the agent
    can execute for specific tasks.

    Attributes:
        name: Script filename
        path: Full path to script
        language: Programming language (python, bash, etc.)
        description: What the script does
        content: Script source code (loaded on demand)
    """

    name: str
    path: Path
    language: str = "python"
    description: str = ""
    content: str | None = None

    def load_content(self) -> str:
        """Load script content from disk."""
        if self.content is None:
            self.content = self.path.read_text()
        return self.content

    @classmethod
    def from_file(cls, path: Path) -> "SkillScript":
        """Create from a script file."""
        suffix_to_lang = {
            ".py": "python",
            ".sh": "bash",
            ".js": "javascript",
            ".ts": "typescript",
        }

        return cls(
            name=path.name,
            path=path,
            language=suffix_to_lang.get(path.suffix, "unknown"),
        )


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
    """

    name: str
    description: str
    version: str = "1.0.0"
    tags: list[str] = field(default_factory=list)
    triggers: list[str] = field(default_factory=list)
    priority: int = 0
    requires: list[str] = field(default_factory=list)
    author: str = ""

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
        )


@dataclass
class Skill:
    """A complete agent skill.

    Skills extend agent capabilities with:
    - Instructions: Guidance on when and how to use the skill
    - Examples: Sample interactions demonstrating skill usage
    - Scripts: Bundled code for deterministic operations
    - Supplementary files: Additional context or data

    Attributes:
        id: Unique skill identifier (directory name)
        path: Path to skill directory
        metadata: Parsed YAML frontmatter
        instructions: Main skill instructions (from SKILL.md body)
        examples: Usage examples
        scripts: Bundled executable scripts
        supplementary_files: Additional context files
        load_level: Current loading level
    """

    id: str
    path: Path
    metadata: SkillMetadata
    instructions: str = ""
    examples: list[str] = field(default_factory=list)
    scripts: list[SkillScript] = field(default_factory=list)
    supplementary_files: dict[str, str] = field(default_factory=dict)
    load_level: SkillLoadLevel = SkillLoadLevel.METADATA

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

    def get_instructions(self, include_examples: bool = True) -> str:
        """Get formatted skill instructions.

        Args:
            include_examples: Whether to include usage examples

        Returns:
            Formatted instructions string
        """
        parts = [
            f"## {self.metadata.name}",
            "",
            self.metadata.description,
            "",
            self.instructions,
        ]

        if include_examples and self.examples:
            parts.extend([
                "",
                "### Examples",
                "",
            ])
            for i, example in enumerate(self.examples, 1):
                parts.append(f"**Example {i}:**")
                parts.append(example)
                parts.append("")

        return "\n".join(parts)

    def get_script(self, name: str) -> SkillScript | None:
        """Get a bundled script by name.

        Args:
            name: Script filename

        Returns:
            Script if found, None otherwise
        """
        for script in self.scripts:
            if script.name == name:
                return script
        return None

    def to_prompt_section(self) -> str:
        """Convert skill to a prompt section.

        Returns:
            Formatted string for inclusion in agent prompt
        """
        lines = [
            f"### Skill: {self.metadata.name}",
            f"**Description:** {self.metadata.description}",
        ]

        if self.metadata.tags:
            lines.append(f"**Tags:** {', '.join(self.metadata.tags)}")

        if self.instructions:
            lines.append("")
            lines.append("**Instructions:**")
            lines.append(self.instructions)

        if self.scripts:
            lines.append("")
            lines.append("**Available Scripts:**")
            for script in self.scripts:
                lines.append(f"- `{script.name}` ({script.language}): {script.description}")

        return "\n".join(lines)

    def __repr__(self) -> str:
        return f"Skill(id='{self.id}', name='{self.name}', level={self.load_level.value})"
