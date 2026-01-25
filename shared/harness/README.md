# Universal Harness Module

The harness module provides **foundational infrastructure** for production agents. Based on research from Anthropic, Phil Schmid, and LangChain, these components are essential for building robust, long-running agents.

## Why Harness?

> "Agent harness = Operating System layer - every agent needs context curation, filesystem access, and sub-agent management" - Phil Schmid

These aren't "advanced features" - they're foundational infrastructure:

- **Structured Storage**: Agents need to read/write files safely
- **Progress Tracking**: Complex tasks require planning and status visibility
- **Context Management**: Long conversations require summarization
- **State Persistence**: Production agents need checkpointing for reliability

## Components

### Storage Backends

Pluggable storage abstraction supporting multiple backends:

```python
from shared.harness.backends import create_backend, FilesystemBackend

# Create explicitly
backend = FilesystemBackend(base_path="./workspace")

# Or use factory
backend = create_backend(
    backend_type="composite",
    storage_path="./workspace",
    gcs_bucket="my-bucket",
)
```

| Backend | Description | Use Case |
|---------|-------------|----------|
| `StateBackend` | In-memory ephemeral | Testing, temp workspace |
| `FilesystemBackend` | Local disk with sandboxing | Development, single-instance |
| `GCSBackend` | Google Cloud Storage | Distributed, persistent |
| `CompositeBackend` | Hybrid routing | Mix local + cloud |

### Middleware

```python
from shared.harness.middleware import (
    FilesystemMiddleware,
    TodoListMiddleware,
    SummarizationMiddleware,
)

# File operations
fs = FilesystemMiddleware(backend=backend)
content = await fs.read_file("/docs/readme.md")
await fs.write_file("/output/result.json", json_data)

# Task tracking
todo = TodoListMiddleware()
task = todo.add_task("Implement authentication", priority=10)
todo.update_status(task.id, TaskStatus.IN_PROGRESS)

# Context compression
summarizer = SummarizationMiddleware(max_tokens=128000)
if summarizer.needs_summarization(messages):
    messages = await summarizer.summarize(messages, llm=my_llm)
```

### Filesystem Tools

LangChain-compatible tools for agent use:

```python
from shared.harness.tools import get_filesystem_tools

tools = get_filesystem_tools(fs)  # Returns 7 tools

# Tools included:
# - read_file, write_file, list_directory
# - glob_files, search_in_file
# - delete_file, file_info
```

### Checkpointing

LangGraph state persistence:

```python
from shared.harness.checkpointing import get_checkpointer

# PostgreSQL (production)
checkpointer = await get_checkpointer(
    backend="postgres",
    database_url="postgresql://user:pass@localhost/db",
)

# Memory (development)
checkpointer = get_checkpointer(backend="memory")

# Use with LangGraph
graph = workflow.compile(checkpointer=checkpointer)
```

## Template Integration

### Using with CLI

```bash
# Create project with harness
agent-starter create my-app --template langchain_base --harness

# Add harness to existing project
agent-starter enhance --harness
agent-starter enhance --harness-tools      # Just filesystem tools
agent-starter enhance --harness-backends   # Just storage backends
agent-starter enhance --harness-middleware # Just middleware
```

### Configuration

Enable via environment variables:

```bash
# Enable all harness components
HARNESS_ENABLED=true

# Or enable specific components
FILESYSTEM_TOOLS_ENABLED=true
STORAGE_BACKEND=filesystem
WORKSPACE_PATH=./workspace

MIDDLEWARE_ENABLED=true
MAX_CONTEXT_TOKENS=128000
SUMMARIZATION_THRESHOLD=0.85

CHECKPOINTING_ENABLED=true
CHECKPOINTING_BACKEND=postgres
DATABASE_URL=postgresql://user:pass@localhost/db
```

### Template Defaults

| Component | langchain_base | langgraph_base | deepagents_base |
|-----------|----------------|----------------|-----------------|
| Filesystem Tools | off | off | **on** |
| Storage Backends | off | off | **on** |
| Middleware Stack | off | off | **on** |
| Checkpointing | off | **on** (postgres) | off |
| Subagents | off | off | **on** |
| Skills | off | off | **on** |

## Example: Full Integration

```python
from shared.harness import (
    create_backend,
    FilesystemMiddleware,
    TodoListMiddleware,
    SummarizationMiddleware,
    get_filesystem_tools,
    get_checkpointer,
)

# 1. Set up storage
backend = create_backend(backend_type="filesystem", storage_path="./workspace")

# 2. Set up middleware
fs = FilesystemMiddleware(backend=backend)
todo = TodoListMiddleware()
summarizer = SummarizationMiddleware(max_tokens=128000)

# 3. Get tools
tools = get_filesystem_tools(fs)

# 4. Set up checkpointing
checkpointer = await get_checkpointer(
    backend="postgres",
    database_url=os.getenv("DATABASE_URL"),
)

# 5. Create agent with all components
agent = create_react_agent(
    llm=my_llm,
    tools=tools + [calculator, search],  # Add harness tools
    checkpointer=checkpointer,
)

# 6. Use todo list in agent prompt
system_prompt = f"""You are a helpful assistant.

{todo.get_context_injection()}

Use the available tools to complete tasks."""
```

## Architecture

```
shared/harness/
├── __init__.py          # Main exports
├── config.py            # HarnessConfig dataclass
├── README.md            # This file
├── backends/
│   ├── base.py          # StorageBackend ABC
│   ├── state.py         # In-memory backend
│   ├── filesystem.py    # Local filesystem
│   ├── gcs.py           # Google Cloud Storage
│   ├── composite.py     # Hybrid routing
│   └── factory.py       # Backend factory
├── middleware/
│   ├── filesystem_middleware.py  # File ops wrapper
│   ├── todo_list.py              # Task tracking
│   └── summarization.py          # Context compression
├── tools/
│   └── filesystem.py    # LangChain tools
└── checkpointing/
    ├── postgres.py      # PostgreSQL checkpointer
    └── memory.py        # In-memory checkpointer
```

## Dependencies

Core:
- `aiofiles` - Async file operations
- `tiktoken` - Token counting

Optional:
- `google-cloud-storage` - For GCS backend
- `langgraph` - For checkpointing
- `langgraph-checkpoint-postgres` - For PostgreSQL checkpointing
