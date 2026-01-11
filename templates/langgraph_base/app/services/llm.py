"""LLM provider abstraction using init_chat_model for universal initialization.

This module uses LangChain's init_chat_model() for simplified model initialization
across multiple providers (Vertex AI, Anthropic, OpenAI, and more).

Reference: https://python.langchain.com/docs/how_to/chat_models_universal_init/
"""

from functools import lru_cache
from typing import Literal, Any

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Supported providers - init_chat_model supports many more
LLMProvider = Literal[
    "google_vertexai",
    "google_genai",
    "anthropic",
    "openai",
    "bedrock",
    "azure_openai",
    "cohere",
    "fireworks",
    "together",
    "mistralai",
    "groq",
    "ollama",
]

# Model name to provider mapping for auto-inference
MODEL_PROVIDER_MAP = {
    "gemini": "google_vertexai",
    "gpt-": "openai",
    "o1": "openai",
    "claude": "anthropic",
    "command": "cohere",
    "mistral": "mistralai",
    "mixtral": "mistralai",
    "llama": "together",
}


def infer_provider(model: str) -> str | None:
    """Infer provider from model name."""
    model_lower = model.lower()
    for prefix, provider in MODEL_PROVIDER_MAP.items():
        if prefix in model_lower:
            return provider
    return None


def get_llm(
    provider: LLMProvider | None = None,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int | None = None,
    streaming: bool = False,
    **kwargs,
) -> BaseChatModel:
    """
    Get a language model instance using init_chat_model.

    Uses LangChain's universal model initializer for simplified setup.
    Supports provider inference from model name or explicit provider prefix.

    Args:
        provider: LLM provider (google_vertexai, anthropic, openai, etc.)
        model: Model name (e.g., "gemini-2.0-flash", "claude-sonnet-4-20250514", "gpt-4o")
               Can also use prefix format: "openai:gpt-4o", "anthropic:claude-3"
        temperature: Model temperature (0.0 to 1.0)
        max_tokens: Maximum output tokens
        streaming: Enable streaming responses
        **kwargs: Additional model-specific parameters

    Returns:
        BaseChatModel instance

    Examples:
        # Using default settings
        llm = get_llm()

        # Explicit provider and model
        llm = get_llm(provider="anthropic", model="claude-sonnet-4-20250514")

        # Using prefix format (provider inferred)
        llm = get_llm(model="openai:gpt-4o")

        # Auto-inference from model name
        llm = get_llm(model="gpt-4o")  # Infers OpenAI
    """
    settings = get_settings()

    # Get model and provider from settings if not specified
    model = model or settings.default_model

    # Check for prefix format (e.g., "openai:gpt-4o")
    if model and ":" in model:
        prefix_provider, model = model.split(":", 1)
        provider = provider or prefix_provider

    # Infer provider from model name if not specified
    if not provider:
        provider = infer_provider(model) if model else None
        provider = provider or settings.default_llm_provider

    # Map legacy provider names
    if provider == "vertexai":
        provider = "google_vertexai"
    elif provider == "genai":
        provider = "google_genai"

    # Get temperature from settings if not specified
    if temperature is None:
        temperature = settings.llm_temperature

    # Build configuration
    config: dict[str, Any] = {
        "temperature": temperature,
        "streaming": streaming,
    }

    # Set max tokens
    max_tokens = max_tokens or settings.llm_max_tokens
    if max_tokens:
        if provider in ("google_vertexai", "google_genai"):
            config["max_output_tokens"] = max_tokens
        else:
            config["max_tokens"] = max_tokens

    # Add provider-specific configuration
    if provider == "google_vertexai":
        config["project"] = settings.gcp_project_id
        config["location"] = settings.gcp_location

    elif provider == "google_genai":
        if settings.google_api_key:
            config["google_api_key"] = settings.google_api_key.get_secret_value()

    elif provider == "anthropic":
        if settings.anthropic_api_key:
            config["api_key"] = settings.anthropic_api_key.get_secret_value()

    elif provider == "openai":
        if settings.openai_api_key:
            config["api_key"] = settings.openai_api_key.get_secret_value()

    # Merge additional kwargs
    config.update(kwargs)

    logger.info(
        "init_chat_model",
        model=model,
        provider=provider,
        streaming=streaming,
    )

    # Use init_chat_model for universal initialization
    return init_chat_model(
        model=model,
        model_provider=provider,
        **config,
    )


