"""API routes for LangGraph agent service."""

import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.v1.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    StreamEvent,
)
from app.core.checkpointer import checkpointer_manager
from app.core.config import get_settings
from app.core.logging import get_logger
from app.graphs.react_graph import compile_react_graph

logger = get_logger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Check service health."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.env,
    )


@router.post("/chat", response_model=ChatResponse, tags=["Chat"])
@limiter.limit("60/minute")
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    """Send a message to the agent."""
    try:
        checkpointer = checkpointer_manager.checkpointer

        # Compile graph with checkpointer
        graph = compile_react_graph(
            provider=body.provider,
            model=body.model,
            checkpointer=checkpointer,
        )

        # Build initial state
        messages = [HumanMessage(content=body.message)]

        # Add history if provided
        for msg in body.history:
            if msg.role == "user":
                messages.insert(-1, HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                from langchain_core.messages import AIMessage
                messages.insert(-1, AIMessage(content=msg.content))

        # Create thread config for persistence
        thread_id = body.thread_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": thread_id}}

        # Run the graph
        result = await graph.ainvoke(
            {"messages": messages, "step_count": 0},
            config=config,
        )

        # Extract final response
        final_message = result["messages"][-1]
        output = final_message.content if hasattr(final_message, "content") else str(final_message)

        # Extract intermediate steps
        steps = []
        for msg in result["messages"]:
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                for tc in msg.tool_calls:
                    steps.append({
                        "tool": tc["name"],
                        "input": tc["args"],
                        "output": "",  # Filled from ToolMessage
                    })

        return ChatResponse(
            output=output,
            thread_id=thread_id,
            intermediate_steps=steps,
        )

    except Exception as e:
        logger.exception("chat_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/stream", tags=["Chat"])
@limiter.limit("60/minute")
async def chat_stream(request: Request, body: ChatRequest) -> StreamingResponse:
    """Stream agent responses."""

    async def generate() -> AsyncGenerator[str, None]:
        try:
            checkpointer = checkpointer_manager.checkpointer
            graph = compile_react_graph(
                provider=body.provider,
                model=body.model,
                checkpointer=checkpointer,
            )

            messages = [HumanMessage(content=body.message)]
            thread_id = body.thread_id or str(uuid.uuid4())
            config = {"configurable": {"thread_id": thread_id}}

            async for event in graph.astream_events(
                {"messages": messages, "step_count": 0},
                config=config,
                version="v2",
            ):
                event_type = event.get("event")
                data = event.get("data", {})

                if event_type == "on_chat_model_stream":
                    chunk = data.get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield f"data: {StreamEvent(type='token', content=chunk.content).model_dump_json()}\n\n"

                elif event_type == "on_tool_start":
                    tool_name = event.get("name", "unknown")
                    yield f"data: {StreamEvent(type='tool_start', tool=tool_name).model_dump_json()}\n\n"

                elif event_type == "on_tool_end":
                    tool_name = event.get("name", "unknown")
                    output = str(data.get("output", ""))[:200]
                    yield f"data: {StreamEvent(type='tool_end', tool=tool_name, content=output).model_dump_json()}\n\n"

            yield f"data: {StreamEvent(type='done', thread_id=thread_id).model_dump_json()}\n\n"

        except Exception as e:
            logger.exception("stream_error", error=str(e))
            yield f"data: {StreamEvent(type='error', content=str(e)).model_dump_json()}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/threads/{thread_id}/history", tags=["Threads"])
async def get_thread_history(thread_id: str):
    """Get conversation history for a thread."""
    checkpointer = checkpointer_manager.checkpointer

    if not checkpointer:
        raise HTTPException(status_code=503, detail="Persistence not configured")

    try:
        config = {"configurable": {"thread_id": thread_id}}
        state = await checkpointer.aget(config)

        if not state:
            raise HTTPException(status_code=404, detail="Thread not found")

        messages = state.values.get("messages", [])

        return {
            "thread_id": thread_id,
            "messages": [
                {
                    "role": "user" if msg.type == "human" else "assistant",
                    "content": msg.content,
                }
                for msg in messages
                if hasattr(msg, "content")
            ],
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("get_history_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))
