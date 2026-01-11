# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/claude-code) when working with code in this repository.

## Project Overview

LangChain Agent Starter Pack - a production-ready agent framework for GCP with three templates:
- **langchain_base**: Traditional LangChain ReAct agents with middleware
- **langgraph_base**: Graph-based stateful agents with PostgreSQL checkpointing
- **deepagents_base**: Batteries-included autonomous agents with filesystem backends

## Common Commands

```bash
# Install the CLI tool
pip install -e .

# Create a new project from template
langchain-starter create my-project --template langgraph_base

# Run locally (from any template directory)
docker-compose up -d

# Run tests
pytest tests/ -v

# Linting
ruff check .
ruff format .

# Type checking
mypy app/
```

## Architecture

### Repository Structure
```
langchain-agent-starter-pack/
├── cli/                    # CLI tool (langchain-starter command)
├── templates/
│   ├── langchain_base/     # FastAPI + LangChain ReAct agent
│   ├── langgraph_base/     # FastAPI + LangGraph StateGraph
│   └── deepagents_base/    # FastAPI + DeepAgents harness
├── shared/
│   ├── terraform/          # GCP infrastructure modules
│   ├── ci_cd/              # GitHub Actions + Cloud Build
│   └── docker/             # Base Dockerfiles
└── docs/
```

### Template Architecture (Common Pattern)
Each template follows this structure:
- `app/main.py` - FastAPI entry point with lifespan management
- `app/api/v1/routes.py` - API endpoints (chat, streaming, health)
- `app/core/config.py` - Pydantic settings with environment variables
- `app/core/middleware.py` - Request ID, logging, CORS, rate limiting
- `app/services/llm.py` - Multi-provider LLM factory (Vertex AI, Anthropic, OpenAI)
- `frontend/` - React/Next.js chat interface

### Key Patterns

**LLM Provider Abstraction** (`app/services/llm.py`):
- Factory pattern supporting vertexai, anthropic, openai providers
- Configured via `LLM_PROVIDER` and `LLM_MODEL` environment variables

**State Persistence** (langgraph_base):
- PostgreSQL checkpointer via `langgraph-checkpoint-postgres`
- Thread-based conversation management
- `app/core/checkpointer.py` manages connection lifecycle

**Streaming**:
- SSE endpoints at `/api/v1/chat/stream`
- Uses `astream_events` for token-by-token streaming

**DeepAgents Middleware** (deepagents_base):
- `app/agents/middleware/todo_list.py` - Task planning and tracking
- `app/agents/middleware/summarization.py` - Context compression at 150k+ tokens
- `app/agents/middleware/filesystem.py` - Backend-agnostic file operations
- `app/core/backends/` - Pluggable storage (State, Filesystem, GCS, Composite)

## Terraform Modules

Located in `shared/terraform/modules/`:
- `cloud_run` - Cloud Run service deployment
- `database` - Cloud SQL PostgreSQL with pgvector
- `secrets` - Secret Manager for API keys
- `iam` - Service accounts and Workload Identity
- `networking` - VPC, subnets, VPC connector
- `monitoring` - Dashboards and alerting
- `artifact_registry` - Container registry
- `vertex_ai_search` - RAG data store and search app

Deploy environments are in `shared/terraform/environments/{dev,staging,prod}`.

## Environment Variables

Required for all templates:
- `LLM_PROVIDER` - vertexai, anthropic, or openai
- `LLM_MODEL` - Model name (e.g., gemini-2.0-flash-exp)
- `GCP_PROJECT_ID` - Google Cloud project

Provider-specific:
- `GOOGLE_CLOUD_PROJECT` - For Vertex AI
- `ANTHROPIC_API_KEY` - For Anthropic
- `OPENAI_API_KEY` - For OpenAI

Optional:
- `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` - For LangSmith tracing
- `DATABASE_URL` - PostgreSQL connection (langgraph_base)

DeepAgents-specific:
- `STORAGE_BACKEND` - state, filesystem, gcs, or composite
- `STORAGE_PATH` - Local workspace path (default: ./workspace)
- `GCS_BUCKET` - GCS bucket for cloud storage backend

## CI/CD

GitHub Actions workflows in `shared/ci_cd/github_actions/`:
- `build.yml` - Build and push to Artifact Registry
- `deploy-{dev,staging,prod}.yml` - Environment deployments
- `terraform-plan.yml` - Plan on PR
- `terraform-apply.yml` - Apply on merge to main

Uses Workload Identity Federation - no service account keys needed.
