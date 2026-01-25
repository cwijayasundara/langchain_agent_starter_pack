"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    project_name: str = Field(default="langchain-agent", description="Project name")
    env: Literal["dev", "staging", "prod"] = Field(default="dev", description="Environment")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: str = Field(default="INFO", description="Log level")

    # GCP
    project_id: str = Field(..., description="GCP project ID")
    region: str = Field(default="us-central1", description="GCP region")

    # API
    api_prefix: str = Field(default="/api/v1", description="API prefix")
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"],
        description="Allowed CORS origins"
    )

    # Rate Limiting
    rate_limit_requests: int = Field(default=100, description="Rate limit requests per minute")

    # Database
    database_url: SecretStr | None = Field(default=None, description="Database connection string")

    # LLM Providers
    default_llm_provider: Literal["vertexai", "anthropic", "openai"] = Field(
        default="vertexai",
        description="Default LLM provider"
    )
    default_model: str = Field(default="gemini-1.5-pro", description="Default model")

    # Vertex AI
    vertexai_location: str = Field(default="us-central1", description="Vertex AI location")

    # Anthropic
    anthropic_api_key: SecretStr | None = Field(default=None, description="Anthropic API key")

    # OpenAI
    openai_api_key: SecretStr | None = Field(default=None, description="OpenAI API key")

    # LangSmith
    langsmith_api_key: SecretStr | None = Field(default=None, description="LangSmith API key")
    langsmith_project: str = Field(default="langchain-agent", description="LangSmith project")
    langsmith_tracing: bool = Field(default=True, description="Enable LangSmith tracing")

    # Vertex AI Search (RAG)
    search_engine_id: str | None = Field(default=None, description="Vertex AI Search engine ID")
    data_store_id: str | None = Field(default=None, description="Vertex AI data store ID")

    # Harness Configuration (addon)
    harness_enabled: bool = Field(default=False, description="Enable harness components")
    filesystem_tools_enabled: bool = Field(default=False, description="Enable filesystem tools")
    storage_backend: str = Field(default="filesystem", description="Storage backend type")
    workspace_path: str = Field(default="./workspace", description="Agent workspace directory")
    gcs_bucket: str | None = Field(default=None, description="GCS bucket for cloud storage")
    middleware_enabled: bool = Field(default=False, description="Enable middleware stack")
    max_context_tokens: int = Field(default=128000, description="Maximum context tokens")
    summarization_threshold: float = Field(default=0.85, description="Trigger summarization at %")
    large_result_threshold: int = Field(default=20000, description="Token threshold for eviction")
    checkpointing_enabled: bool = Field(default=False, description="Enable state checkpointing")
    checkpointing_backend: str = Field(default="memory", description="Checkpointing backend")
    subagents_enabled: bool = Field(default=False, description="Enable subagent framework")
    max_concurrent_subagents: int = Field(default=10, description="Max parallel subagents")
    subagent_timeout: int = Field(default=120, description="Subagent timeout seconds")
    skills_enabled: bool = Field(default=False, description="Enable skills framework")
    skills_directory: str = Field(default="./skills", description="Skills directory path")

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.env == "prod"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
