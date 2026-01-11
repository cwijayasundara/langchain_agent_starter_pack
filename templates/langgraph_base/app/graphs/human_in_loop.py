"""Human-in-the-loop graph with interrupt support."""

from typing import Literal, Annotated, Sequence

from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langgraph.graph import END, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.base import BaseCheckpointSaver
from typing_extensions import TypedDict

from app.core.config import get_settings
from app.core.logging import get_logger
from app.graphs.tools import get_tools
from app.services.llm import get_llm

logger = get_logger(__name__)


class HumanInLoopState(TypedDict):
    """State for human-in-the-loop agent."""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    step_count: int
    needs_approval: bool
    approval_request: str | None
    approved: bool | None


SYSTEM_PROMPT = """You are a helpful AI assistant. When you need to perform
sensitive actions, you should request human approval first.

Sensitive actions include:
- Modifying important files
- Making external API calls
- Executing code
- Any action with irreversible consequences

When requesting approval, clearly explain what you want to do and why."""

# Actions that require human approval
SENSITIVE_TOOLS = {"execute_code", "delete_file", "send_email", "api_call"}


def create_human_in_loop_graph(
    provider: str | None = None,
    model: str | None = None,
    interrupt_before: list[str] | None = None,
) -> StateGraph:
    """Create a graph with human-in-the-loop support.

    Args:
        provider: LLM provider
        model: Model name
        interrupt_before: Node names to interrupt before (for human review)

    Returns:
        StateGraph with interrupt support
    """
    llm = get_llm(provider=provider, model=model)
    tools = get_tools()
    llm_with_tools = llm.bind_tools(tools)
    tool_node = ToolNode(tools)

    def agent_node(state: HumanInLoopState) -> dict:
        """Main agent reasoning node."""
        messages = list(state["messages"])

        if not messages or not isinstance(messages[0], SystemMessage):
            messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))

        response = llm_with_tools.invoke(messages)

        # Check if any tool calls require approval
        needs_approval = False
        approval_request = None

        if hasattr(response, "tool_calls") and response.tool_calls:
            for tool_call in response.tool_calls:
                if tool_call["name"] in SENSITIVE_TOOLS:
                    needs_approval = True
                    approval_request = (
                        f"The agent wants to execute: {tool_call['name']}\n"
                        f"Arguments: {tool_call['args']}\n"
                        f"Please approve or reject this action."
                    )
                    break

        return {
            "messages": [response],
            "step_count": state.get("step_count", 0) + 1,
            "needs_approval": needs_approval,
            "approval_request": approval_request,
        }

    def approval_node(state: HumanInLoopState) -> dict:
        """Node that waits for human approval.

        This node is where the graph will interrupt, waiting for
        human input before continuing.
        """
        # When resumed, state["approved"] will be set by the caller
        if state.get("approved") is True:
            return {
                "needs_approval": False,
                "approval_request": None,
            }
        elif state.get("approved") is False:
            # User rejected - add a message and skip tool execution
            return {
                "messages": [AIMessage(content="Action cancelled by user.")],
                "needs_approval": False,
                "approval_request": None,
            }
        else:
            # Still waiting for approval (this shouldn't happen with proper interrupts)
            return {}

    def should_continue(state: HumanInLoopState) -> Literal["tools", "approval", "end"]:
        """Route based on state."""
        messages = state["messages"]
        last_message = messages[-1]

        # Check iteration limit
        if state.get("step_count", 0) >= 10:
            return "end"

        # Check if approval is needed
        if state.get("needs_approval"):
            return "approval"

        # Check for tool calls
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            return "tools"

        return "end"

    def after_approval(state: HumanInLoopState) -> Literal["tools", "agent"]:
        """Route after approval node."""
        if state.get("approved") is True:
            return "tools"
        return "agent"

    # Build graph
    workflow = StateGraph(HumanInLoopState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("approval", approval_node)

    workflow.set_entry_point("agent")

    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "approval": "approval",
            "end": END,
        },
    )

    workflow.add_conditional_edges(
        "approval",
        after_approval,
        {
            "tools": "tools",
            "agent": "agent",
        },
    )

    workflow.add_edge("tools", "agent")

    return workflow


def compile_human_in_loop_graph(
    provider: str | None = None,
    model: str | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
):
    """Compile graph with interrupt support.

    The graph will interrupt at the 'approval' node, allowing
    human review before continuing.
    """
    workflow = create_human_in_loop_graph(provider=provider, model=model)

    # Interrupt before approval node to allow human input
    return workflow.compile(
        checkpointer=checkpointer,
        interrupt_before=["approval"],
    )


async def resume_with_approval(
    graph,
    thread_id: str,
    approved: bool,
    checkpointer: BaseCheckpointSaver,
) -> dict:
    """Resume graph execution after human approval/rejection.

    Args:
        graph: Compiled graph
        thread_id: Thread ID for the conversation
        approved: Whether the action was approved
        checkpointer: Checkpointer for state

    Returns:
        Final state after resumption
    """
    config = {"configurable": {"thread_id": thread_id}}

    # Update state with approval decision
    await graph.aupdate_state(
        config,
        {"approved": approved},
    )

    # Resume execution
    result = await graph.ainvoke(None, config=config)
    return result
