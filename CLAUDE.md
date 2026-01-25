# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/claude-code) when working with code in this repository.

## Project Overview

LangChain Agent Starter Pack - a production-ready agent framework for GCP with three templates and six multi-agent patterns:

**Templates:**
- **langchain_base**: Traditional LangChain ReAct agents with middleware stack
- **langgraph_base**: Graph-based stateful agents with PostgreSQL checkpointing
- **deepagents_base**: Batteries-included autonomous agents with filesystem backends

**Multi-Agent Patterns:**
- **supervisor**: Central coordinator routes to specialized workers
- **parallel**: Concurrent execution with semaphore control
- **hierarchical**: Multi-level supervisor hierarchy
- **network**: Peer-to-peer A2A protocol communication
- **human-in-loop**: Human approval gates for critical decisions
- **single**: Traditional ReAct + Tools (default)

## Common Commands

```bash
# Install the CLI tool (from repo root)
pip install -e .

# After publishing to PyPI, zero-install with uvx:
# uvx langchain-agent-starter create

# Interactive wizard (launches when no project name given)
agent-starter create

# Create a new project from template (single agent)
agent-starter create my-project --template langgraph_base

# Create with multi-agent pattern
agent-starter create my-project --template langgraph_base --pattern supervisor
agent-starter create my-project --template deepagents_base --pattern parallel --skills

# Create with harness components
agent-starter create my-project --template langchain_base --harness

# Interactive pattern suggestion
agent-starter create my-project --suggest-pattern

# Enhance existing projects with infrastructure
agent-starter enhance --all --dry-run          # Preview all changes
agent-starter enhance --cicd github            # Add GitHub Actions
agent-starter enhance --cicd cloudbuild        # Add Cloud Build
agent-starter enhance --terraform              # Add Terraform modules
agent-starter enhance --monitoring             # Add Cloud Monitoring
agent-starter enhance --docker                 # Add Dockerfile + docker-compose
agent-starter enhance --harness                # Add all harness components
agent-starter enhance --harness-tools          # Add just filesystem tools
agent-starter enhance --harness-backends       # Add just storage backends
agent-starter enhance --harness-middleware     # Add just middleware
agent-starter enhance --harness-checkpointing  # Add just checkpointing
agent-starter enhance --all --dir ./my-project # Enhance specific directory

# Pattern management commands
agent-starter patterns list                    # List all patterns
agent-starter patterns list --verbose          # Detailed pattern info
agent-starter patterns suggest "requirements"  # Get recommendations
agent-starter patterns show supervisor         # Show specific pattern

# Run locally (from any template directory)
docker-compose up -d

# Deploy to GCP
agent-starter deploy --env dev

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
├── cli/                        # CLI tool (agent-starter command)
│   ├── __main__.py             # Entry point for uvx/python -m cli
│   ├── main.py                 # Main CLI with create, deploy, enhance, patterns commands
│   └── commands/
│       ├── patterns.py         # Pattern list/suggest/show commands
│       ├── wizard.py           # Interactive project creation wizard
│       └── enhance.py          # Add infrastructure to existing projects
├── templates/
│   ├── langchain_base/         # FastAPI + LangChain ReAct agent
│   ├── langgraph_base/         # FastAPI + LangGraph StateGraph
│   │   └── app/graphs/patterns/  # Pattern graph implementations
│   └── deepagents_base/        # FastAPI + DeepAgents harness
├── shared/
│   ├── harness/                # Universal harness components (NEW)
│   │   ├── backends/           # Storage backends (state, filesystem, gcs, composite)
│   │   ├── middleware/         # Middleware (filesystem, todo_list, summarization)
│   │   ├── tools/              # Filesystem tools for agents
│   │   ├── checkpointing/      # PostgreSQL and memory checkpointers
│   │   └── config.py           # Harness configuration
│   ├── subagents/              # Sub-agent framework
│   │   ├── types.py            # Skill, SubAgentResult, LLMSubAgentResult
│   │   ├── subagent.py         # Simple parallel SubAgent
│   │   ├── llm_subagent.py     # LLM-powered SubAgent
│   │   └── orchestrator.py     # SubAgentOrchestrator, LLMSubAgentOrchestrator
│   ├── patterns/               # Pattern catalog
│   │   ├── catalog.py          # AgentPattern definitions (6 patterns)
│   │   ├── prompts.py          # Suggester prompts
│   │   └── suggester_agent.py  # PatternSuggesterAgent
│   ├── skills/                 # Agent skills framework
│   ├── a2a/                    # Agent-to-Agent protocol
│   ├── multimodal/             # Image/audio/video support
│   ├── data_ingestion/         # RAG pipeline
│   ├── terraform/              # GCP infrastructure modules
│   ├── ci_cd/                  # GitHub Actions + Cloud Build
│   └── docker/                 # Base Dockerfiles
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

### Multi-Agent Pattern Files (when --pattern is used)
- `app/shared/subagents/` - Copied from shared/subagents/
- `app/shared/patterns/` - Copied from shared/patterns/
- `app/shared/skills/` - Copied from shared/skills/ (with --skills flag)
- `app/agents/workers/` - Worker agents (supervisor pattern)
- `app/graphs/patterns/` - Pattern graph implementations (langgraph_base)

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

**DeepAgents Middleware** (deepagents_base only):
- `app/agents/middleware/todo_list.py` - Task planning and tracking
- `app/agents/middleware/summarization.py` - Context compression at 85% of max tokens
- `app/agents/middleware/filesystem_middleware.py` - Evict large tool results to files
- `app/core/backends/` - Pluggable storage (State, Filesystem, GCS, Composite)
- `app/agents/tools/filesystem.py` - Sandboxed filesystem tools (ls, read_file, write_file, edit_file, glob_files, grep)
- `app/services/skills.py` - Skills framework (SkillLoader, SkillRegistry, SkillExecutor)
- `app/agents/subagents/` - Subagent orchestration (SubAgent, ToolSubAgent, LLMSubAgent, SubAgentOrchestrator)

**Sub-Agent Framework** (`shared/subagents/`):
- `SubAgent` - Simple parallel execution of analysis tasks
- `LLMSubAgent` - LLM-powered intelligent analysis with tool calling
- `SubAgentOrchestrator` - Coordinates multiple sub-agents in workflows
- `run_subagents_parallel()` - Run skills concurrently with semaphore control

**Pattern Catalog** (`shared/patterns/`):
- `AgentPattern` dataclass with use_cases, anti_patterns, complexity
- `PatternSuggesterAgent` - LLM-powered pattern recommendation
- Rule-based fallback suggestion via keyword matching

## Interactive Wizard

The `agent-starter create` command launches an interactive wizard when no project name is provided:

```bash
agent-starter create
```

The wizard guides through:
1. Project name (with validation)
2. Template selection (langchain_base, langgraph_base, deepagents_base)
3. Multi-agent pattern selection (filtered by template compatibility)
4. Optional features (Skills, A2A Protocol, Monitoring)
5. GCP configuration (Project ID, Region)
6. Integration options (RAG, LangSmith)

## Enhance Command

Add infrastructure to existing projects without starting from a template:

```bash
# Preview all changes
agent-starter enhance --all --dry-run

