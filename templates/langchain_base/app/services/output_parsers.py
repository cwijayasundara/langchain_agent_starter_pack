"""Structured output parsers for LangChain agents."""

from typing import Any, TypeVar, Type

from langchain_core.output_parsers import JsonOutputParser, PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.services.llm import get_llm, LLMProvider

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


# Example structured output schemas
class AnalysisResult(BaseModel):
    """Structured analysis output."""

    summary: str = Field(description="Brief summary of the analysis")
    key_points: list[str] = Field(description="Key points from the analysis")
    confidence: float = Field(description="Confidence score between 0 and 1")
    category: str = Field(description="Category of the analysis")


class ActionPlan(BaseModel):
    """Structured action plan output."""

    goal: str = Field(description="The main goal to achieve")
    steps: list[str] = Field(description="Ordered list of steps to complete")
    estimated_effort: str = Field(description="Estimated effort level: low, medium, high")
    dependencies: list[str] = Field(default=[], description="Required dependencies")
    risks: list[str] = Field(default=[], description="Potential risks to consider")


class EntityExtraction(BaseModel):
    """Structured entity extraction output."""

    entities: list[dict[str, str]] = Field(
        description="List of entities with 'name', 'type', and 'description' keys"
    )
    relationships: list[dict[str, str]] = Field(
        default=[],
        description="List of relationships with 'source', 'target', and 'relation' keys"
    )


async def get_structured_output(
    prompt: str,
    output_schema: Type[T],
    provider: LLMProvider | None = None,
    model: str | None = None,
) -> T:
    """
    Get structured output from LLM using Pydantic schema.

    Args:
        prompt: The prompt to send to the LLM
        output_schema: Pydantic model class for the expected output
        provider: LLM provider to use
        model: Model name override

    Returns:
        Parsed output matching the schema

    Example:
        result = await get_structured_output(
            prompt="Analyze this text: ...",
            output_schema=AnalysisResult,
        )
    """
    llm = get_llm(provider=provider, model=model)
    parser = PydanticOutputParser(pydantic_object=output_schema)

    prompt_template = PromptTemplate(
        template="{query}\n\n{format_instructions}",
        input_variables=["query"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )

    chain = prompt_template | llm | parser

    logger.info(
        "structured_output_request",
        schema=output_schema.__name__,
        provider=provider,
    )

    result = await chain.ainvoke({"query": prompt})

    logger.info(
        "structured_output_complete",
        schema=output_schema.__name__,
    )

    return result


async def get_json_output(
    prompt: str,
    provider: LLMProvider | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """
    Get JSON output from LLM without a specific schema.

    Args:
        prompt: The prompt to send to the LLM
        provider: LLM provider to use
        model: Model name override

    Returns:
        Parsed JSON dictionary
    """
    llm = get_llm(provider=provider, model=model)
    parser = JsonOutputParser()

    prompt_template = PromptTemplate(
        template="{query}\n\n{format_instructions}",
        input_variables=["query"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )

    chain = prompt_template | llm | parser

    return await chain.ainvoke({"query": prompt})


def create_extraction_chain(
    output_schema: Type[T],
    provider: LLMProvider | None = None,
    model: str | None = None,
):
    """
    Create a reusable extraction chain for a specific schema.

    Args:
        output_schema: Pydantic model class for the expected output
        provider: LLM provider to use
        model: Model name override

    Returns:
        A chain that can be invoked with {"query": "..."} or {"text": "..."}

    Example:
        chain = create_extraction_chain(EntityExtraction)
        result = await chain.ainvoke({"query": "Extract entities from: ..."})
    """
    llm = get_llm(provider=provider, model=model)
    parser = PydanticOutputParser(pydantic_object=output_schema)

    prompt_template = PromptTemplate(
        template="Extract structured information from the following:\n\n{query}\n\n{format_instructions}",
        input_variables=["query"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )

    return prompt_template | llm | parser


# Utility for with_structured_output (newer LangChain API)
async def get_structured_with_schema(
    prompt: str,
    output_schema: Type[T],
    provider: LLMProvider | None = None,
    model: str | None = None,
) -> T:
    """
    Get structured output using LangChain's with_structured_output method.

    This uses the newer API that's more efficient for models that support
    native structured output (like function calling).

    Args:
        prompt: The prompt to send to the LLM
        output_schema: Pydantic model class for the expected output
        provider: LLM provider to use
        model: Model name override

    Returns:
        Parsed output matching the schema
    """
    llm = get_llm(provider=provider, model=model)

    # Use with_structured_output for native support
    structured_llm = llm.with_structured_output(output_schema)

    result = await structured_llm.ainvoke(prompt)

    logger.info(
        "structured_with_schema_complete",
        schema=output_schema.__name__,
    )

    return result
