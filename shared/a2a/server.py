"""A2A Protocol server implementation.

This module provides a FastAPI-based A2A server for exposing agents
via the A2A protocol.

Reference: https://a2a-protocol.org/latest/specification/
"""

from abc import ABC, abstractmethod
from typing import AsyncIterator
import json
import uuid

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from starlette.middleware.cors import CORSMiddleware

import structlog

from shared.a2a.types import (
    AgentCard,
    Message,
    MessagePart,
    MessageRole,
    Task,
    TaskState,
    SendMessageRequest,
    SendMessageResponse,
)

logger = structlog.get_logger(__name__)


class A2AAgentHandler(ABC):
    """Abstract base class for A2A agent handlers.

    Implement this class to create an A2A-compatible agent.

    Example:
        class MyAgent(A2AAgentHandler):
            def get_agent_card(self) -> AgentCard:
                return AgentCard(
                    name="My Agent",
                    description="A helpful assistant",
                    skills=[
                        Skill(
                            id="chat",
                            name="Chat",
                            description="General conversation",
                        )
                    ],
                )

            async def handle_message(self, message: Message, task: Task) -> Message:
                # Process the message and return a response
                response_text = await self.process(message.text)
                return Message.agent_message(response_text)

        # Create server
        handler = MyAgent()
        server = A2AServer(handler)
        app = server.get_app()
    """

    @abstractmethod
    def get_agent_card(self) -> AgentCard:
        """Return the agent card describing this agent's capabilities."""
        pass

    @abstractmethod
    async def handle_message(self, message: Message, task: Task) -> Message:
        """Handle an incoming message and return a response.

        Args:
            message: Incoming message
            task: Current task context

        Returns:
            Response message
        """
        pass

    async def handle_stream(
        self,
        message: Message,
        task: Task,
    ) -> AsyncIterator[str]:
        """Handle streaming response.

        Override this method to support streaming. Default implementation
        calls handle_message and yields the result.

        Args:
            message: Incoming message
            task: Current task context

        Yields:
            Streaming response chunks (SSE format)
        """
        response = await self.handle_message(message, task)
        yield f"data: {json.dumps({'type': 'message', 'message': response.to_dict()})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    async def on_task_created(self, task: Task) -> None:
        """Called when a new task is created.

        Override to perform setup for new tasks.
        """
        pass

    async def on_task_completed(self, task: Task) -> None:
        """Called when a task is completed.

        Override to perform cleanup or logging.
        """
        pass

    async def on_task_cancelled(self, task: Task) -> None:
        """Called when a task is cancelled.

        Override to handle cancellation cleanup.
        """
        pass