# Add specific components
agent-starter enhance --cicd github     # GitHub Actions workflows
agent-starter enhance --cicd cloudbuild # Cloud Build configuration
agent-starter enhance --terraform       # Terraform modules
agent-starter enhance --monitoring      # Cloud Monitoring setup
agent-starter enhance --docker          # Dockerfile + docker-compose

# Enhance a specific directory
agent-starter enhance --all --dir ./my-existing-project
```

The enhance command:
- Detects existing infrastructure (Terraform, CI/CD, Docker, monitoring, harness)
- Identifies project type (langchain, langgraph, deepagents)
- Only adds missing components
- Supports dry-run mode for previewing changes

### Harness Enhancement Options

```bash
# Add all harness components
agent-starter enhance --harness

# Add specific harness components
agent-starter enhance --harness-tools          # Filesystem tools (includes backends + middleware)
agent-starter enhance --harness-backends       # Just storage backends
agent-starter enhance --harness-middleware     # Middleware (includes backends)
agent-starter enhance --harness-checkpointing  # Just checkpointing module
```

## Multi-Agent Pattern Usage

### Creating Projects with Patterns

```bash
# Supervisor pattern (langgraph_base or deepagents_base)
agent-starter create my-app --template langgraph_base --pattern supervisor
# Creates: app/agents/workers/, app/graphs/patterns/supervisor.py

# Parallel pattern with skills
agent-starter create my-app --template deepagents_base --pattern parallel --skills
# Creates: app/agents/parallel_orchestrator.py, skills/example_analyzer/

# Human-in-loop pattern (langgraph_base only)
agent-starter create my-app --template langgraph_base --pattern human-in-loop
# Creates: app/graphs/patterns/human_in_loop.py

