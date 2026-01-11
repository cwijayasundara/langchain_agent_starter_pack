"""Skill loader for parsing and loading skills from directories.

Skills are stored as directories containing:
- SKILL.md - Main skill file with YAML frontmatter
- scripts/ - Optional bundled scripts
- *.md - Optional supplementary documentation
"""

import re
from pathlib import Path

import yaml
import structlog

from shared.skills.types import (
    Skill,
    SkillMetadata,
    SkillScript,
    SkillLoadLevel,
)

logger = structlog.get_logger(__name__)

# Regex for YAML frontmatter
FRONTMATTER_PATTERN = re.compile(
    r"^---\s*\n(.*?)\n---\s*\n",
    re.DOTALL
)

# Regex for example blocks
EXAMPLE_PATTERN = re.compile(
    r"```example\s*\n(.*?)```",
    re.DOTALL
)


class SkillLoader:
    """Loads skills from directories.

    Supports progressive disclosure:
    - METADATA: Just parse frontmatter (fast, for filtering)
    - CORE: Parse full SKILL.md including instructions
    - FULL: Load all supplementary files and scripts

    Usage:
        loader = SkillLoader("./skills")

        # Load metadata only (fast)
        skills = loader.load_all(level=SkillLoadLevel.METADATA)

        # Load specific skill fully
        skill = loader.load_skill("web_search", level=SkillLoadLevel.FULL)

        # Upgrade skill loading level
        loader.upgrade_skill(skill, SkillLoadLevel.FULL)
    """

    def __init__(self, skills_dir: str | Path):
        """Initialize loader.

        Args:
            skills_dir: Directory containing skill folders
        """
        self.skills_dir = Path(skills_dir)
        self._cache: dict[str, Skill] = {}

    def list_skills(self) -> list[str]:
        """List available skill IDs.

        Returns:
            List of skill directory names
        """
        if not self.skills_dir.exists():
            return []

        return [
            d.name
            for d in self.skills_dir.iterdir()
            if d.is_dir() and (d / "SKILL.md").exists()
        ]

    def load_skill(
        self,
        skill_id: str,
        level: SkillLoadLevel = SkillLoadLevel.CORE,
    ) -> Skill | None:
        """Load a single skill.

        Args:
            skill_id: Skill directory name
            level: Loading level

        Returns:
            Loaded skill or None if not found
        """
        skill_path = self.skills_dir / skill_id
        skill_file = skill_path / "SKILL.md"

        if not skill_file.exists():
            logger.warning("skill_not_found", skill_id=skill_id)
            return None

        # Check cache
        if skill_id in self._cache:
            cached = self._cache[skill_id]
            if cached.load_level.value >= level.value:
                return cached
            # Need to upgrade
            return self._upgrade_skill(cached, level)

        try:
            skill = self._parse_skill(skill_id, skill_path, level)
            self._cache[skill_id] = skill
            logger.debug(
                "skill_loaded",
                skill_id=skill_id,
                level=level.value,
            )
            return skill

        except Exception as e:
            logger.error(
                "skill_load_failed",
                skill_id=skill_id,
                error=str(e),
            )
            return None

    def load_all(
        self,
        level: SkillLoadLevel = SkillLoadLevel.METADATA,
        tags: list[str] | None = None,
    ) -> dict[str, Skill]:
        """Load all skills.

        Args:
            level: Loading level for all skills
            tags: Filter by tags (if provided)

        Returns:
            Dict of skill_id -> Skill
        """
        skills = {}

        for skill_id in self.list_skills():
            skill = self.load_skill(skill_id, level)
            if skill is None:
                continue

            # Filter by tags
            if tags and not any(t in skill.tags for t in tags):
                continue

            skills[skill_id] = skill

        logger.info(
            "skills_loaded",
            count=len(skills),
            level=level.value,
        )

        return skills

    def upgrade_skill(
        self,
        skill: Skill,
        level: SkillLoadLevel,
    ) -> Skill:
        """Upgrade a skill to a higher loading level.

        Args:
            skill: Skill to upgrade
            level: Target loading level

        Returns:
            Upgraded skill
        """
        if skill.load_level.value >= level.value:
            return skill

        return self._upgrade_skill(skill, level)

    def _parse_skill(
        self,
        skill_id: str,
        skill_path: Path,
        level: SkillLoadLevel,
    ) -> Skill:
        """Parse a skill from its directory.

        Args:
            skill_id: Skill identifier
            skill_path: Path to skill directory
            level: Loading level

        Returns:
            Parsed skill
        """
        skill_file = skill_path / "SKILL.md"
        content = skill_file.read_text()

        # Parse frontmatter
        metadata = self._parse_frontmatter(content)

        skill = Skill(
            id=skill_id,
            path=skill_path,
            metadata=metadata,
            load_level=SkillLoadLevel.METADATA,
        )

        # Load core content if requested
        if level.value >= SkillLoadLevel.CORE.value:
            self._load_core(skill, content)

        # Load full content if requested
        if level.value >= SkillLoadLevel.FULL.value:
            self._load_full(skill)

        return skill

    def _parse_frontmatter(self, content: str) -> SkillMetadata:
        """Parse YAML frontmatter from content.

        Args:
            content: Full file content

        Returns:
            Parsed metadata
        """
        match = FRONTMATTER_PATTERN.match(content)

        if not match:
            return SkillMetadata(name="Unnamed", description="")

        try:
            data = yaml.safe_load(match.group(1))
            return SkillMetadata.from_dict(data or {})
        except yaml.YAMLError as e:
            logger.warning("frontmatter_parse_error", error=str(e))
            return SkillMetadata(name="Unnamed", description="")

    def _load_core(self, skill: Skill, content: str) -> None:
        """Load core skill content (instructions, examples).

        Args:
            skill: Skill to update
            content: Full SKILL.md content
        """
        # Remove frontmatter
        body = FRONTMATTER_PATTERN.sub("", content).strip()

        # Extract examples
        examples = EXAMPLE_PATTERN.findall(body)
        skill.examples = [ex.strip() for ex in examples]

        # Remove examples from body to get instructions
        instructions = EXAMPLE_PATTERN.sub("", body).strip()
        skill.instructions = instructions

        skill.load_level = SkillLoadLevel.CORE

    def _load_full(self, skill: Skill) -> None:
        """Load full skill content (scripts, supplementary files).

        Args:
            skill: Skill to update
        """
        # Load scripts
        scripts_dir = skill.path / "scripts"
        if scripts_dir.exists():
            for script_file in scripts_dir.iterdir():
                if script_file.is_file() and script_file.suffix in (".py", ".sh", ".js", ".ts"):
                    script = SkillScript.from_file(script_file)
                    # Try to extract description from first comment
                    script.content = script_file.read_text()
                    if script.content.startswith("#"):
                        first_line = script.content.split("\n")[0]
                        script.description = first_line.lstrip("# ").strip()
                    skill.scripts.append(script)

        # Load supplementary files
        for md_file in skill.path.glob("*.md"):
            if md_file.name != "SKILL.md":
                skill.supplementary_files[md_file.name] = md_file.read_text()

        skill.load_level = SkillLoadLevel.FULL

    def _upgrade_skill(
        self,
        skill: Skill,
        target_level: SkillLoadLevel,
    ) -> Skill:
        """Upgrade a skill to a higher loading level.

        Args:
            skill: Skill to upgrade
            target_level: Target level

        Returns:
            Upgraded skill
        """
        current = skill.load_level.value
        target = target_level.value

        if current < SkillLoadLevel.CORE.value <= target:
            content = (skill.path / "SKILL.md").read_text()
            self._load_core(skill, content)

        if current < SkillLoadLevel.FULL.value <= target:
            self._load_full(skill)

        self._cache[skill.id] = skill
        return skill


def load_skills_from_directory(
    directory: str | Path,
    level: SkillLoadLevel = SkillLoadLevel.CORE,
) -> dict[str, Skill]:
    """Convenience function to load all skills from a directory.

    Args:
        directory: Skills directory path
        level: Loading level

    Returns:
        Dict of skill_id -> Skill
    """
    loader = SkillLoader(directory)
    return loader.load_all(level)
