"""Application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    project_name: str = "DeepAgents Harness"
    env: Literal["dev", "staging", "prod"] = "dev"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # LLM Configuration
    llm_provider: Literal["vertexai", "anthropic", "openai"] = "vertexai"
    llm_model: str = "gemini-2.0-flash-exp"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 8192

    # GCP Configuration
    gcp_project_id: str = ""
    gcp_location: str = "us-central1"

    # API Keys
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None

    # Storage Backend
    storage_backend: Literal["state", "filesystem", "gcs", "composite"] = "filesystem"
    storage_path: str = "./workspace"
    gcs_bucket: str = ""

    # Task Queue
    cloud_tasks_queue: str = ""
    cloud_tasks_location: str = "us-central1"

    # Context Management
    max_context_tokens: int = 170000
    summarization_threshold: int = 150000
    large_result_threshold: int = 20000

    # LangSmith
    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "deepagents-harness"

    # Security
    cors_origins: list[str] = ["http://localhost:3000"]
    rate_limit: str = "60/minute"

    # Harness Configuration (enabled by default for deepagents)
    harness_enabled: bool = True
    filesystem_tools_enabled: bool = True
    middleware_enabled: bool = True
    checkpointing_enabled: bool = False
    checkpointing_backend: str = "memory"
    subagents_enabled: bool = True
    max_concurrent_subagents: int = 10
    subagent_timeout: int = 120
    skills_enabled: bool = True
    skills_directory: str = "./skills"

    @property
    def is_production(self) -> bool:
        return self.env == "prod"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