def get_configurable_llm(
    default_model: str | None = None,
    default_provider: LLMProvider | None = None,
    **kwargs,
) -> BaseChatModel:
    """
    Get a runtime-configurable LLM that can switch models via config.

    This creates a model that can be reconfigured at invocation time:

        llm = get_configurable_llm()

        # Use default model
        response = llm.invoke("Hello")

        # Switch model at runtime
        response = llm.invoke(
            "Hello",
            config={"configurable": {"model": "gpt-4o", "model_provider": "openai"}}
        )

    Args:
        default_model: Default model name
        default_provider: Default provider
        **kwargs: Additional model parameters

    Returns:
        Configurable BaseChatModel instance
    """
    settings = get_settings()

    model = default_model or settings.default_model
    provider = default_provider or settings.default_llm_provider

    if provider == "vertexai":
        provider = "google_vertexai"

    logger.info(
        "init_configurable_model",
        default_model=model,
        default_provider=provider,
    )

    # Create configurable model - model and provider can be changed at runtime
    return init_chat_model(
        model=model,
        model_provider=provider,
        configurable_fields=("model", "model_provider", "temperature"),
        **kwargs,
    )


def get_multimodal_llm(
    provider: LLMProvider | None = None,
    model: str | None = None,
    **kwargs,
) -> BaseChatModel:
    """
    Get a multimodal LLM that supports images, audio, and video.

    Multimodal models can process:
    - Images (all providers)
    - Audio (Gemini 2.0+)
    - Video (Gemini 2.0+)

    Args:
        provider: LLM provider
        model: Model name (defaults to multimodal-capable model)
        **kwargs: Additional parameters

    Returns:
        Multimodal-capable BaseChatModel

    Example:
        from langchain_core.messages import HumanMessage

        llm = get_multimodal_llm()

        # With image URL
        response = llm.invoke([
            HumanMessage(content=[
                {"type": "text", "text": "What's in this image?"},
                {"type": "image_url", "image_url": {"url": "https://..."}},
            ])
        ])

        # With base64 image
        response = llm.invoke([
            HumanMessage(content=[
                {"type": "text", "text": "Describe this image"},
                {"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{base64_data}"
                }},
            ])
        ])
    """
    settings = get_settings()

    # Default to multimodal-capable models
    if not model:
        provider = provider or settings.default_llm_provider
        if provider in ("vertexai", "google_vertexai", "google_genai"):
            model = "gemini-2.0-flash"  # Supports image, audio, video
        elif provider == "anthropic":
            model = "claude-sonnet-4-20250514"  # Supports images
        elif provider == "openai":
            model = "gpt-4o"  # Supports images
        else:
            model = settings.default_model

    return get_llm(provider=provider, model=model, **kwargs)


@lru_cache
def get_default_llm() -> BaseChatModel:
    """Get default LLM instance."""
    return get_llm()


# Convenience aliases for common models
def get_gemini(model: str = "gemini-2.0-flash", **kwargs) -> BaseChatModel:
    """Get a Gemini model via Vertex AI."""
    return get_llm(provider="google_vertexai", model=model, **kwargs)


def get_claude(model: str = "claude-sonnet-4-20250514", **kwargs) -> BaseChatModel:
    """Get a Claude model via Anthropic."""
    return get_llm(provider="anthropic", model=model, **kwargs)


def get_gpt(model: str = "gpt-4o", **kwargs) -> BaseChatModel:
    """Get a GPT model via OpenAI."""
    return get_llm(provider="openai", model=model, **kwargs)
