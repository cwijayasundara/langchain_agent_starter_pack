"""API routes for DeepAgents service."""

import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.api.v1.schemas import (
    TaskRequest,
    TaskResponse,
    StreamEvent,
    TodoListResponse,
    FileRequest,
    FileResponse,
    HealthResponse,
)
from app.agents import DeepAgent
from app.agents.middleware.filesystem import FilesystemMiddleware
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# Store active agents by task_id for progress tracking
_active_agents: dict[str, DeepAgent] = {}


@router.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """Check service health."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        version="0.1.0",
        environment=settings.env,
        storage_backend=settings.storage_backend,
    )


@router.post("/task", response_model=TaskResponse, tags=["Tasks"])
@limiter.limit("30/minute")
async def execute_task(request: Request, body: TaskRequest) -> TaskResponse:
    """Execute a task using the DeepAgent."""
    try:
        task_id = body.task_id or str(uuid.uuid4())

        agent = DeepAgent(
            provider=body.provider,
            model=body.model,
            max_steps=body.max_steps,
        )

        _active_agents[task_id] = agent

        try:
            output = await agent.run(body.message, task_id=task_id)

            return TaskResponse(
                output=output,
                task_id=task_id,
                steps_taken=agent.max_steps,  # Would need to track actual steps
                todo_list=agent.get_todo_list(),
            )
        finally:
            _active_agents.pop(task_id, None)

    except Exception as e:
        logger.exception("task_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/task/stream", tags=["Tasks"])
@limiter.limit("30/minute")
async def stream_task(request: Request, body: TaskRequest) -> StreamingResponse:
    """Stream task execution events."""

    async def generate() -> AsyncGenerator[str, None]:
        task_id = body.task_id or str(uuid.uuid4())

        try:
            agent = DeepAgent(
                provider=body.provider,
                model=body.model,
                max_steps=body.max_steps,
            )

            _active_agents[task_id] = agent

            async for event in agent.stream(body.message, task_id=task_id):
                stream_event = StreamEvent(
                    type=event["type"],
                    content=event.get("content"),
                    tool=event.get("tool"),
                    output=event.get("output"),
                    task_id=event.get("task_id"),
                )
                yield f"data: {stream_event.model_dump_json()}\n\n"

        except Exception as e:
            logger.exception("stream_error", error=str(e))
            yield f"data: {StreamEvent(type='error', content=str(e)).model_dump_json()}\n\n"

        finally:
            _active_agents.pop(task_id, None)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@router.get("/task/{task_id}/progress", response_model=TodoListResponse, tags=["Tasks"])
async def get_task_progress(task_id: str) -> TodoListResponse:
    """Get progress for an active task."""
    agent = _active_agents.get(task_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Task not found or completed")

    todo_data = agent.get_progress()
    items = []
    for task in todo_data.get("tasks", []):
        items.append({
            "id": task["id"],
            "content": task["content"],
            "status": task["status"],
            "priority": task.get("priority", 0),
        })

    return TodoListResponse(
        task_id=task_id,
        items=items,
        markdown=agent.get_todo_list(),
    )


@router.get("/files", tags=["Files"])
async def list_files(path: str = "/") -> list[str]:
    """List files in workspace."""
    try:
        fs = FilesystemMiddleware()
        return await fs.list_directory(path)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail=f"Directory not found: {path}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/files/read", response_model=FileResponse, tags=["Files"])
async def read_file(path: str) -> FileResponse:
    """Read a file from workspace."""
    try:
        fs = FilesystemMiddleware()
        content = await fs.read_file(path)
        return FileResponse(success=True, path=path, content=content)
    except FileNotFoundError:
        return FileResponse(success=False, path=path, error="File not found")
    except Exception as e:
        return FileResponse(success=False, path=path, error=str(e))


@router.post("/files/write", response_model=FileResponse, tags=["Files"])
async def write_file(body: FileRequest) -> FileResponse:
    """Write a file to workspace."""
    if body.content is None:
        raise HTTPException(status_code=400, detail="Content required")

    try:
        fs = FilesystemMiddleware()
        await fs.write_file(body.path, body.content)
        return FileResponse(success=True, path=body.path)
    except Exception as e:
        return FileResponse(success=False, path=body.path, error=str(e))


@router.delete("/files", response_model=FileResponse, tags=["Files"])
async def delete_file(path: str) -> FileResponse:
    """Delete a file from workspace."""
    try:
        fs = FilesystemMiddleware()
        await fs.delete_file(path)
        return FileResponse(success=True, path=path)
    except FileNotFoundError:
        return FileResponse(success=False, path=path, error="File not found")
    except Exception as e:
        return FileResponse(success=False, path=path, error=str(e))
