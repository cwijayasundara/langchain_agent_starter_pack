"""ReAct agent implementation using LangChain."""

from pathlib import Path
from typing import Any, AsyncGenerator

from langchain_classic.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import AIMessage, HumanMessage

from app.agents.prompts.system import REACT_AGENT_SYSTEM_PROMPT_BASE
from app.agents.tools import calculator_tool, search_tool, rag_search_tool
from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.llm import get_llm, LLMProvider
from app.services.callbacks import LoggingCallbackHandler, MetricsCallbackHandler

logger = get_logger(__name__)

# Skills registry
_skill_registry = None


def get_skill_registry():
    """Get or create the skill registry."""
    global _skill_registry
    if _skill_registry is None:
        try:
            from shared.skills import SkillRegistry, SkillLoadLevel

            _skill_registry = SkillRegistry()

            # Load skills from the skills directory
            skills_dir = Path(__file__).parent.parent.parent / "skills"
            if skills_dir.exists():
                _skill_registry.register_directory(skills_dir, SkillLoadLevel.CORE)
                logger.info("skills_loaded", directory=str(skills_dir))

        except ImportError:
            logger.warning("skills_module_not_available")
            _skill_registry = None

    return _skill_registry


def get_system_prompt_with_skills(user_message: str | None = None) -> str:
    """Get system prompt with relevant skills injected.

    Args:
        user_message: User's message for skill matching

    Returns:
        System prompt with skills section
    """
    registry = get_skill_registry()

    if registry is None or len(registry) == 0:
        return REACT_AGENT_SYSTEM_PROMPT_BASE

    return registry.inject_into_prompt(
        REACT_AGENT_SYSTEM_PROMPT_BASE,
        user_message=user_message,
        max_skills=5,
        placeholder="{{SKILLS}}",
    )


def create_agent(
    provider: LLMProvider | None = None,
    model: str | None = None,
    include_rag: bool = True,
    system_prompt: str | None = None,
    user_message: str | None = None,
) -> AgentExecutor:
    """
    Create a ReAct agent with tools.

    Args:
        provider: LLM provider to use
        model: Model name override
        include_rag: Whether to include the RAG search tool
        system_prompt: Custom system prompt
        user_message: User message for skill matching

    Returns:
        AgentExecutor instance
    """
    settings = get_settings()

    # Get LLM
    llm = get_llm(provider=provider, model=model)

    # Assemble tools
    tools = [calculator_tool, search_tool]
    if include_rag and settings.search_engine_id:
        tools.append(rag_search_tool)

    # Get system prompt with skills if not provided
    if system_prompt is None:
        system_prompt = get_system_prompt_with_skills(user_message)

    # Create prompt
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    # Create agent
    agent = create_react_agent(llm=llm, tools=tools, prompt=prompt)

    # Create executor
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=settings.debug,
        handle_parsing_errors=True,
        max_iterations=10,
        return_intermediate_steps=True,
    )

    logger.info(
        "agent_created",
        provider=provider or settings.default_llm_provider,
        model=model or settings.default_model,
        tools=[t.name for t in tools],
    )

    return executor


async def run_agent(
    query: str,
    chat_history: list[dict[str, str]] | None = None,
    provider: LLMProvider | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """
    Run the agent with a query.

    Args:
        query: User query
        chat_history: Previous conversation history
        provider: LLM provider to use
        model: Model name override

    Returns:
        Agent response with output and intermediate steps
    """
    agent = create_agent(provider=provider, model=model, user_message=query)

    # Convert chat history to LangChain messages
    history = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                history.append(AIMessage(content=msg["content"]))

    logger.info("agent_invoked", query=query[:100], history_length=len(history))

    result = await agent.ainvoke({
        "input": query,
        "chat_history": history,
    })

    logger.info(
        "agent_completed",
        output_length=len(result.get("output", "")),
        steps=len(result.get("intermediate_steps", [])),
    )

    return {
        "output": result["output"],
        "intermediate_steps": [
            {
                "tool": step[0].tool,
                "input": step[0].tool_input,
                "output": str(step[1]),
            }
            for step in result.get("intermediate_steps", [])
        ],
    }


async def stream_agent(
    query: str,
    chat_history: list[dict[str, str]] | None = None,
    provider: LLMProvider | None = None,
    model: str | None = None,
    request_id: str | None = None,
) -> AsyncGenerator[dict[str, Any], None]:
    """
    Stream agent responses using astream_events.

    Args:
        query: User query
        chat_history: Previous conversation history
        provider: LLM provider to use
        model: Model name override
        request_id: Request ID for logging

    Yields:
        Streaming events (token, tool_start, tool_end, done)
    """
    agent = create_agent(provider=provider, model=model, user_message=query)

    # Convert chat history to LangChain messages
    history = []
    if chat_history:
        for msg in chat_history:
            if msg["role"] == "user":
                history.append(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                history.append(AIMessage(content=msg["content"]))

    callbacks = [LoggingCallbackHandler(request_id=request_id)]
    metrics = MetricsCallbackHandler()
    callbacks.append(metrics)

    logger.info("agent_stream_start", query=query[:100], request_id=request_id)

    final_output = ""
    current_tool = None

    try:
        async for event in agent.astream_events(
            {"input": query, "chat_history": history},
            config={"callbacks": callbacks},
            version="v2",
        ):
            kind = event.get("event", "")

            # Handle token streaming
            if kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    yield {
                        "type": "token",
                        "content": chunk.content,
                    }
                    final_output += chunk.content

            # Handle tool start
            elif kind == "on_tool_start":
                tool_name = event.get("name", "unknown")
                tool_input = event.get("data", {}).get("input", "")
                current_tool = tool_name
                yield {
                    "type": "tool_start",
                    "tool": tool_name,
                    "input": str(tool_input)[:200],
                }

            # Handle tool end
            elif kind == "on_tool_end":
                tool_output = event.get("data", {}).get("output", "")
                yield {
                    "type": "tool_end",
                    "tool": current_tool,
                    "output": str(tool_output)[:200],
                }
                current_tool = None

            # Handle chain end (final output)
            elif kind == "on_chain_end" and event.get("name") == "AgentExecutor":
                output = event.get("data", {}).get("output", {})
                if isinstance(output, dict):
                    final_output = output.get("output", final_output)

        yield {
            "type": "done",
            "output": final_output,
        }

        logger.info(
            "agent_stream_end",
            request_id=request_id,
            metrics=metrics.get_metrics(),
        )

    except Exception as e:
        logger.exception("agent_stream_error", request_id=request_id, error=str(e))
        yield {
            "type": "error",
            "output": str(e),
        }
