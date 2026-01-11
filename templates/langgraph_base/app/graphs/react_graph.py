"""ReAct agent implementation using LangGraph StateGraph."""

from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from app.core.config import get_settings
from app.core.logging import get_logger
from app.graphs.state import AgentState
from app.graphs.tools import get_tools
from app.services.llm import get_llm

logger = get_logger(__name__)

SYSTEM_PROMPT = """You are a helpful AI assistant with access to various tools.

Your capabilities include:
- Performing calculations and mathematical operations
- Searching the web for current information
- Searching the knowledge base for internal documents

Always think step by step and use the appropriate tools when needed.
When you have gathered enough information, provide a clear and concise response.
"""

MAX_ITERATIONS = 10


def create_react_graph(
    provider: str | None = None,
    model: str | None = None,
) -> StateGraph:
    """
    Create a ReAct agent graph.

    Args:
        provider: LLM provider to use
        model: Model name override

    Returns:
        Compiled StateGraph
    """
    settings = get_settings()

    # Get LLM and tools
    llm = get_llm(provider=provider, model=model)
    tools = get_tools()

    # Bind tools to LLM
    llm_with_tools = llm.bind_tools(tools)

    # Create tool node
    tool_node = ToolNode(tools)

    # Define the agent node
    def agent_node(state: AgentState) -> dict:
        """Call the LLM with the current state."""
        messages = list(state["messages"])

        # Add system message if not present
        if not messages or not isinstance(messages[0], SystemMessage):
            messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))

        # Call LLM
        response = llm_with_tools.invoke(messages)

        # Update state
        return {
            "messages": [response],
            "step_count": state.get("step_count", 0) + 1,
        }

    # Define the routing function
    def should_continue(state: AgentState) -> Literal["tools", "end"]:
        """Determine whether to continue with tools or end."""
        messages = state["messages"]
        last_message = messages[-1]

        # Check iteration limit
        if state.get("step_count", 0) >= MAX_ITERATIONS:
            logger.warning("max_iterations_reached", step_count=state["step_count"])
            return "end"

        # If the LLM called tools, route to tool node
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "tools"

        # Otherwise, we're done
        return "end"

    # Build the graph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)

    # Set entry point
    workflow.set_entry_point("agent")

    # Add conditional edges
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "end": END,
        },
    )

    # Tools always return to agent
    workflow.add_edge("tools", "agent")

    logger.info(
        "react_graph_created",
        provider=provider or settings.default_llm_provider,
        model=model or settings.default_model,
        num_tools=len(tools),
    )

    return workflow


def compile_react_graph(
    provider: str | None = None,
    model: str | None = None,
    checkpointer=None,
):
    """
    Create and compile a ReAct agent graph.

    Args:
        provider: LLM provider to use
        model: Model name override
        checkpointer: Optional checkpointer for state persistence

    Returns:
        Compiled graph
    """
    workflow = create_react_graph(provider=provider, model=model)

    if checkpointer:
        return workflow.compile(checkpointer=checkpointer)

    return workflow.compile()
