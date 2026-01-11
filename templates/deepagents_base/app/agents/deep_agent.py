"""DeepAgent - batteries-included autonomous agent."""

from pathlib import Path
from typing import Any, AsyncIterator, Literal
from dataclasses import dataclass, field

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_core.language_models import BaseChatModel
from langgraph.graph import StateGraph, END
from langgraph.graph.state import CompiledStateGraph

from app.agents.middleware.todo_list import TodoListMiddleware
from app.agents.middleware.summarization import SummarizationMiddleware
from app.agents.middleware.filesystem import FilesystemMiddleware
from app.agents.tools.filesystem import get_filesystem_tools
from app.agents.tools.task import get_task_tools
from app.services.llm import get_llm
from app.core.logging import get_logger

logger = get_logger(__name__)

# Skills registry for DeepAgent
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


SYSTEM_PROMPT_BASE = """You are a capable autonomous agent that can accomplish complex tasks.

You have access to tools for:
- File operations (read, write, list, search, glob)
- Task management (add tasks, track progress, complete tasks)

Guidelines:
1. Break down complex tasks into smaller subtasks using the task tools
2. Work systematically through tasks, marking them complete as you go
3. Use files to store intermediate results and artifacts
4. If a task seems too large, decompose it first

{task_context}

Be thorough but efficient. Think step by step."""


def get_system_prompt_with_skills(user_message: str | None = None) -> str:
    """Get system prompt with relevant skills injected.

    Args:
        user_message: User's message for skill matching

    Returns:
        System prompt with skills section
    """
    registry = get_skill_registry()

    if registry is None or len(registry) == 0:
        return SYSTEM_PROMPT_BASE

    skills_section = registry.get_prompt_section(max_skills=5)

    if skills_section:
        return SYSTEM_PROMPT_BASE + "\n\n" + skills_section

    return SYSTEM_PROMPT_BASE


@dataclass
class AgentState:
    """State for the DeepAgent graph."""
    messages: list[BaseMessage] = field(default_factory=list)
    task_id: str = ""
    step_count: int = 0
    max_steps: int = 50
    should_continue: bool = True


