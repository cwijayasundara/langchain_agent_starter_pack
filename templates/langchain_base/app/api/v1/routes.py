"""API routes for the agent service."""

import json
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.agents import run_agent, stream_agent
from app.api.v1.schemas import (
    ChatRequest,
    ChatResponse,
    ErrorResponse,
    HealthResponse,
    StreamRequest,
)
from app.core.config import get_settings
from app.core.logging import get_logger
from app.services.memory import conversation_memory, save_exchange

logger = get_logger(__name__)
router = APIRouter()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Health check endpoint",
)
async def health_check() -> HealthResponse:
    """Check if the service is healthy."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.env,
    )


@router.post(
    "/chat",
    response_model=ChatResponse,
    responses={
        400: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
    tags=["Chat"],
    summary="Send a message to the agent",
)
@limiter.limit("60/minute")
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    """
    Send a message to the AI agent and get a response.

    The agent has access to various tools including:
    - Calculator for mathematical operations
    - Web search for current information
    - Knowledge base search for internal documents (if configured)

    The response includes the agent's output and any intermediate reasoning steps.
    """
    try:
        # Convert history to expected format
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in body.history
        ]

        result = await run_agent(
            query=body.message,
            chat_history=history,
            provider=body.provider,
            model=body.model,
        )

        return ChatResponse(
            output=result["output"],
            intermediate_steps=result.get("intermediate_steps", []),
        )

    except ValueError as e:
        logger.warning("chat_validation_error", error=str(e))
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        logger.exception("chat_error", error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"An error occurred while processing your request: {e}",
        )


@router.post(
    "/chat/stream",
    tags=["Chat"],
    summary="Stream a conversation with the agent",
)
@limiter.limit("60/minute")
async def chat_stream(request: Request, body: StreamRequest):
    """
    Stream a conversation with the AI agent using Server-Sent Events.

    The response is a stream of events:
    - token: Individual tokens as they are generated
    - tool_start: When a tool starts executing
    - tool_end: When a tool finishes executing
    - done: Final response with complete output
    - error: If an error occurs

    Optionally provide a conversation_id to persist the conversation.
    """
    request_id = str(uuid.uuid4())

    # Convert history to expected format
    history = [
        {"role": msg.role, "content": msg.content}
        for msg in body.history
    ]

    async def event_generator() -> AsyncGenerator[str, None]:
        final_output = ""
        try:
            async for event in stream_agent(
                query=body.message,
                chat_history=history,
                provider=body.provider,
                model=body.model,
                request_id=request_id,
            ):
                # Format as SSE
                yield f"data: {json.dumps(event)}\n\n"

                if event.get("type") == "done":
                    final_output = event.get("output", "")

            # Save to memory if conversation_id provided
            if body.conversation_id and final_output:
                save_exchange(body.conversation_id, body.message, final_output)

        except Exception as e:
            logger.exception("stream_error", request_id=request_id, error=str(e))
            yield f"data: {json.dumps({'type': 'error', 'output': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Request-ID": request_id,
        },
    )


@router.get(
    "/conversations/{conversation_id}",
    tags=["Memory"],
    summary="Get conversation history",
)
async def get_conversation(conversation_id: str) -> dict:
    """Get the history of a specific conversation."""
    info = conversation_memory.get_conversation_info(conversation_id)
    if not info:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = conversation_memory.get_recent_messages(conversation_id, limit=100)
    return {
        "conversation_id": conversation_id,
        "info": info,
        "messages": messages,
    }


@router.delete(
    "/conversations/{conversation_id}",
    tags=["Memory"],
    summary="Delete a conversation",
)
async def delete_conversation(conversation_id: str) -> dict:
    """Delete a conversation's history."""
    if conversation_memory.clear_conversation(conversation_id):
        return {"deleted": True, "conversation_id": conversation_id}
    raise HTTPException(status_code=404, detail="Conversation not found")


@router.get(
    "/conversations",
    tags=["Memory"],
    summary="List all conversations",
)
async def list_conversations(limit: int = 50) -> dict:
    """List all conversations with metadata."""
    return {
        "conversations": conversation_memory.list_conversations(limit=limit),
    }


@router.get(
    "/providers",
    tags=["Info"],
    summary="List available LLM providers",
)
async def list_providers() -> dict:
    """List available LLM providers and their configuration status."""
    settings = get_settings()

    return {
        "default_provider": settings.default_llm_provider,
        "default_model": settings.default_model,
        "providers": {
            "vertexai": {
                "available": True,
                "location": settings.vertexai_location,
            },
            "anthropic": {
                "available": settings.anthropic_api_key is not None,
            },
            "openai": {
                "available": settings.openai_api_key is not None,
            },
        },
        "rag_enabled": settings.search_engine_id is not None,
    }