class A2AServer:
    """FastAPI-based A2A protocol server.

    This server implements the A2A protocol specification, providing:
    - Agent Card discovery at /.well-known/agent.json
    - JSON-RPC endpoint for message handling
    - Streaming support via SSE
    - Task management

    Example:
        # Create server
        handler = MyAgentHandler()
        server = A2AServer(handler, title="My A2A Agent")

        # Get FastAPI app
        app = server.get_app()

        # Run with uvicorn
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=8000)
    """

    def __init__(
        self,
        handler: A2AAgentHandler,
        title: str = "A2A Agent",
        version: str = "1.0.0",
        cors_origins: list[str] | None = None,
    ):
        """Initialize the A2A server.

        Args:
            handler: Agent handler implementation
            title: API title
            version: API version
            cors_origins: Allowed CORS origins
        """
        self.handler = handler
        self.title = title
        self.version = version
        self.cors_origins = cors_origins or ["*"]

        # Task storage (in-memory for simplicity)
        self._tasks: dict[str, Task] = {}

        # Create FastAPI app
        self._app = self._create_app()

    def _create_app(self) -> FastAPI:
        """Create and configure the FastAPI application."""
        app = FastAPI(
            title=self.title,
            version=self.version,
            description="A2A Protocol Agent Server",
        )

        # Add CORS middleware
        app.add_middleware(
            CORSMiddleware,
            allow_origins=self.cors_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

        # Register routes
        self._register_routes(app)

        return app

    def _register_routes(self, app: FastAPI) -> None:
        """Register A2A protocol routes."""

        @app.get("/.well-known/agent.json")
        async def get_agent_card():
            """Return the agent card."""
            card = self.handler.get_agent_card()
            return JSONResponse(content=card.to_dict())

        @app.post("/")
        async def handle_rpc(request: Request):
            """Handle JSON-RPC requests."""
            try:
                body = await request.json()
            except json.JSONDecodeError:
                return self._error_response(-32700, "Parse error", None)

            # Validate JSON-RPC format
            if body.get("jsonrpc") != "2.0":
                return self._error_response(-32600, "Invalid Request", body.get("id"))

            method = body.get("method")
            params = body.get("params", {})
            request_id = body.get("id")

            # Route to appropriate handler
            if method == "SendMessage":
                return await self._handle_send_message(params, request_id)
            elif method == "GetTask":
                return await self._handle_get_task(params, request_id)
            elif method == "ListTasks":
                return await self._handle_list_tasks(params, request_id)
            elif method == "CancelTask":
                return await self._handle_cancel_task(params, request_id)
            else:
                return self._error_response(-32601, f"Method not found: {method}", request_id)

        @app.post("/stream")
        async def handle_stream(request: Request):
            """Handle streaming message requests."""
            try:
                body = await request.json()
                params = body.get("params", body)

                message = Message.from_dict(params.get("message", params))
                task_id = params.get("taskId")

                # Get or create task
                if task_id and task_id in self._tasks:
                    task = self._tasks[task_id]
                else:
                    task = Task()
                    self._tasks[task.task_id] = task
                    await self.handler.on_task_created(task)

                task.add_message(message)
                task.update_state(TaskState.WORKING)

                async def generate():
                    try:
                        async for chunk in self.handler.handle_stream(message, task):
                            yield chunk

                        task.update_state(TaskState.COMPLETED)
                        await self.handler.on_task_completed(task)

                    except Exception as e:
                        task.update_state(TaskState.FAILED)
                        logger.error("stream_error", error=str(e))
                        yield f"data: {json.dumps({'type': 'error', 'error': str(e)})}\n\n"

                return StreamingResponse(
                    generate(),
                    media_type="text/event-stream",
                    headers={
                        "Cache-Control": "no-cache",
                        "Connection": "keep-alive",
                    },
                )

            except Exception as e:
                logger.error("stream_request_error", error=str(e))
                raise HTTPException(status_code=400, detail=str(e))

        @app.get("/health")
        async def health_check():
            """Health check endpoint."""
            return {"status": "healthy", "protocol": "a2a", "version": self.version}

    async def _handle_send_message(
        self,
        params: dict,
        request_id: str | None,
    ) -> JSONResponse:
        """Handle SendMessage RPC method."""
        try:
            message = Message.from_dict(params.get("message", {}))
            task_id = params.get("taskId")
            stream = params.get("stream", False)

            # Get or create task
            if task_id and task_id in self._tasks:
                task = self._tasks[task_id]
            else:
                task = Task()
                self._tasks[task.task_id] = task
                await self.handler.on_task_created(task)

            task.add_message(message)
            task.update_state(TaskState.WORKING)

            # Handle the message
            response = await self.handler.handle_message(message, task)
            task.add_message(response)
            task.update_state(TaskState.COMPLETED)

            await self.handler.on_task_completed(task)

            logger.info(
                "message_handled",
                task_id=task.task_id,
                input_preview=message.text[:100] if message.text else "",
            )

            return self._success_response(task.to_dict(), request_id)

        except Exception as e:
            logger.error("send_message_error", error=str(e))
            return self._error_response(-32000, str(e), request_id)

    async def _handle_get_task(
        self,
        params: dict,
        request_id: str | None,
    ) -> JSONResponse:
        """Handle GetTask RPC method."""
        task_id = params.get("taskId")

        if not task_id or task_id not in self._tasks:
            return self._error_response(-32001, "Task not found", request_id)

        task = self._tasks[task_id]
        return self._success_response(task.to_dict(), request_id)

    async def _handle_list_tasks(
        self,
        params: dict,
        request_id: str | None,
    ) -> JSONResponse:
        """Handle ListTasks RPC method."""
        limit = params.get("limit", 50)
        offset = params.get("offset", 0)

        tasks = list(self._tasks.values())[offset:offset + limit]
        return self._success_response({
            "tasks": [t.to_dict() for t in tasks],
            "total": len(self._tasks),
        }, request_id)

    async def _handle_cancel_task(
        self,
        params: dict,
        request_id: str | None,
    ) -> JSONResponse:
        """Handle CancelTask RPC method."""
        task_id = params.get("taskId")

        if not task_id or task_id not in self._tasks:
            return self._error_response(-32001, "Task not found", request_id)

        task = self._tasks[task_id]

        if task.is_terminal:
            return self._error_response(-32002, "Task already completed", request_id)

        task.update_state(TaskState.CANCELLED)
        await self.handler.on_task_cancelled(task)

        return self._success_response(task.to_dict(), request_id)

    def _success_response(self, result: dict, request_id: str | None) -> JSONResponse:
        """Create a JSON-RPC success response."""
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "result": result,
            "id": request_id,
        })

    def _error_response(
        self,
        code: int,
        message: str,
        request_id: str | None,
    ) -> JSONResponse:
        """Create a JSON-RPC error response."""
        return JSONResponse(content={
            "jsonrpc": "2.0",
            "error": {
                "code": code,
                "message": message,
            },
            "id": request_id,
        })

    def get_app(self) -> FastAPI:
        """Get the FastAPI application."""
        return self._app

    def get_task(self, task_id: str) -> Task | None:
        """Get a task by ID."""
        return self._tasks.get(task_id)

    def list_tasks(self) -> list[Task]:
        """List all tasks."""
        return list(self._tasks.values())


