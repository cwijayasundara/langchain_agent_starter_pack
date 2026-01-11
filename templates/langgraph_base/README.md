# LangGraph Agent Template

A production-ready LangGraph agent with StateGraph, state persistence, streaming, and human-in-the-loop support.

## Features

- **StateGraph Architecture**: Graph-based agent with clear state management
- **PostgreSQL Checkpointing**: Durable execution with state persistence
- **Human-in-the-Loop**: Interrupt support for human oversight and approval
- **Streaming Support**: Real-time SSE streaming of agent responses
- **Long-term Memory**: Cross-session memory store
- **Thread Management**: Multi-conversation support with thread IDs
- **Multi-Provider LLM**: Vertex AI, Anthropic, OpenAI support
- **LangSmith Integration**: Production observability

## Quick Start

```bash
# Configure environment
cp .env.example .env

# Start services (includes PostgreSQL)
docker-compose up -d

# Access
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
# Frontend: http://localhost:3000
```

## API Endpoints

### Chat
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello!", "thread_id": "my-thread"}'
```

### Streaming
```bash
curl -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{"message": "Tell me a story"}'
```

### Thread History
```bash
curl http://localhost:8000/api/v1/threads/my-thread/history
```

## Architecture

```
┌────────────────────────────────────────────────────┐
│                   StateGraph                        │
│  ┌─────────┐    ┌──────────┐    ┌─────────────┐   │
│  │  Agent  │───▶│ Approval │───▶│    Tools    │   │
│  │  Node   │◀───│   Node   │◀───│    Node     │   │
│  └─────────┘    └──────────┘    └─────────────┘   │
│       │              │                  │          │
│       ▼              ▼                  ▼          │
│  ┌─────────────────────────────────────────────┐  │
│  │         PostgreSQL Checkpointer             │  │
│  │    (Durable Execution & State Recovery)     │  │
│  └─────────────────────────────────────────────┘  │
│       │                                            │
│       ▼                                            │
│  ┌─────────────────────────────────────────────┐  │
│  │            Long-term Memory Store           │  │
│  └─────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────┘
```

## Key Files

### Core
- `app/core/config.py` - Application configuration
- `app/core/checkpointer.py` - PostgreSQL persistence
- `app/core/memory.py` - Long-term memory store
- `app/core/middleware.py` - Request middleware

### Graphs
- `app/graphs/react_graph.py` - ReAct agent graph
- `app/graphs/human_in_loop.py` - Human-in-the-loop graph
- `app/graphs/state.py` - State definitions

### API
- `app/api/v1/routes.py` - API endpoints with streaming
- `app/services/llm.py` - Multi-provider LLM abstraction

## Human-in-the-Loop

The template includes a graph with interrupt support for human oversight:

```python
from app.graphs.human_in_loop import compile_human_in_loop_graph, resume_with_approval

# Create graph with interrupts
graph = compile_human_in_loop_graph(checkpointer=checkpointer)

# Run until interrupt
result = await graph.ainvoke({"messages": [HumanMessage(content="Delete important file")]})

# Graph pauses at approval node - check if approval needed
if result.get("needs_approval"):
    print(result["approval_request"])

    # Resume with approval/rejection
    result = await resume_with_approval(graph, thread_id, approved=True, checkpointer)
```

## Long-term Memory

Store and retrieve information across sessions:

```python
from app.core.memory import remember_user_preference, get_user_preference

# Store preference
await remember_user_preference("user-123", "theme", "dark")

# Retrieve later
theme = await get_user_preference("user-123", "theme")
```

## Tools

Built-in tools:
- `calculator_tool` - Mathematical calculations
- `search_tool` - Web search
- `rag_search_tool` - Vertex AI Search RAG (when configured)

## Configuration

Key environment variables:

| Variable | Description |
|----------|-------------|
| `DEFAULT_LLM_PROVIDER` | vertexai, anthropic, or openai |
| `DATABASE_URL` | PostgreSQL connection string |
| `LANGSMITH_TRACING` | Enable LangSmith observability |

## License

Apache 2.0