class DeepAgent:
    """DeepAgent with middleware support for autonomous task execution.

    Features:
    - Todo list planning and tracking
    - Context summarization for long conversations
    - Pluggable filesystem backends
    - Subagent delegation (coming soon)
    """

    def __init__(
        self,
        llm: BaseChatModel | None = None,
        provider: Literal["vertexai", "anthropic", "openai"] | None = None,
        model: str | None = None,
        max_steps: int = 50,
    ):
        self.llm = llm or get_llm(provider=provider, model=model)
        self.max_steps = max_steps

        # Initialize middleware
        self.todo = TodoListMiddleware()
        self.summarizer = SummarizationMiddleware()
        self.filesystem = FilesystemMiddleware()

        # Collect tools
        self.tools = (
            get_filesystem_tools(self.filesystem) +
            get_task_tools(self.todo)
        )

        # Bind tools to LLM
        self.llm_with_tools = self.llm.bind_tools(self.tools)

        # Build graph
        self._graph = self._build_graph()

    def _build_graph(self) -> CompiledStateGraph:
        """Build the agent graph."""

        async def agent_node(state: dict) -> dict:
            """Main agent reasoning node."""
            messages = state["messages"]
            step_count = state.get("step_count", 0)

            # Check step limit
            if step_count >= state.get("max_steps", self.max_steps):
                return {
                    "messages": messages + [AIMessage(content="Reached maximum step limit.")],
                    "should_continue": False,
                }

            # Get user message for skill matching (first human message)
            user_message = None
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    user_message = msg.content if isinstance(msg.content, str) else str(msg.content)
                    break

            # Add task context and skills to system message
            task_context = self.todo.get_context_injection()
            base_prompt = get_system_prompt_with_skills(user_message)
            system_msg = SystemMessage(content=base_prompt.format(task_context=task_context))

            # Summarize if needed
            if self.summarizer.needs_summarization(messages):
                messages = await self.summarizer.summarize(messages)

            # Call LLM
            prompt_messages = [system_msg] + messages
            response = await self.llm_with_tools.ainvoke(prompt_messages)

            return {
                "messages": messages + [response],
                "step_count": step_count + 1,
            }

        async def tool_node(state: dict) -> dict:
            """Execute tool calls."""
            messages = state["messages"]
            last_message = messages[-1]

            if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
                return {"messages": messages}

            tool_messages = []
            for tool_call in last_message.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call["args"]

                # Find and execute tool
                tool_fn = next((t for t in self.tools if t.name == tool_name), None)
                if tool_fn:
                    try:
                        result = await tool_fn.ainvoke(tool_args)

                        # Check if result should be evicted
                        if isinstance(result, str) and self.summarizer.should_evict_result(result):
                            # Write to file and create reference
                            path = f"/tmp/results/{tool_call['id']}.txt"
                            await self.filesystem.write_file(path, result)
                            result = self.summarizer.create_eviction_reference(path, result)

                    except Exception as e:
                        result = f"Error executing {tool_name}: {str(e)}"
                else:
                    result = f"Unknown tool: {tool_name}"

                from langchain_core.messages import ToolMessage
                tool_messages.append(ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"],
                ))

            return {"messages": messages + tool_messages}

        def should_continue(state: dict) -> str:
            """Determine if agent should continue."""
            if not state.get("should_continue", True):
                return "end"

            messages = state["messages"]
            if not messages:
                return "end"

            last_message = messages[-1]

            # Continue if there are tool calls
            if hasattr(last_message, "tool_calls") and last_message.tool_calls:
                return "tools"

            return "end"

        # Build graph
        workflow = StateGraph(dict)
        workflow.add_node("agent", agent_node)
        workflow.add_node("tools", tool_node)

        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            should_continue,
            {"tools": "tools", "end": END},
        )
        workflow.add_edge("tools", "agent")

        return workflow.compile()

    async def run(
        self,
        message: str,
        task_id: str = "",
    ) -> str:
        """Run the agent with a message.

        Args:
            message: User message/task
            task_id: Optional task ID for tracking

        Returns:
            Final agent response
        """
        initial_state = {
            "messages": [HumanMessage(content=message)],
            "task_id": task_id,
            "step_count": 0,
            "max_steps": self.max_steps,
            "should_continue": True,
        }

        result = await self._graph.ainvoke(initial_state)
        messages = result["messages"]

        # Get final AI response
        for msg in reversed(messages):
            if isinstance(msg, AIMessage) and msg.content:
                return msg.content if isinstance(msg.content, str) else str(msg.content)

        return "Task completed."

    async def stream(
        self,
        message: str,
        task_id: str = "",
    ) -> AsyncIterator[dict[str, Any]]:
        """Stream agent execution events.

        Yields events for:
        - token: LLM token output
        - tool_start: Tool execution starting
        - tool_end: Tool execution completed
        - done: Agent completed

        Args:
            message: User message/task
            task_id: Optional task ID

        Yields:
            Event dictionaries
        """
        initial_state = {
            "messages": [HumanMessage(content=message)],
            "task_id": task_id,
            "step_count": 0,
            "max_steps": self.max_steps,
            "should_continue": True,
        }

        async for event in self._graph.astream_events(initial_state, version="v2"):
            event_type = event.get("event")
            data = event.get("data", {})

            if event_type == "on_chat_model_stream":
                chunk = data.get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    yield {"type": "token", "content": chunk.content}

            elif event_type == "on_tool_start":
                yield {"type": "tool_start", "tool": event.get("name", "unknown")}

            elif event_type == "on_tool_end":
                output = str(data.get("output", ""))[:500]
                yield {"type": "tool_end", "tool": event.get("name", "unknown"), "output": output}

        yield {"type": "done", "task_id": task_id}

    def get_todo_list(self) -> str:
        """Get current todo list as markdown."""
        return self.todo.to_markdown()

    def get_progress(self) -> dict:
        """Get task progress summary."""
        return self.todo.to_dict()
