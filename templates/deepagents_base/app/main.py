"""FastAPI application for DeepAgents service."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1.routes import router as v1_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.core.middleware import setup_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    setup_logging()
    logger = get_logger(__name__)
    settings = get_settings()

    # Configure LangSmith
    if settings.langsmith_tracing and settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key.get_secret_value()
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
        os.environ["LANGSMITH_TRACING"] = "true"

    logger.info(
        "application_started",
        project=settings.project_name,
        environment=settings.env,
        storage_backend=settings.storage_backend,
    )

    yield

    logger.info("application_shutdown")


def create_app() -> FastAPI:
    """Create FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.project_name} API",
        description="DeepAgents Harness with middleware and pluggable backends",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        lifespan=lifespan,
    )

    setup_middleware(app)
    app.include_router(v1_router, prefix=settings.api_prefix)

    @app.get("/", include_in_schema=False)
    async def root():
        return JSONResponse({
            "name": settings.project_name,
            "type": "deepagents",
            "version": "0.1.0",
            "storage_backend": settings.storage_backend,
        })

    @app.get("/health", include_in_schema=False)
    async def health():
        return JSONResponse({
            "status": "healthy",
            "environment": settings.env,
            "storage_backend": settings.storage_backend,
        })

    return app


app = create_app()
