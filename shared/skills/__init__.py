"""Agent Skills system for LangChain agents.

Skills are modular, reusable capabilities that extend agent behavior.
Each skill is defined in a SKILL.md file with YAML frontmatter and
can optionally include bundled scripts.

Usage:
    from shared.skills import SkillLoader, Skill, SkillRegistry

    # Load skills from a directory
    loader = SkillLoader("./skills")
    skills = loader.load_all()

    # Get skill content for an agent
    skill = skills["web_search"]
    instructions = skill.get_instructions()

    # Use with a registry
    registry = SkillRegistry()
    registry.register_directory("./skills")
    registry.inject_into_prompt(agent_prompt)
"""

from shared.skills.types import (
    Skill,
    SkillMetadata,
    SkillScript,
    SkillLoadLevel,
)
from shared.skills.loader import SkillLoader
from shared.skills.registry import SkillRegistry
from shared.skills.executor import SkillExecutor

__all__ = [
    # Types
    "Skill",
    "SkillMetadata",
    "SkillScript",
    "SkillLoadLevel",
    # Loader
    "SkillLoader",
    # Registry
    "SkillRegistry",
    # Executor
    "SkillExecutor",
]
