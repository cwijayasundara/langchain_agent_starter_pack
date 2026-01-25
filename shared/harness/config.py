"""Harness configuration settings.

This module provides configuration dataclasses for harness components.
These can be used standalone or integrated with Pydantic settings.
"""

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class HarnessConfig:
    """Configuration for harness components.

    This provides a standalone configuration object that can be
    populated from environment variables, config files, or directly.

    Example:
        from shared.harness.config import HarnessConfig

        config = HarnessConfig(
            enabled=True,
            filesystem_tools_enabled=True,
            storage_backend="filesystem",
            workspace_path="./workspace",
        )
    """

    # Master switch
    enabled: bool = False

    # Filesystem & Storage
    filesystem_tools_enabled: bool = False
    storage_backend: Literal["state", "filesystem", "gcs", "composite"] = "filesystem"
    workspace_path: str = "./workspace"
    gcs_bucket: str | None = None

    # Middleware
    middleware_enabled: bool = False
    max_context_tokens: int = 128000
    summarization_threshold: float = 0.85
    large_result_threshold: int = 20000

    # Checkpointing
    checkpointing_enabled: bool = False
    checkpointing_backend: Literal["postgres", "memory"] = "memory"
    database_url: str | None = None

    # Subagents
    subagents_enabled: bool = False
    max_concurrent_subagents: int = 10
    subagent_timeout: int = 120

    # Skills
    skills_enabled: bool = False
    skills_directory: str = "./skills"


# Template-specific default configurations
LANGCHAIN_BASE_DEFAULTS = HarnessConfig(
    enabled=False,
    filesystem_tools_enabled=False,
    middleware_enabled=False,
    checkpointing_enabled=False,
    subagents_enabled=False,
    skills_enabled=False,
)

LANGGRAPH_BASE_DEFAULTS = HarnessConfig(
    enabled=False,
    filesystem_tools_enabled=False,
    middleware_enabled=False,
    checkpointing_enabled=True,
    checkpointing_backend="postgres",
    subagents_enabled=False,
    skills_enabled=False,
)

DEEPAGENTS_BASE_DEFAULTS = HarnessConfig(
    enabled=True,
    filesystem_tools_enabled=True,
    storage_backend="filesystem",
    middleware_enabled=True,
    checkpointing_enabled=False,
    subagents_enabled=True,
    skills_enabled=True,
)


def get_default_config(template: str) -> HarnessConfig:
    """Get default harness configuration for a template.

    Args:
        template: Template name (langchain_base, langgraph_base, deepagents_base)

    Returns:
        Default HarnessConfig for the template
    """
    configs = {
        "langchain_base": LANGCHAIN_BASE_DEFAULTS,
        "langgraph_base": LANGGRAPH_BASE_DEFAULTS,
        "deepagents_base": DEEPAGENTS_BASE_DEFAULTS,
    }
    return configs.get(template, LANGCHAIN_BASE_DEFAULTS)