# Network pattern (any template)
agent-starter create my-app --template langgraph_base --pattern network
# Copies: shared/a2a/ to app/shared/a2a/
```

### Pattern-Template Compatibility

| Pattern | langchain_base | langgraph_base | deepagents_base |
|---------|---------------|----------------|-----------------|
| single | ✅ | ✅ | - |
| supervisor | - | ✅ | ✅ |
| parallel | - | ✅ | ✅ |
| hierarchical | - | ✅ | - |
| network | ✅ | ✅ | ✅ |
| human-in-loop | - | ✅ | - |

### Template Feature Comparison

| Feature | langchain_base | langgraph_base | deepagents_base |
|---------|----------------|----------------|-----------------|
| ReAct Agent | ✅ | - | - |
| StateGraph | - | ✅ | - |
| Autonomous Agent | - | - | ✅ |
| Basic Tools (calc, search, rag) | ✅ | ✅ | ✅ |
| **Filesystem Tools** | ✅ (addon) | ✅ (addon) | ✅ (default) |
| **Storage Backends** | ✅ (addon) | ✅ (addon) | ✅ (default) |
| **Middleware Stack** | ✅ (addon) | ✅ (addon) | ✅ (default) |
| **Subagent Framework** | ✅ (addon) | ✅ (addon) | ✅ (default) |
| **Skills Framework** | ✅ (addon) | ✅ (addon) | ✅ (default) |
| **PostgreSQL Checkpointing** | ✅ (addon) | ✅ (default) | ✅ (addon) |

*All harness components are now available across all templates via `--harness` flag or `enhance` command.*

## Universal Harness Module

The harness module (`shared/harness/`) provides foundational infrastructure for production agents:

### Rationale
- **Anthropic**: Long-running agents need structured storage, progress tracking, and session management
- **Phil Schmid**: Agent harness = "Operating System" layer - every agent needs context curation, filesystem access, and sub-agent management
- **LangChain**: Modular approach with skills, subagents, and configurable backends is the recommended pattern

### Components

**Storage Backends** (`shared/harness/backends/`):
- `StateBackend` - In-memory ephemeral storage for testing
- `FilesystemBackend` - Local disk with path sandboxing
- `GCSBackend` - Google Cloud Storage for distributed deployments
- `CompositeBackend` - Hybrid routing based on path prefixes

**Middleware** (`shared/harness/middleware/`):
- `FilesystemMiddleware` - File operations wrapper
- `TodoListMiddleware` - Task planning and progress tracking
- `SummarizationMiddleware` - Context compression for long conversations

**Tools** (`shared/harness/tools/`):
- `get_filesystem_tools()` - Returns 7 LangChain tools: read_file, write_file, list_directory, glob_files, search_in_file, delete_file, file_info

**Checkpointing** (`shared/harness/checkpointing/`):
- `get_postgres_checkpointer()` - PostgreSQL state persistence
- `get_memory_checkpointer()` - In-memory for development

### Usage

```bash
# Create project with harness
agent-starter create my-app --template langchain_base --harness

# Add harness to existing project
agent-starter enhance --harness
```

```python
from shared.harness import (
    create_backend,
    FilesystemMiddleware,
    get_filesystem_tools,
    get_checkpointer,
)

# Set up storage
backend = create_backend(backend_type="filesystem", storage_path="./workspace")

# Set up middleware
fs = FilesystemMiddleware(backend=backend)

# Get tools for agent
tools = get_filesystem_tools(fs)

# Set up checkpointing
checkpointer = await get_checkpointer(backend="postgres", database_url=db_url)
```

### Environment Variables

Harness-specific (available when harness is enabled):
- `HARNESS_ENABLED` - Master switch for harness components
- `FILESYSTEM_TOOLS_ENABLED` - Enable filesystem tools
- `STORAGE_BACKEND` - state, filesystem, gcs, or composite
- `WORKSPACE_PATH` - Local workspace path (default: ./workspace)
- `GCS_BUCKET` - GCS bucket for cloud storage
- `MIDDLEWARE_ENABLED` - Enable middleware stack
- `MAX_CONTEXT_TOKENS` - Maximum context window (default: 128000)
- `SUMMARIZATION_THRESHOLD` - Trigger summarization at % (default: 0.85)
- `CHECKPOINTING_ENABLED` - Enable state checkpointing
- `CHECKPOINTING_BACKEND` - postgres or memory

### Using Sub-Agents Programmatically

```python
from shared.subagents import run_subagents_parallel, SubAgentOrchestrator

# Simple parallel execution
results = await run_subagents_parallel(
    skills=skill_list,
    file_paths=files,
    max_concurrent=10,
)