def create_langchain_agent_handler(
    agent_executor,
    agent_card: AgentCard,
) -> A2AAgentHandler:
    """Create an A2A handler from a LangChain agent executor.

    Args:
        agent_executor: LangChain AgentExecutor instance
        agent_card: Agent card describing the agent

    Returns:
        A2AAgentHandler implementation

    Example:
        from langchain.agents import AgentExecutor

        executor = AgentExecutor(agent=agent, tools=tools)
        card = AgentCard(name="My Agent", description="...")

        handler = create_langchain_agent_handler(executor, card)
        server = A2AServer(handler)
    """

    class LangChainA2AHandler(A2AAgentHandler):
        def __init__(self):
            self.executor = agent_executor
            self.card = agent_card

        def get_agent_card(self) -> AgentCard:
            return self.card

        async def handle_message(self, message: Message, task: Task) -> Message:
            # Convert A2A message to LangChain format
            result = await self.executor.ainvoke({
                "input": message.text,
            })

            output = result.get("output", str(result))
            return Message.agent_message(output)

        async def handle_stream(
            self,
            message: Message,
            task: Task,
        ) -> AsyncIterator[str]:
            async for event in self.executor.astream_events(
                {"input": message.text},
                version="v2",
            ):
                if event.get("event") == "on_chat_model_stream":
                    chunk = event.get("data", {}).get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield f"data: {json.dumps({'type': 'token', 'content': chunk.content})}\n\n"

            # Send completion
            result = await self.executor.ainvoke({"input": message.text})
            output = result.get("output", str(result))
            response = Message.agent_message(output)
            task.add_message(response)

            yield f"data: {json.dumps({'type': 'done', 'message': response.to_dict()})}\n\n"

    return LangChainA2AHandler()
