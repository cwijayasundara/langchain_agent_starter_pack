"""Skill registry for managing and discovering skills.

The registry provides:
- Skill discovery and filtering
- Dynamic skill matching based on user input
- Prompt injection for adding skills to agents
- Priority-based skill selection
"""

from pathlib import Path
from typing import Iterator

import structlog

from shared.skills.types import Skill, SkillLoadLevel
from shared.skills.loader import SkillLoader

logger = structlog.get_logger(__name__)


class SkillRegistry:
    """Central registry for managing agent skills.

    The registry supports:
    - Multiple skill directories
    - Tag-based filtering
    - Trigger-based matching
    - Priority-based selection
    - Prompt injection

    Usage:
        registry = SkillRegistry()

        # Register skill directories
        registry.register_directory("./skills")
        registry.register_directory("./custom_skills")

        # Find matching skills
        matches = registry.find_matching("help me search the web")

        # Get skills for prompt injection
        prompt_section = registry.get_prompt_section(
            tags=["search", "web"],
            max_skills=5,
        )

        # Inject into agent prompt
        full_prompt = registry.inject_into_prompt(
            base_prompt,
            user_message,
        )
    """

    def __init__(self):
        """Initialize an empty registry."""
        self._loaders: list[SkillLoader] = []
        self._skills: dict[str, Skill] = {}

    def register_directory(
        self,
        directory: str | Path,
        level: SkillLoadLevel = SkillLoadLevel.METADATA,
    ) -> int:
        """Register a directory of skills.

        Args:
            directory: Path to skills directory
            level: Initial loading level

        Returns:
            Number of skills registered
        """
        loader = SkillLoader(directory)
        self._loaders.append(loader)

        skills = loader.load_all(level)
        for skill_id, skill in skills.items():
            # Avoid collisions with prefix
            full_id = f"{Path(directory).name}/{skill_id}"
            if skill_id in self._skills:
                self._skills[full_id] = skill
            else:
                self._skills[skill_id] = skill

        logger.info(
            "skills_registered",
            directory=str(directory),
            count=len(skills),
        )

        return len(skills)

    def register_skill(self, skill: Skill) -> None:
        """Register a single skill.

        Args:
            skill: Skill to register
        """
        self._skills[skill.id] = skill

    def get_skill(
        self,
        skill_id: str,
        level: SkillLoadLevel = SkillLoadLevel.CORE,
    ) -> Skill | None:
        """Get a skill by ID.

        Args:
            skill_id: Skill identifier
            level: Required loading level

        Returns:
            Skill if found and loaded to level
        """
        skill = self._skills.get(skill_id)

        if skill is None:
            return None

        # Upgrade if needed
        if skill.load_level.value < level.value:
            for loader in self._loaders:
                if skill.id in loader.list_skills():
                    skill = loader.upgrade_skill(skill, level)
                    self._skills[skill_id] = skill
                    break

        return skill

    def list_skills(
        self,
        tags: list[str] | None = None,
    ) -> list[Skill]:
        """List all registered skills.

        Args:
            tags: Filter by tags (optional)

        Returns:
            List of skills
        """
        skills = list(self._skills.values())

        if tags:
            skills = [
                s for s in skills
                if any(t in s.tags for t in tags)
            ]

        # Sort by priority (higher first)
        skills.sort(key=lambda s: s.metadata.priority, reverse=True)

        return skills

    def find_matching(
        self,
        text: str,
        max_results: int = 5,
    ) -> list[Skill]:
        """Find skills matching input text.

        Uses trigger keywords and fuzzy matching.

        Args:
            text: User input text
            max_results: Maximum number of results

        Returns:
            List of matching skills, sorted by relevance
        """
        matches: list[tuple[Skill, int]] = []

        text_lower = text.lower()

        for skill in self._skills.values():
            score = 0

            # Check triggers
            for trigger in skill.metadata.triggers:
                if trigger.lower() in text_lower:
                    score += 10

            # Check name
            if skill.name.lower() in text_lower:
                score += 5

            # Check tags
            for tag in skill.tags:
                if tag.lower() in text_lower:
                    score += 3

            # Check description keywords
            for word in skill.description.lower().split():
                if len(word) > 3 and word in text_lower:
                    score += 1

            if score > 0:
                # Add priority bonus
                score += skill.metadata.priority
                matches.append((skill, score))

        # Sort by score
        matches.sort(key=lambda x: x[1], reverse=True)

        return [m[0] for m in matches[:max_results]]

    def get_prompt_section(
        self,
        tags: list[str] | None = None,
        skill_ids: list[str] | None = None,
        max_skills: int = 10,
        include_instructions: bool = True,
    ) -> str:
        """Generate a prompt section with skill information.

        Args:
            tags: Filter by tags
            skill_ids: Specific skill IDs to include
            max_skills: Maximum number of skills
            include_instructions: Whether to include full instructions

        Returns:
            Formatted prompt section
        """
        if skill_ids:
            skills = [
                self.get_skill(sid, SkillLoadLevel.CORE)
                for sid in skill_ids
            ]
            skills = [s for s in skills if s is not None]
        else:
            skills = self.list_skills(tags)[:max_skills]

        if not skills:
            return ""

        lines = [
            "# Available Skills",
            "",
            "You have access to the following skills:",
            "",
        ]

        for skill in skills:
            if include_instructions:
                lines.append(skill.to_prompt_section())
            else:
                lines.append(f"- **{skill.name}**: {skill.description}")
            lines.append("")

        return "\n".join(lines)

    def inject_into_prompt(
        self,
        base_prompt: str,
        user_message: str | None = None,
        max_skills: int = 5,
        placeholder: str = "{{SKILLS}}",
    ) -> str:
        """Inject relevant skills into a prompt.

        If user_message is provided, selects skills matching the message.
        Otherwise, includes all skills up to max_skills.

        Args:
            base_prompt: Base prompt template
            user_message: User's input message (for matching)
            max_skills: Maximum skills to include
            placeholder: Placeholder to replace (or appends if not found)

        Returns:
            Prompt with skills injected
        """
        if user_message:
            skills = self.find_matching(user_message, max_skills)
            skill_ids = [s.id for s in skills]
            skill_section = self.get_prompt_section(skill_ids=skill_ids)
        else:
            skill_section = self.get_prompt_section(max_skills=max_skills)

        if placeholder in base_prompt:
            return base_prompt.replace(placeholder, skill_section)
        else:
            return f"{base_prompt}\n\n{skill_section}"

    def __iter__(self) -> Iterator[Skill]:
        """Iterate over all skills."""
        return iter(self._skills.values())

    def __len__(self) -> int:
        """Return number of registered skills."""
        return len(self._skills)

    def __contains__(self, skill_id: str) -> bool:
        """Check if skill is registered."""
        return skill_id in self._skills


# Global registry instance
_default_registry: SkillRegistry | None = None


def get_default_registry() -> SkillRegistry:
    """Get the default global skill registry.

    Returns:
        Global SkillRegistry instance
    """
    global _default_registry
    if _default_registry is None:
        _default_registry = SkillRegistry()
    return _default_registry


def register_skills(directory: str | Path) -> int:
    """Register skills from a directory into the default registry.

    Args:
        directory: Skills directory

    Returns:
        Number of skills registered
    """
    return get_default_registry().register_directory(directory)
