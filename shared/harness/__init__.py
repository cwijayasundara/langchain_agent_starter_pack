"""Universal Harness Module for Agent Infrastructure.

The harness module provides foundational infrastructure for production agents:

## Components

### Storage Backends
Pluggable storage abstraction for agent file operations:
- **StateBackend**: In-memory ephemeral storage
- **FilesystemBackend**: Local filesystem with sandboxing
- **GCSBackend**: Google Cloud Storage for distributed deployments
- **CompositeBackend**: Hybrid routing based on path prefixes

### Middleware
Agent operation middleware:
- **FilesystemMiddleware**: File operations wrapper
- **TodoListMiddleware**: Task planning and progress tracking
- **SummarizationMiddleware**: Context compression for long conversations

### Tools
LangChain-compatible tools:
- **Filesystem tools**: read_file, write_file, list_directory, glob_files,
                       search_in_file, delete_file, file_info

### Checkpointing
LangGraph state persistence:
- **PostgreSQL**: Persistent checkpointing for production
- **Memory**: In-memory checkpointing for development

## Quick Start

```python
from shared.harness import (
    # Backends
    create_backend,
    FilesystemBackend,
    # Middleware
    FilesystemMiddleware,
    TodoListMiddleware,
    SummarizationMiddleware,
    # Tools
    get_filesystem_tools,
    # Checkpointing
    get_checkpointer,
)

# 1. Create storage backend
backend = create_backend(
    backend_type="filesystem",
    storage_path="./workspace",
)

# 2. Create middleware
fs = FilesystemMiddleware(backend=backend)
todo = TodoListMiddleware()
summarizer = SummarizationMiddleware(max_tokens=128000)

# 3. Get filesystem tools for agent
tools = get_filesystem_tools(fs)

# 4. Set up checkpointing (for LangGraph)
checkpointer = await get_checkpointer(
    backend="postgres",
    database_url="postgresql://user:pass@localhost/db",
)
```

## Template Integration

The harness is available as an addon for all templates:

| Component | langchain_base | langgraph_base | deepagents_base |
|-----------|----------------|----------------|-----------------|
| Filesystem Tools | addon | addon | default |
| Storage Backends | addon | addon | default |
| Middleware Stack | addon | addon | default |
| Checkpointing | addon | default | addon |

Use `--harness` flag when creating projects to include harness components:
```bash
agent-starter create my-app --template langchain_base --harness
```

## Architecture Rationale

Based on research from Anthropic, Phil Schmid, and LangChain:

- **Anthropic**: Long-running agents need structured storage, progress tracking,
  and session management
- **Phil Schmid**: Agent harness = "Operating System" layer - every agent needs
  context curation, filesystem access, and sub-agent management
- **LangChain**: Modular approach with skills, subagents, and configurable
  backends is the recommended pattern

These aren't "advanced features" - they're foundational infrastructure for
production agents.
"""

# Backends
from shared.harness.backends import (
    StorageBackend,
    StateBackend,
    FilesystemBackend,
    GCSBackend,
    CompositeBackend,
    create_backend,
    get_default_backend,
    reset_default_backend,
)

# Middleware
from shared.harness.middleware import (
    FilesystemMiddleware,
    TodoListMiddleware,
    Task,
    TaskStatus,
    SummarizationMiddleware,
)

# Tools
from shared.harness.tools import (
    get_filesystem_tools,
    FILESYSTEM_TOOL_NAMES,
)

# Checkpointing
from shared.harness.checkpointing import (
    get_postgres_checkpointer,
    PostgresCheckpointerManager,
    get_memory_checkpointer,
    MemoryCheckpointerManager,
    get_checkpointer,
)

# Config
from shared.harness.config import (
    HarnessConfig,
    get_default_config,
    LANGCHAIN_BASE_DEFAULTS,
    LANGGRAPH_BASE_DEFAULTS,
    DEEPAGENTS_BASE_DEFAULTS,
)

__all__ = [
    # Backends
    "StorageBackend",
    "StateBackend",
    "FilesystemBackend",
    "GCSBackend",
    "CompositeBackend",
    "create_backend",
    "get_default_backend",
    "reset_default_backend",
    # Middleware
    "FilesystemMiddleware",
    "TodoListMiddleware",
    "Task",
    "TaskStatus",
    "SummarizationMiddleware",
    # Tools
    "get_filesystem_tools",
    "FILESYSTEM_TOOL_NAMES",
    # Checkpointing
    "get_postgres_checkpointer",
    "PostgresCheckpointerManager",
    "get_memory_checkpointer",
    "MemoryCheckpointerManager",
    "get_checkpointer",
    # Config
    "HarnessConfig",
    "get_default_config",
    "LANGCHAIN_BASE_DEFAULTS",
    "LANGGRAPH_BASE_DEFAULTS",
    "DEEPAGENTS_BASE_DEFAULTS",
]
