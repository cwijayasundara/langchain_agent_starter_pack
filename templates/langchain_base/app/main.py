"""FastAPI application entry point."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1 import router as v1_router
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.core.middleware import setup_middleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    setup_logging()
    logger = get_logger(__name__)
    settings = get_settings()

    # Configure LangSmith tracing
    if settings.langsmith_tracing and settings.langsmith_api_key:
        os.environ["LANGSMITH_API_KEY"] = settings.langsmith_api_key.get_secret_value()
        os.environ["LANGSMITH_PROJECT"] = settings.langsmith_project
        os.environ["LANGSMITH_TRACING"] = "true"
        logger.info("langsmith_tracing_enabled", project=settings.langsmith_project)

    logger.info(
        "application_started",
        project=settings.project_name,
        environment=settings.env,
        llm_provider=settings.default_llm_provider,
    )

    yield

    # Shutdown
    logger.info("application_shutdown")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.project_name} API",
        description="LangChain Agent API with ReAct pattern",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # Setup middleware
    setup_middleware(app)

    # Include routers
    app.include_router(v1_router, prefix=settings.api_prefix)

    # Root endpoint
    @app.get("/", include_in_schema=False)
    async def root():
        return JSONResponse({
            "name": settings.project_name,
            "version": "0.1.0",
            "docs": f"{settings.api_prefix}/docs" if not settings.is_production else None,
        })

    # Health check at root level
    @app.get("/health", include_in_schema=False)
    async def health():
        return JSONResponse({
            "status": "healthy",
            "environment": settings.env,
        })

    return app


# Create application instance
app = create_app()
