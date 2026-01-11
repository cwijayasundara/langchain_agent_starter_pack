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
    project_name: str = "LangGraph Agent"
    env: Literal["dev", "staging", "prod"] = "dev"
    debug: bool = False
    api_prefix: str = "/api/v1"

    # LLM Configuration
    default_llm_provider: Literal["vertexai", "anthropic", "openai"] = "vertexai"
    default_model: str = "gemini-2.0-flash-exp"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 8192

    # GCP Configuration
    gcp_project_id: str = ""
    gcp_location: str = "us-central1"

    # Database
    database_url: SecretStr | None = None

    # API Keys
    anthropic_api_key: SecretStr | None = None
    openai_api_key: SecretStr | None = None

    # Vertex AI Search (RAG)
    search_engine_id: str | None = None
    data_store_id: str | None = None

    # LangSmith
    langsmith_tracing: bool = False
    langsmith_api_key: SecretStr | None = None
    langsmith_project: str = "langgraph-agent"

    # Security
    cors_origins: list[str] = ["http://localhost:3000"]
    rate_limit: str = "60/minute"

    @property
    def is_production(self) -> bool:
        return self.env == "prod"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
