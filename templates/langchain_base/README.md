# LangChain Agent Template

A production-ready LangChain agent with FastAPI backend and React/Next.js frontend.

## Features

- **ReAct Agent Pattern**: Reasoning and acting with tool use
- **Multi-Provider LLM Support**: Vertex AI (Gemini), Anthropic (Claude), OpenAI (GPT-4)
- **RAG Integration**: Vertex AI Search for knowledge base queries
- **Streaming Support**: Real-time SSE streaming with `astream_events`
- **Callback System**: Logging, metrics, and streaming callback handlers
- **Conversation Memory**: Persistent conversation history across requests
- **Structured Output**: Pydantic-based output parsing and extraction
- **Middleware Stack**: Rate limiting, CORS, request logging, error handling
- **LangSmith Tracing**: Production monitoring and debugging
- **Docker Ready**: Multi-stage builds for production deployment

## Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- GCP account with Vertex AI enabled
- (Optional) Anthropic/OpenAI API keys

### Local Development

1. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

2. **Start with Docker Compose**
   ```bash
   docker-compose up -d
   ```

3. **Access the API**
   - API: http://localhost:8000
   - Docs: http://localhost:8000/docs
   - Frontend: http://localhost:3000

### API Usage

```bash
# Health check
curl http://localhost:8000/health

# Send a message
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is 25 * 4?"}'

# With conversation history
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What about 100 + 50?",
    "history": [
      {"role": "user", "content": "What is 25 * 4?"},
      {"role": "assistant", "content": "25 * 4 = 100"}
    ]
  }'

# Use a specific provider
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello!",
    "provider": "anthropic",
    "model": "claude-sonnet-4-20250514"
  }'
```

### Streaming

```bash
# Stream a response (SSE)
curl -X POST http://localhost:8000/api/v1/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me a story",
    "conversation_id": "my-session"
  }'

# Events returned:
# data: {"type": "token", "content": "Once"}
# data: {"type": "tool_start", "tool": "search", "input": "..."}
# data: {"type": "tool_end", "tool": "search", "output": "..."}
# data: {"type": "done", "output": "Once upon a time..."}
```

### Conversation Memory

```bash
# List all conversations
curl http://localhost:8000/api/v1/conversations

# Get conversation history
curl http://localhost:8000/api/v1/conversations/my-session

# Delete a conversation
curl -X DELETE http://localhost:8000/api/v1/conversations/my-session
```

## Project Structure

```
langchain_base/
├── app/
│   ├── api/v1/                 # API routes and schemas
│   │   ├── routes.py           # Chat, streaming, memory endpoints
│   │   └── schemas.py          # Pydantic request/response models
│   ├── core/                   # Config, logging, middleware
│   │   ├── config.py           # Settings management
│   │   ├── logging.py          # Structured logging
│   │   └── middleware.py       # CORS, rate limiting, request ID
│   ├── agents/                 # LangChain agent implementation
│   │   ├── react_agent.py      # ReAct agent with streaming
│   │   ├── tools/              # Agent tools (calculator, search, RAG)
│   │   └── prompts/            # System prompts
│   ├── services/               # Business logic
│   │   ├── llm.py              # Multi-provider LLM factory
│   │   ├── memory.py           # Conversation memory persistence
│   │   ├── callbacks.py        # Logging, metrics, streaming handlers
│   │   └── output_parsers.py   # Structured output utilities
│   └── main.py                 # FastAPI application
├── frontend/                   # React/Next.js frontend
├── tests/                      # Test suite
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

## Configuration

| Variable | Description | Default |
|----------|-------------|---------|
| `PROJECT_ID` | GCP project ID | required |
| `DEFAULT_LLM_PROVIDER` | LLM provider | `vertexai` |
| `DEFAULT_MODEL` | Default model | `gemini-1.5-pro` |
| `LANGSMITH_TRACING` | Enable tracing | `true` |
| `SEARCH_ENGINE_ID` | Vertex AI Search ID | optional |

## Adding Custom Tools

1. Create a new tool in `app/agents/tools/`:
   ```python
   from langchain_core.tools import tool

   @tool
   def my_custom_tool(input: str) -> str:
       """Description of what this tool does."""
       # Implementation
       return result
   ```

2. Register in `app/agents/tools/__init__.py`

3. Add to agent in `app/agents/react_agent.py`

## Structured Output

Use the built-in output parsers for structured LLM responses:

```python
from app.services import get_structured_output, AnalysisResult, ActionPlan

# Get structured analysis
result = await get_structured_output(
    prompt="Analyze this customer feedback: ...",
    output_schema=AnalysisResult,
)
print(result.summary, result.key_points, result.confidence)

# Get action plan
plan = await get_structured_output(
    prompt="Create a plan to improve website performance",
    output_schema=ActionPlan,
)
print(plan.goal, plan.steps, plan.estimated_effort)

# Or use with_structured_output for native function calling
from app.services import get_structured_with_schema
result = await get_structured_with_schema(
    prompt="Extract entities from: ...",
    output_schema=EntityExtraction,
)
```

## Callbacks

Custom callback handlers for monitoring and streaming:

```python
from app.services import LoggingCallbackHandler, MetricsCallbackHandler

# Logging callback - logs all agent events
logging_handler = LoggingCallbackHandler(request_id="req-123")

# Metrics callback - collects usage metrics
metrics_handler = MetricsCallbackHandler()

# Use with agent
result = await agent.ainvoke(
    {"input": query},
    config={"callbacks": [logging_handler, metrics_handler]}
)

# Get collected metrics
print(metrics_handler.get_metrics())
# {"llm_calls": 2, "tool_calls": 1, "total_tokens": 450, "errors": 0}
```

## Deployment

See the infrastructure directory for Terraform configurations and CI/CD pipelines.

```bash
# Deploy to GCP
cd infrastructure/terraform/environments/dev
terraform init
terraform apply
```

## License

Apache 2.0