# With orchestrator
orchestrator = SubAgentOrchestrator(skills=skills, file_paths=files)
results = await orchestrator.run_analysis_phase()
report = orchestrator.generate_report(results)
```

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

Multi-agent specific (auto-set by CLI):
- `AGENT_PATTERN` - Pattern name (supervisor, parallel, etc.)
- `SKILLS_ENABLED` - Whether skills framework is enabled

DeepAgents-specific (deepagents_base only):
- `STORAGE_BACKEND` - state, filesystem, gcs, or composite
- `WORKSPACE_PATH` - Local workspace path (default: ./workspace)
- `GCS_BUCKET` - GCS bucket for cloud storage backend
- `MAX_CONTEXT_TOKENS` - Maximum context window (default: 128000)
- `SUMMARIZATION_THRESHOLD` - Trigger summarization at % (default: 0.85)
- `EVICTION_THRESHOLD_TOKENS` - Token limit for filesystem eviction (default: 20000)
- `MAX_CONCURRENT_SUBAGENTS` - Parallel subagent limit (default: 10)
- `SUBAGENT_TIMEOUT` - Subagent timeout in seconds (default: 120)
- `SKILLS_DIRECTORY` - Skills directory path (default: ./skills)

## CI/CD

GitHub Actions workflows in `shared/ci_cd/github_actions/`:
- `build.yml` - Build and push to Artifact Registry
- `deploy-{dev,staging,prod}.yml` - Environment deployments
- `terraform-plan.yml` - Plan on PR
- `terraform-apply.yml` - Apply on merge to main

Uses Workload Identity Federation - no service account keys needed.

## Adding a New Pattern

1. Add pattern definition in `shared/patterns/catalog.py`:
```python
MY_PATTERN = AgentPattern(
    id="my-pattern",
    name="My Pattern",
    description="...",
    category=PatternCategory.ORCHESTRATION,
    use_cases=["..."],
    complexity=PatternComplexity.MEDIUM,
    templates=["langgraph_base"],
)
PATTERN_CATALOG["my-pattern"] = MY_PATTERN
```

2. Add to CLI Pattern enum in `cli/main.py`:
```python
class Pattern(str, Enum):
    MY_PATTERN = "my-pattern"
```

3. Add template compatibility in `PATTERN_TEMPLATE_COMPATIBILITY`

4. Implement scaffolding in `_scaffold_pattern()` function

5. Add pattern graph in `templates/langgraph_base/app/graphs/patterns/`

## Key Files Reference

| File | Purpose |
|------|---------|
| `cli/main.py` | Main CLI with create, deploy, enhance, patterns commands |
| `cli/__main__.py` | Entry point for uvx/pipx zero-install execution |
| `cli/commands/wizard.py` | Interactive project creation wizard |
| `cli/commands/enhance.py` | Add infrastructure to existing projects |
| `cli/commands/patterns.py` | Pattern list/suggest/show subcommands |
| **Harness Module** | |
| `shared/harness/__init__.py` | Universal harness exports |
| `shared/harness/backends/` | Storage backends (state, filesystem, gcs, composite) |
| `shared/harness/middleware/` | Middleware (filesystem, todo_list, summarization) |
| `shared/harness/tools/filesystem.py` | LangChain filesystem tools |
| `shared/harness/checkpointing/` | PostgreSQL and memory checkpointers |
| `shared/harness/config.py` | HarnessConfig dataclass |
| **Sub-Agent Framework** | |
| `shared/subagents/subagent.py` | Simple SubAgent for parallel execution |
| `shared/subagents/llm_subagent.py` | LLM-powered SubAgent |
| `shared/subagents/orchestrator.py` | Sub-agent orchestration |
| **Patterns** | |
| `shared/patterns/catalog.py` | AgentPattern definitions |
| `shared/patterns/suggester_agent.py` | PatternSuggesterAgent |
| **Templates** | |
| `templates/langgraph_base/app/graphs/patterns/` | Pattern graph implementations |
| `templates/langgraph_base/app/graphs/state.py` | State definitions including SupervisorState |
| `templates/deepagents_base/app/agents/tools/filesystem.py` | Filesystem tools (ls, read_file, write_file, etc.) |
| `templates/deepagents_base/app/core/backends/` | Storage backends (state, filesystem, gcs, composite) |
| `templates/deepagents_base/app/agents/middleware/` | Middleware (todo_list, summarization, filesystem) |
| `templates/deepagents_base/app/agents/subagents/` | Subagent system (base, orchestrator, parallel) |
| `templates/deepagents_base/app/services/skills.py` | Skills framework (loader, registry, executor) |
