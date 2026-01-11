"""A2A Protocol client implementation.

This module provides a client for communicating with A2A-compatible agents.

Reference: https://a2a-protocol.org/latest/specification/
"""

from typing import AsyncIterator
import json
import uuid

import httpx

import structlog

from shared.a2a.types import (
    AgentCard,
    Message,
    Task,
    SendMessageResponse,
)

logger = structlog.get_logger(__name__)


async def discover_agent(url: str, timeout: float = 10.0) -> AgentCard:
    """Discover an agent by fetching its Agent Card.

    Args:
        url: Base URL of the agent
        timeout: Request timeout in seconds

    Returns:
        AgentCard describing the agent's capabilities

    Example:
        card = await discover_agent("https://agent.example.com")
        print(f"Agent: {card.name}")
        for skill in card.skills:
            print(f"  - {skill.name}: {skill.description}")
    """
    # Normalize URL
    if not url.endswith("/"):
        url = url + "/"

    agent_card_url = url + ".well-known/agent.json"

    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.get(agent_card_url)
        response.raise_for_status()

        card = AgentCard.from_dict(response.json())
        card.url = url

        logger.info(
            "agent_discovered",
            name=card.name,
            url=url,
            skills=len(card.skills),
        )

        return card


class A2AClient:
    """Client for communicating with A2A agents.

    This client implements the A2A protocol for sending messages to
    remote agents and receiving responses.

    Example:
        # Create client
        client = A2AClient("https://agent.example.com")

        # Discover agent capabilities
        card = await client.discover()
        print(f"Agent: {card.name}")

        # Send a message
        response = await client.send_message("Hello!")
        print(response.text)

        # Continue conversation
        response = await client.send_message(
            "Tell me more",
            task_id=response.task.task_id,
        )

        # Stream a response
        async for chunk in client.stream_message("Write a story"):
            print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        url: str,
        timeout: float = 30.0,
        headers: dict | None = None,
    ):
        """Initialize the A2A client.

        Args:
            url: Base URL of the A2A agent
            timeout: Default request timeout
            headers: Additional headers for requests
        """
        # Normalize URL
        if url.endswith("/"):
            url = url[:-1]

        self.url = url
        self.timeout = timeout
        self.headers = headers or {}
        self._agent_card: AgentCard | None = None

    async def discover(self) -> AgentCard:
        """Discover the agent's capabilities.

        Returns:
            AgentCard describing the agent
        """
        self._agent_card = await discover_agent(self.url, self.timeout)
        return self._agent_card

    @property
    def agent_card(self) -> AgentCard | None:
        """Get the cached agent card."""
        return self._agent_card

    async def send_message(
        self,
        text: str,
        task_id: str | None = None,
        metadata: dict | None = None,
    ) -> SendMessageResponse:
        """Send a message to the agent.

        Args:
            text: Message text
            task_id: Optional existing task ID for continuations
            metadata: Optional message metadata

        Returns:
            SendMessageResponse with task or message

        Example:
            response = await client.send_message("Hello!")
            print(response.text)

            # Continue the conversation
            response = await client.send_message(
                "What else can you do?",
                task_id=response.task.task_id,
            )
        """
        message = Message.user_message(text)

        request_body = {
            "jsonrpc": "2.0",
            "method": "SendMessage",
            "params": {
                "message": message.to_dict(),
            },
            "id": str(uuid.uuid4()),
        }

        if task_id:
            request_body["params"]["taskId"] = task_id

        if metadata:
            request_body["params"]["metadata"] = metadata

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.url,
                json=request_body,
                headers=self.headers,
            )
            response.raise_for_status()

            result = SendMessageResponse.from_dict(response.json())

            logger.info(
                "message_sent",
                url=self.url,
                task_id=result.task.task_id if result.task else None,
            )

            return result

    async def stream_message(
        self,
        text: str,
        task_id: str | None = None,
    ) -> AsyncIterator[str]:
        """Stream a message response from the agent.

        Args:
            text: Message text
            task_id: Optional existing task ID

        Yields:
            Response text chunks

        Example:
            async for chunk in client.stream_message("Write a poem"):
                print(chunk, end="", flush=True)
        """
        message = Message.user_message(text)

        request_body = {
            "message": message.to_dict(),
        }

        if task_id:
            request_body["taskId"] = task_id

        stream_url = f"{self.url}/stream"

        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST",
                stream_url,
                json=request_body,
                headers=self.headers,
            ) as response:
                response.raise_for_status()

                buffer = ""
                async for chunk in response.aiter_text():
                    buffer += chunk

                    # Process complete SSE events
                    while "\n\n" in buffer:
                        event, buffer = buffer.split("\n\n", 1)

                        if event.startswith("data: "):
                            data_str = event[6:]
                            try:
                                data = json.loads(data_str)

                                if data.get("type") == "token":
                                    yield data.get("content", "")
                                elif data.get("type") == "done":
                                    return
                                elif data.get("type") == "error":
                                    raise Exception(data.get("error", "Unknown error"))

                            except json.JSONDecodeError:
                                pass

    async def get_task(self, task_id: str) -> Task | None:
        """Get a task by ID.

        Args:
            task_id: Task ID

        Returns:
            Task if found, None otherwise
        """
        request_body = {
            "jsonrpc": "2.0",
            "method": "GetTask",
            "params": {"taskId": task_id},
            "id": str(uuid.uuid4()),
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.url,
                json=request_body,
                headers=self.headers,
            )
            response.raise_for_status()

            result = response.json()

            if "error" in result:
                return None

            return Task.from_dict(result.get("result", {}))

    async def list_tasks(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Task]:
        """List tasks from the agent.

        Args:
            limit: Maximum tasks to return
            offset: Pagination offset

        Returns:
            List of tasks
        """
        request_body = {
            "jsonrpc": "2.0",
            "method": "ListTasks",
            "params": {"limit": limit, "offset": offset},
            "id": str(uuid.uuid4()),
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.url,
                json=request_body,
                headers=self.headers,
            )
            response.raise_for_status()

            result = response.json().get("result", {})
            tasks_data = result.get("tasks", [])

            return [Task.from_dict(t) for t in tasks_data]

    async def cancel_task(self, task_id: str) -> bool:
        """Cancel a running task.

        Args:
            task_id: Task ID to cancel

        Returns:
            True if cancelled successfully
        """
        request_body = {
            "jsonrpc": "2.0",
            "method": "CancelTask",
            "params": {"taskId": task_id},
            "id": str(uuid.uuid4()),
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.url,
                json=request_body,
                headers=self.headers,
            )
            response.raise_for_status()

            result = response.json()
            return "error" not in result

    async def health_check(self) -> bool:
        """Check if the agent is healthy.

        Returns:
            True if healthy
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.url}/health")
                return response.status_code == 200
        except Exception:
            return False


class A2AAgentTool:
    """LangChain tool for calling A2A agents.

    This creates a tool that can be used by LangChain agents to
    communicate with external A2A agents.

    Example:
        from langchain_core.tools import tool

        client = A2AClient("https://expert-agent.example.com")
        card = await client.discover()

        @tool
        async def ask_expert(query: str) -> str:
            '''Ask the expert agent for help.'''
            response = await client.send_message(query)
            return response.text

        # Use in agent
        tools = [ask_expert]
    """

    def __init__(self, client: A2AClient):
        self.client = client

    async def invoke(self, query: str) -> str:
        """Invoke the remote agent with a query."""
        response = await self.client.send_message(query)
        return response.text or "No response"

    def as_tool(self):
        """Create a LangChain tool from this A2A agent.

        Returns:
            A tool function that can be used with LangChain agents
        """
        from langchain_core.tools import tool

        client = self.client
        card = client.agent_card

        name = card.name.lower().replace(" ", "_") if card else "a2a_agent"
        description = card.description if card else "Call a remote A2A agent"

        @tool(name=name)
        async def a2a_tool(query: str) -> str:
            """Call the A2A agent."""
            response = await client.send_message(query)
            return response.text or "No response"

        a2a_tool.__doc__ = description

        return a2a_tool
