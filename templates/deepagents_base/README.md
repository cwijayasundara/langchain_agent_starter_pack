# DeepAgents Harness Template

A batteries-included autonomous agent framework with middleware and pluggable storage backends.

## Features

- **Todo List Planning**: Break down complex tasks into trackable subtasks
- **Context Summarization**: Automatic context compression at 150k+ tokens
- **Pluggable Backends**: State, Filesystem, GCS, or Composite storage
- **Large Result Eviction**: Auto-writes large tool outputs to files
- **Streaming Support**: Real-time SSE streaming of agent execution
- **Multi-Provider LLM**: Vertex AI, Anthropic, OpenAI support

## Quick Start

```bash
# Configure environment
cp .env.example .env

# Start services
docker-compose up -d

# Access
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
# Frontend: http://localhost:3000
```

## API Endpoints

### Execute Task
```bash
curl -X POST http://localhost:8000/api/v1/task \
  -H "Content-Type: application/json" \
  -d '{"message": "Create a Python script that calculates fibonacci numbers"}'
```

### Stream Task Execution
```bash
curl -X POST http://localhost:8000/api/v1/task/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Analyze the files in /workspace and create a summary"}'
```

### Get Task Progress
```bash
curl http://localhost:8000/api/v1/task/{task_id}/progress
```

### File Operations
```bash
# List files
curl http://localhost:8000/api/v1/files?path=/

# Read file
curl http://localhost:8000/api/v1/files/read?path=/example.txt

# Write file
curl -X POST http://localhost:8000/api/v1/files/write \
  -H "Content-Type: application/json" \
  -d '{"path": "/example.txt", "content": "Hello World"}'
```

## Storage Backends

### State Backend (Ephemeral)
```bash
STORAGE_BACKEND=state
```
In-memory storage, data lost on restart. Good for testing.

### Filesystem Backend (Default)
```bash
STORAGE_BACKEND=filesystem
STORAGE_PATH=./workspace
```
Local disk storage. Good for development and single-instance deployments.

### GCS Backend (Cloud)
```bash
STORAGE_BACKEND=gcs
GCS_BUCKET=my-agent-workspace
```
Google Cloud Storage. Good for distributed deployments.

### Composite Backend (Hybrid)
```bash
STORAGE_BACKEND=composite
STORAGE_PATH=./workspace
GCS_BUCKET=my-agent-artifacts
```
Routes paths to different backends:
- `/tmp/*` -> State (ephemeral)
- `/workspace/*` -> Filesystem (local)
- `/artifacts/*` -> GCS (persistent)

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    DeepAgent                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  │
│  │  Todo List  │  │ Summarizer  │  │ Filesystem  │  │
│  │ Middleware  │  │ Middleware  │  │ Middleware  │  │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  │
│         │                │                │          │
│  ┌──────┴────────────────┴────────────────┴──────┐  │
│  │              LangGraph StateGraph              │  │
│  │  ┌─────────┐              ┌─────────────────┐  │  │
│  │  │  Agent  │◄────────────▶│  Tool Executor  │  │  │
│  │  │  Node   │              │      Node       │  │  │
│  │  └─────────┘              └─────────────────┘  │  │
│  └───────────────────────────────────────────────┘  │
│                          │                           │
│  ┌───────────────────────┴───────────────────────┐  │
│  │              Storage Backend                   │  │
│  │  State │ Filesystem │ GCS │ Composite          │  │
│  └───────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────┘
```

## Key Files

- `app/agents/deep_agent.py` - Main DeepAgent class
- `app/agents/middleware/` - Todo list, summarization, filesystem middleware
- `app/agents/tools/` - Filesystem and task management tools
- `app/core/backends/` - Storage backend implementations
- `app/api/v1/routes.py` - API endpoints with streaming

## Middleware Components

### Todo List Middleware
Enables task planning and tracking:
- Break down complex tasks
- Track progress with status updates
- Priority-based task ordering
- Context injection for agent awareness

### Summarization Middleware
Manages context window:
- Token counting with tiktoken
- Automatic summarization at threshold
- Preserves recent messages
- Large result eviction to files

### Filesystem Middleware
Abstracts file operations:
- Read/write/delete files
- Directory listing and glob
- Search within files
- Backend-agnostic API

## License

Apache 2.0
