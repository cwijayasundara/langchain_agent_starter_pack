# LangChain Agent Starter Pack

Ship AI Agents to Google Cloud in minutes, not months. Production-ready templates with built-in CI/CD, evaluation, and observability for the LangChain ecosystem.

Inspired by [Google's Agent Starter Pack](https://github.com/GoogleCloudPlatform/agent-starter-pack), tailored for the LangChain ecosystem.

## Features

- **3 Production Templates**: LangChain Agents, LangGraph, and DeepAgents Harness
- **6 Multi-Agent Patterns**: Supervisor, Parallel Swarm, Hierarchical, Network, Human-in-Loop, Single
- **Pattern Suggester**: LLM-powered pattern recommendations based on requirements
- **Universal Model Initialization**: `init_chat_model()` for any provider in one line
- **Multi-Provider LLM Support**: Vertex AI, Anthropic, OpenAI, Bedrock, Cohere, and more
- **RAG with Gemini File Search**: Data ingestion pipeline with semantic search
- **A2A Protocol Support**: Agent-to-Agent communication for distributed systems
- **Agent Skills**: Modular `.md` skills with YAML frontmatter and bundled scripts
- **Sub-Agent Framework**: Parallel execution with semaphore control and LLM orchestration
- **Multimodal Support**: Image, audio, and video processing with Gemini 2.0
- **React/Next.js Frontend**: Modern chat interface with streaming support
- **FastAPI Backend**: Async API with middleware, rate limiting, auth
- **Terraform Infrastructure**: Cloud Run, Cloud SQL, Secret Manager, IAM
- **CI/CD Automation**: GitHub Actions + Cloud Build with Workload Identity
- **Observability**: GCP Cloud Monitoring + LangSmith agent tracing

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                          LANGCHAIN AGENT STARTER PACK                                    │
│                     Ship AI Agents to GCP in Minutes, Not Months                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                    TEMPLATES                                             │
├─────────────────────────┬─────────────────────────┬─────────────────────────────────────┤
│    langchain_base       │     langgraph_base      │         deepagents_base             │
├─────────────────────────┼─────────────────────────┼─────────────────────────────────────┤
│  • ReAct Agent          │  • StateGraph Agent     │  • Autonomous Agent                 │
│  • Tool Integration     │  • PostgreSQL Checkpt   │  • Todo List Planning               │
│  • Middleware Stack     │  • Multi-Agent Coord    │  • Subagent Delegation              │
│  • Streaming (SSE)      │  • Human-in-the-Loop    │  • Context Summarization            │
│  • Structured Output    │  • Long-term Memory     │  • Filesystem Backends              │
│  • Conversation Memory  │  • WebSocket Support    │  • Human Approval Workflows         │
└─────────────────────────┴─────────────────────────┴─────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                            MULTI-AGENT PATTERNS                                          │
├──────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────┤
│  Supervisor  │   Parallel   │ Hierarchical │   Network    │ Human-in-   │    Single    │
│   Pattern    │    Swarm     │   Pattern    │    Mesh      │   Loop      │    Agent     │
├──────────────┼──────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│ Central      │ Concurrent   │ Multi-level  │ Peer-to-peer │ Approval    │ ReAct +      │
│ coordinator  │ execution    │ supervisor   │ A2A protocol │ gates for   │ Tools        │
│ routes to    │ with result  │ hierarchy    │ communication│ critical    │ (default)    │
│ workers      │ aggregation  │              │              │ decisions   │              │
└──────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                               SHARED MODULES                                             │
├──────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────┤
│   harness/   │  subagents/  │  patterns/   │   skills/    │     a2a/     │  multimodal/ │
├──────────────┼──────────────┼──────────────┼──────────────┼──────────────┼──────────────┤
│ • Backends   │ • SubAgent   │ • Catalog    │ • SKILL.md   │ • A2A Server │ • Images     │
│ • Middleware │ • LLMSubAgent│ • Suggester  │   Format     │ • A2A Client │ • Audio      │
│ • Tools      │ • Orchestratr│ • Prompts    │ • Loader     │ • Agent Card │ • Video      │
│ • Checkpoint │ • Parallel   │ • 6 Patterns │ • Registry   │ • Discovery  │ • OCR        │
│   (Postgres) │   Execution  │              │ • Executor   │ • Streaming  │ • Tools      │
└──────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
                                        │
┌───────────────────────────────────────┴───────────────────────────────────────┐
│                                                                                │
▼                                                                                ▼
┌─────────────────────────────────────────┐    ┌─────────────────────────────────────────┐
│              FRONTEND                    │    │               BACKEND                    │
├─────────────────────────────────────────┤    ├─────────────────────────────────────────┤
│  React + Next.js 14 (App Router)        │    │  FastAPI + Uvicorn                      │
│  • Chat Interface                        │◄──►│  • REST API (v1)                        │
│  • Streaming Messages                    │    │  • SSE Streaming                        │
│  • Tool Output Display                   │    │  • WebSocket Support                    │
│  • Task Progress UI                      │    │  • Middleware Stack                     │
│  • Graph Visualizer                      │    │  • Rate Limiting                        │
│  • Tailwind CSS                          │    │  • Auth (API Key/OAuth2/IAM)            │
└─────────────────────────────────────────┘    └─────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                              LLM PROVIDERS                                               │
├─────────────┬─────────────┬─────────────┬─────────────┬─────────────┬───────────────────┤
│  Vertex AI  │  Anthropic  │   OpenAI    │   Bedrock   │   Cohere    │   + 7 more...     │
│  (Gemini)   │  (Claude)   │   (GPT-4)   │             │             │   Fireworks,      │
│             │             │             │             │             │   Together, etc.  │
└─────────────┴─────────────┴─────────────┴─────────────┴─────────────┴───────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           GCP INFRASTRUCTURE                                             │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │
│  │  Cloud Run  │  │  Cloud SQL  │  │   Secret    │  │  Artifact   │  │   Cloud     │   │
│  │ (Serverless)│  │ (PostgreSQL)│  │   Manager   │  │  Registry   │  │   Storage   │   │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │
│                                                                                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │
│  │     VPC     │  │    IAM +    │  │   Cloud     │  │   Cloud     │  │  Gemini     │   │
│  │ Networking  │  │  Workload   │  │   Tasks     │  │   Trace     │  │ File Search │   │
│  │             │  │  Identity   │  │             │  │             │  │   Store     │   │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │
│                                                                                          │
└─────────────────────────────────────────────────────────────────────────────────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
┌─────────────────────────────────────────┐    ┌─────────────────────────────────────────┐
│              CI/CD                       │    │           OBSERVABILITY                  │
├─────────────────────────────────────────┤    ├─────────────────────────────────────────┤
│  GitHub Actions + Cloud Build            │    │  Cloud Monitoring + Cloud Logging       │
│  • Build & Push Containers               │    │  • Dashboards & Alerts                  │
│  • Multi-env Deploy (dev/staging/prod)   │    │  • Structured JSON Logs                 │
│  • Terraform Plan/Apply                  │    │  • Distributed Tracing                  │
│  • Workload Identity Federation          │    │  • Error Reporting                      │
│  • Vulnerability Scanning                │    │                                         │
│  • Manual Approval Gates                 │    │  LangSmith Integration                  │
└─────────────────────────────────────────┘    │  • Agent Execution Tracing              │
                                                │  • Token Usage & Cost Analysis          │
┌─────────────────────────────────────────┐    │  • Evaluation Datasets                  │
│         INFRASTRUCTURE AS CODE           │    │  • Production Monitoring                │
├─────────────────────────────────────────┤    └─────────────────────────────────────────┘
│  Terraform Modules                       │
│  • cloud_run      • database             │
│  • networking     • secrets              │
│  • iam            • monitoring           │
│  • artifact_registry                     │
│  • vertex_ai_search                      │
│                                          │
│  Environments: dev / staging / prod      │
└─────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                                 CLI TOOL                                                 │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│  $ agent-starter create                                       # Interactive wizard      │
│  $ agent-starter create my-agent --template langgraph_base                              │
│  $ agent-starter create my-agent --template langgraph_base --pattern supervisor         │
│  $ agent-starter create my-agent --template langchain_base --harness  # With harness    │
│  $ agent-starter enhance --all --dry-run                      # Add infra to projects   │
│  $ agent-starter enhance --harness                            # Add harness components  │
│  $ agent-starter enhance --cicd github --terraform                                      │
│  $ agent-starter patterns list                                                          │
│  $ agent-starter patterns suggest "parallel code analysis"                              │
│  $ agent-starter deploy --env dev                                                       │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

## Quick Start

```bash
# Clone and install
git clone https://github.com/your-org/langchain-agent-starter-pack
cd langchain-agent-starter-pack
pip install -e .

# Launch interactive wizard
agent-starter create

# Or create with specific options
agent-starter create my-agent --template langgraph_base
```

### After Publishing to PyPI

Once published, you can use zero-install:
```bash
# Zero-install with uvx
uvx langchain-agent-starter create

# Or install from PyPI
pip install langchain-agent-starter
agent-starter create
```

### Creating Projects

```bash
# Interactive wizard (recommended for first-time users)
agent-starter create

# Create with specific template
agent-starter create my-agent --template langgraph_base

# Create with multi-agent pattern
agent-starter create my-agent --template langgraph_base --pattern supervisor

# Get pattern recommendations
agent-starter patterns suggest "parallel code analysis with multiple analyzers"
```

### Running Your Project

```bash
# Navigate to project
cd my-agent

# Start locally with Docker
docker-compose up -d

# Deploy to GCP
agent-starter deploy --env dev
```

### Enhancing Existing Projects

```bash
# Add infrastructure to any existing project
agent-starter enhance --all --dry-run   # Preview changes
agent-starter enhance --cicd github     # Add GitHub Actions
agent-starter enhance --terraform       # Add Terraform modules
agent-starter enhance --docker          # Add Dockerfile + docker-compose

# Add harness components
agent-starter enhance --harness                 # Add all harness components
agent-starter enhance --harness-tools           # Just filesystem tools
agent-starter enhance --harness-backends        # Just storage backends
agent-starter enhance --harness-middleware      # Just middleware
agent-starter enhance --harness-checkpointing   # Just checkpointing
```

## Multi-Agent Patterns

The CLI supports 6 multi-agent patterns that can be scaffolded automatically:

### 1. Supervisor Pattern (`--pattern supervisor`)

One supervisor agent routes work to specialized worker agents:

```bash
agent-starter create my-app --template langgraph_base --pattern supervisor
```

**Best for**: Task delegation, workflow orchestration, dynamic routing

**Generated files**:
- `app/agents/workers/base_worker.py` - Abstract worker class
- `app/agents/workers/example_worker.py` - ResearchWorker, AnalysisWorker examples
- `app/graphs/patterns/supervisor.py` - Supervisor graph with routing

### 2. Parallel Swarm Pattern (`--pattern parallel`)

Multiple agents run concurrently with semaphore-controlled execution:

```bash
agent-starter create my-app --template deepagents_base --pattern parallel --skills
```

**Best for**: Analysis tasks, batch processing, multi-perspective analysis

**Generated files**:
- `app/agents/parallel_orchestrator.py` - Parallel execution orchestrator
- `skills/example_analyzer/SKILL.md` - Example skill definition (with `--skills`)

### 3. Hierarchical Pattern (`--pattern hierarchical`)

Multi-level supervisor hierarchy (supervisor → team leads → workers):

```bash
agent-starter create my-app --template langgraph_base --pattern hierarchical
```

**Best for**: Complex workflows with multiple domains, enterprise applications

### 4. Network/Mesh Pattern (`--pattern network`)

Agents communicate peer-to-peer via A2A protocol:

```bash
agent-starter create my-app --template langgraph_base --pattern network
```

**Best for**: Distributed systems, microservices, cross-system integration

### 5. Human-in-the-Loop Pattern (`--pattern human-in-loop`)

Agents pause for human approval at critical decision points:

```bash
agent-starter create my-app --template langgraph_base --pattern human-in-loop
```

**Best for**: Safety-critical decisions, compliance requirements, high-stakes operations

### 6. Single Agent Pattern (`--pattern single`)

Traditional ReAct agent with tools (default):

```bash
agent-starter create my-app --template langchain_base
```

**Best for**: Simple tasks, quick prototyping, single-purpose agents

### Pattern Suggestion

Get intelligent pattern recommendations based on your requirements:

```bash
# Rule-based suggestion
agent-starter patterns suggest "I need parallel code analysis with security and complexity checks"

# LLM-powered suggestion (requires API key)
agent-starter patterns suggest "customer support with multiple departments" --llm

# List all available patterns
agent-starter patterns list

# Show detailed pattern info
agent-starter patterns show supervisor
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

## Templates

### 1. LangChain Base (`langchain_base`)

Traditional agent pattern with ReAct implementation:
- FastAPI with middleware stack (auth, rate limiting, tracing)
- LangChain agent with customizable tools
- Streaming support with SSE
- Conversation memory persistence
- Structured output parsers
- React/Next.js chat interface

```bash
agent-starter create my-agent --template langchain_base
```

### 2. LangGraph Base (`langgraph_base`)

Graph-based stateful agents with advanced patterns:
- StateGraph-based agent architecture
- PostgreSQL checkpointing for state persistence
- Multi-agent coordination with handoffs
- Human-in-the-loop interrupts
- Long-term memory store
- Real-time streaming (SSE + WebSocket)
- **Pattern graphs**: Supervisor, Parallel, Human-in-Loop

```bash
agent-starter create my-agent --template langgraph_base
```

### 3. DeepAgents Base (`deepagents_base`)

Batteries-included autonomous agent harness:
- Todo list planning middleware
- Pluggable filesystem backends (State, Local, GCS, Composite)
- Subagent delegation for parallel work
- Human approval workflows
- Context summarization for long conversations
- Cloud Tasks for long-running jobs

```bash
agent-starter create my-agent --template deepagents_base
```

## Sub-Agent Framework

The `shared/subagents/` module provides reusable components for parallel agent execution:

### Simple Sub-Agent (Direct Tool Execution)

```python
from shared.subagents import SubAgent, run_subagents_parallel, SubAgentResult

# Run multiple analyzers in parallel
results = await run_subagents_parallel(
    skills=[security_skill, complexity_skill, performance_skill],
    file_paths=["/src/app.py", "/src/utils.py"],
    timeout=120,
    max_concurrent=10,
)

# Process results
for result in results:
    if result.success:
        print(f"{result.skill_name}: {result.issues_found} issues")
```

### LLM Sub-Agent (Intelligent Analysis)

```python
from shared.subagents import LLMSubAgent, run_llm_subagents_parallel

# Run LLM-powered analyzers
results = await run_llm_subagents_parallel(
    skills=[security_skill, complexity_skill],
    file_paths=["/src/app.py"],
    llm=llm_instance,
    codebase_path="/src",
    max_concurrent=5,
    max_iterations=3,
)

# Get intelligent analysis with reasoning
for result in results:
    print(f"{result.skill_name}: {result.analysis}")
```

### Sub-Agent Orchestrator

```python
from shared.subagents import SubAgentOrchestrator, LLMSubAgentOrchestrator

# Simple orchestration
orchestrator = SubAgentOrchestrator(
    skills=parallel_skills,
    file_paths=file_list,
    max_concurrent=10,
)
results = await orchestrator.run_analysis_phase()
report = orchestrator.generate_report(results)

# LLM-powered orchestration
llm_orchestrator = LLMSubAgentOrchestrator(
    skills=llm_skills,
    file_paths=file_list,
    llm=llm_instance,
    max_concurrent=5,
)
results = await llm_orchestrator.run_analysis_phase()
```

## Universal Model Initialization

All templates use `init_chat_model()` for simplified LLM setup:

```python
from app.services.llm import get_llm, get_configurable_llm, get_multimodal_llm

# Auto-infer provider from model name
llm = get_llm(model="gpt-4o")           # → OpenAI
llm = get_llm(model="claude-sonnet-4-20250514")  # → Anthropic
llm = get_llm(model="gemini-2.0-flash") # → Vertex AI

# Explicit provider
llm = get_llm(provider="anthropic", model="claude-sonnet-4-20250514")

# Prefix format
llm = get_llm(model="openai:gpt-4o")

# Runtime-configurable model
llm = get_configurable_llm()
response = llm.invoke("Hello", config={"configurable": {"model": "gpt-4o"}})

# Multimodal (images, audio, video)
llm = get_multimodal_llm()
```

**Supported Providers**: `google_vertexai`, `google_genai`, `anthropic`, `openai`, `bedrock`, `azure_openai`, `cohere`, `fireworks`, `together`, `mistralai`, `groq`, `ollama`

## Data Ingestion Pipeline

RAG data ingestion using Gemini File Search Store:

```python
from shared.data_ingestion import IngestionPipeline, GeminiFileSearchRetriever

# Create pipeline and ingest documents
pipeline = IngestionPipeline(store_name="my-knowledge-base")

# Ingest a directory
result = await pipeline.ingest_directory(
    "./documents",
    patterns=["*.pdf", "*.md"],
    metadata={"source": "documentation"},
)
print(f"Ingested {result.successful}/{result.total} files")

# Create a retriever for RAG
retriever = GeminiFileSearchRetriever(
    store_name=pipeline.get_store().name,
)

# Use in a RAG chain
from shared.data_ingestion import create_rag_chain
chain = create_rag_chain(retriever, llm)
response = chain.invoke("What is the main topic?")
```

**Features**:
- Automatic chunking and embedding
- Metadata filtering
- Batch ingestion with parallel uploads
- URL ingestion support
- LangChain-compatible retriever

## A2A Protocol Support

Agent-to-Agent protocol for distributed agent communication:

### Creating an A2A Server

```python
from shared.a2a import A2AServer, A2AAgentHandler, AgentCard, Skill, Message

class MyAgent(A2AAgentHandler):
    def get_agent_card(self) -> AgentCard:
        return AgentCard(
            name="My Expert Agent",
            description="Specialized in data analysis",
            skills=[
                Skill(
                    id="analyze",
                    name="Data Analysis",
                    description="Analyze datasets and provide insights",
                )
            ],
        )

    async def handle_message(self, message: Message, task) -> Message:
        # Process and respond
        result = await self.analyze(message.text)
        return Message.agent_message(result)

# Create and run server
handler = MyAgent()
server = A2AServer(handler)
app = server.get_app()  # FastAPI app
```

### Calling Remote A2A Agents

```python
from shared.a2a import A2AClient, discover_agent

# Discover agent capabilities
card = await discover_agent("https://expert-agent.example.com")
print(f"Agent: {card.name}, Skills: {[s.name for s in card.skills]}")

# Send messages
client = A2AClient("https://expert-agent.example.com")
response = await client.send_message("Analyze this dataset")
print(response.text)

# Stream responses
async for chunk in client.stream_message("Write a detailed report"):
    print(chunk, end="", flush=True)
```

## Multimodal Support

Process images, audio, and video with Gemini 2.0:

```python
from shared.multimodal import (
    create_image_message,
    create_audio_message,
    create_video_message,
    image_analysis_tool,
    audio_transcription_tool,
)

# Analyze an image
msg = create_image_message(
    "What objects are in this image?",
    "https://example.com/photo.jpg",
)
response = llm.invoke([msg])

# Transcribe audio (Gemini 2.0+)
msg = create_audio_message(
    "Transcribe and summarize this recording",
    "meeting.wav",
)
response = llm.invoke([msg])

# Analyze video (Gemini 2.0+)
msg = create_video_message(
    "What are the key steps shown in this tutorial?",
    "gs://my-bucket/video.mp4",  # GCS recommended for large videos
)
response = llm.invoke([msg])
```

### Multimodal Agent Tools

```python
from shared.multimodal.tools import MULTIMODAL_TOOLS

# Add to your agent
tools = [
    image_analysis_tool,      # Analyze images
    audio_transcription_tool, # Transcribe/analyze audio
    video_analysis_tool,      # Analyze video content
    compare_images_tool,      # Compare two images
    extract_text_from_image_tool,  # OCR
]
```

## Agent Skills

Agent skills are modular, reusable capabilities defined in `.md` files with YAML frontmatter. Skills extend agent behavior with domain-specific knowledge and optional bundled scripts.

Inspired by [Anthropic's agent skills approach](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills).

### Skill Structure

```
skills/
├── web_search/
│   └── SKILL.md          # Main skill file with YAML frontmatter
├── code_review/
│   └── SKILL.md
└── data_analysis/
    ├── SKILL.md
    └── scripts/
        └── analyze.py    # Bundled script for data analysis
```

### Creating a Skill

Each skill has a `SKILL.md` file with YAML frontmatter:

```markdown
---
name: Web Search
description: Search the web for current information and news.
version: 1.0.0
tags:
  - search
  - web
  - research
triggers:
  - search
  - look up
  - find online
priority: 10
tool_name: web_search
parallel: true
---

Use this skill when the user needs current information from the web.

## When to Use

- Questions about current events
- Looking up specific facts or data
- Finding documentation or tutorials

## How to Search

1. Formulate clear queries
2. Use specific terms
3. Iterate if needed

```example
User: What are the latest developments in AI?

Agent: I'll search for recent AI developments...
```
```

### Using Skills in Your Agent

```python
from shared.skills import SkillRegistry, SkillLoadLevel

# Create registry and load skills
registry = SkillRegistry()
registry.register_directory("./skills", SkillLoadLevel.CORE)

# Find skills matching user input
matching_skills = registry.find_matching("help me search for news")

# Inject skills into agent prompt
prompt_with_skills = registry.inject_into_prompt(
    base_prompt="You are a helpful assistant.",
    user_message="Search for the latest AI news",
    max_skills=5,
)

# List all available skills
for skill in registry.list_skills():
    print(f"{skill.name}: {skill.description}")
```

### Bundled Scripts

Skills can include executable scripts for deterministic operations:

```python
from shared.skills import SkillExecutor, SkillLoadLevel

# Load skill with scripts
skill = loader.load_skill("data_analysis", SkillLoadLevel.FULL)

# Execute a bundled script
executor = SkillExecutor(timeout=30)
result = await executor.execute_skill_script(
    skill,
    "analyze.py",
    args={"file": "data.csv"},
)
print(result.output)
```

### Progressive Disclosure

Skills use progressive loading to optimize performance:

1. **METADATA** - Just frontmatter (name, description, tags) - fast startup
2. **CORE** - Full instructions and examples - when skill is relevant
3. **FULL** - Scripts and supplementary files - on-demand execution

```python
# Fast: Load only metadata for filtering
skills = loader.load_all(level=SkillLoadLevel.METADATA)

# Standard: Load core content for prompts
skill = loader.load_skill("code_review", SkillLoadLevel.CORE)

# Full: Load scripts for execution
skill = loader.upgrade_skill(skill, SkillLoadLevel.FULL)
```

### Built-in Skills

The `deepagents_base` template includes example skills:

| Skill | Description |
|-------|-------------|
| `web_search` | Search the web for current information |
| `code_review` | Review code for bugs, security, and best practices |
| `data_analysis` | Analyze datasets and compute statistics |

## Template Feature Comparison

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

The harness module (`shared/harness/`) provides **foundational infrastructure** for production agents. Based on research from Anthropic, Phil Schmid, and LangChain, these components are essential for building robust, long-running agents.

### Why Harness?

> "Agent harness = Operating System layer - every agent needs context curation, filesystem access, and sub-agent management" - Phil Schmid

These aren't "advanced features" - they're foundational infrastructure:
- **Structured Storage**: Agents need to read/write files safely
- **Progress Tracking**: Complex tasks require planning and status visibility
- **Context Management**: Long conversations require summarization
- **State Persistence**: Production agents need checkpointing for reliability

### Harness Components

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
- 7 LangChain tools: `read_file`, `write_file`, `list_directory`, `glob_files`, `search_in_file`, `delete_file`, `file_info`

**Checkpointing** (`shared/harness/checkpointing/`):
- `get_postgres_checkpointer()` - PostgreSQL state persistence
- `get_memory_checkpointer()` - In-memory for development

### Using Harness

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
    TodoListMiddleware,
    SummarizationMiddleware,
    get_filesystem_tools,
    get_checkpointer,
)

# Set up storage backend
backend = create_backend(backend_type="filesystem", storage_path="./workspace")

# Set up middleware
fs = FilesystemMiddleware(backend=backend)
todo = TodoListMiddleware()
summarizer = SummarizationMiddleware(max_tokens=128000)

# Get tools for agent
tools = get_filesystem_tools(fs)

# Set up checkpointing (for LangGraph)
checkpointer = await get_checkpointer(backend="postgres", database_url=db_url)
```

### Harness Environment Variables

```bash
# Enable all harness components
HARNESS_ENABLED=true

# Storage configuration
FILESYSTEM_TOOLS_ENABLED=true
STORAGE_BACKEND=filesystem  # state, filesystem, gcs, or composite
WORKSPACE_PATH=./workspace
GCS_BUCKET=my-bucket

# Middleware configuration
MIDDLEWARE_ENABLED=true
MAX_CONTEXT_TOKENS=128000
SUMMARIZATION_THRESHOLD=0.85

# Checkpointing configuration
CHECKPOINTING_ENABLED=true
CHECKPOINTING_BACKEND=postgres  # postgres or memory
DATABASE_URL=postgresql://user:pass@localhost/db
```

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Cloud Run                                 │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────────┐  │
│  │   Frontend   │    │   FastAPI    │    │   Agent Engine   │  │
│  │  (Next.js)   │◄──►│   Backend    │◄──►│ (LangChain/      │  │
│  │              │    │              │    │  LangGraph/      │  │
│  │              │    │              │    │  DeepAgents)     │  │
│  └──────────────┘    └──────────────┘    └──────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
         │                    │                      │
         ▼                    ▼                      ▼
┌─────────────┐    ┌──────────────────┐    ┌──────────────────┐
│  Cloud CDN  │    │   Cloud SQL      │    │  Gemini File     │
│             │    │   (PostgreSQL)   │    │  Search Store    │
└─────────────┘    └──────────────────┘    └──────────────────┘
         │                    │                      │
         └────────────────────┴──────────────────────┘
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
     ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
     │  Vertex AI   │ │  Anthropic   │ │   OpenAI     │
     │  (Gemini)    │ │  (Claude)    │ │   (GPT-4)    │
     └──────────────┘ └──────────────┘ └──────────────┘
              │               │               │
              └───────────────┴───────────────┘
                              │
                              ▼
                    ┌──────────────────┐
                    │   A2A Protocol   │
                    │  (Remote Agents) │
                    └──────────────────┘
```

## Shared Modules

| Module | Description |
|--------|-------------|
| `shared/harness/` | **Universal harness: backends, middleware, tools, checkpointing** |
| `shared/subagents/` | Sub-agent framework: SubAgent, LLMSubAgent, Orchestrators |
| `shared/patterns/` | Pattern catalog, suggester agent, prompts |
| `shared/skills/` | Agent skills loader, registry, and executor |
| `shared/data_ingestion/` | Gemini File Search pipeline, retriever, RAG chains |
| `shared/a2a/` | A2A protocol server, client, and types |
| `shared/multimodal/` | Image, audio, video content handling and tools |
| `shared/terraform/` | Infrastructure modules for GCP |
| `shared/ci_cd/` | GitHub Actions and Cloud Build workflows |

## Infrastructure

### Terraform Modules

| Module | Description |
|--------|-------------|
| `cloud_run` | Cloud Run service with autoscaling |
| `database` | Cloud SQL PostgreSQL with pgvector |
| `secrets` | Secret Manager for API keys |
| `iam` | Service accounts, IAM, Workload Identity |
| `networking` | VPC, subnets, NAT gateway |
| `monitoring` | Dashboards and alert policies |
| `artifact_registry` | Container image registry |
| `vertex_ai_search` | RAG data store and search app |

### Environments

```bash
# Deploy infrastructure
cd shared/terraform/environments/dev
terraform init
terraform plan
terraform apply
```

## CI/CD

### GitHub Actions

- `build.yml` - Build, test, and push container to Artifact Registry
- `deploy-dev.yml` - Deploy to dev environment
- `deploy-staging.yml` - Deploy to staging environment
- `deploy-prod.yml` - Deploy to production (manual approval)
- `terraform-plan.yml` - Terraform plan on PR
- `terraform-apply.yml` - Terraform apply on merge

### Cloud Build

Alternative CI/CD using Google Cloud Build:

```bash
agent-starter setup-cicd --provider cloudbuild
```

## Observability

### GCP Native

- **Cloud Logging**: Structured JSON logs
- **Cloud Monitoring**: Custom dashboards and metrics
- **Cloud Trace**: Distributed tracing
- **Error Reporting**: Exception tracking

### LangSmith

Agent-specific observability:

```python
# Enabled by default in all templates
os.environ["LANGSMITH_TRACING"] = "true"
os.environ["LANGSMITH_PROJECT"] = "my-agent"
```

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `PROJECT_ID` | GCP project ID | Yes |
| `REGION` | GCP region | Yes |
| `VERTEXAI_LOCATION` | Vertex AI location | Yes |
| `GEMINI_API_KEY` | Gemini API key (for File Search) | For RAG |
| `LANGSMITH_API_KEY` | LangSmith API key | No |
| `ANTHROPIC_API_KEY` | Anthropic API key | No |
| `OPENAI_API_KEY` | OpenAI API key | No |
| `AGENT_PATTERN` | Multi-agent pattern (auto-set by CLI) | No |
| `SKILLS_ENABLED` | Enable skills framework | No |
| `HARNESS_ENABLED` | Enable harness components | No |
| `FILESYSTEM_TOOLS_ENABLED` | Enable filesystem tools | No |
| `STORAGE_BACKEND` | Storage backend type (state/filesystem/gcs/composite) | No |
| `WORKSPACE_PATH` | Agent workspace path | No |
| `MIDDLEWARE_ENABLED` | Enable middleware stack | No |
| `CHECKPOINTING_ENABLED` | Enable state checkpointing | No |
| `CHECKPOINTING_BACKEND` | Checkpointing backend (postgres/memory) | No |

## Development

```bash
# Clone repository
git clone https://github.com/your-org/langchain-agent-starter-pack
cd langchain-agent-starter-pack

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Lint and format
ruff check .
ruff format .
```

## Comparison with Google's Agent Starter Pack

| Feature | Google's Pack | This Pack |
|---------|--------------|-----------|
| Templates | ADK, LangGraph, RAG | LangChain, LangGraph, DeepAgents |
| Multi-Agent Patterns | - | 6 patterns with scaffolding |
| Pattern Suggester | - | LLM-powered recommendations |
| Sub-Agent Framework | - | SubAgent, LLMSubAgent, Orchestrators |
| **Universal Harness** | - | ✅ Backends, middleware, tools, checkpointing |
| LLM Providers | Primarily Gemini | Multi-provider (12+ providers) |
| Data Ingestion | ✅ | ✅ Gemini File Search |
| A2A Protocol | ✅ | ✅ Full implementation |
| Agent Skills | - | ✅ Modular skills with scripts |
| Multimodal | ✅ adk_live | ✅ Image/Audio/Video |
| Infrastructure | Terraform | Terraform |
| CI/CD | GitHub Actions + Cloud Build | GitHub Actions + Cloud Build |
| Human-in-the-loop | ✅ | ✅ LangGraph + DeepAgents |

## License

Apache 2.0 - see [LICENSE](LICENSE) for details.

## Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md).

## References

- [Google Agent Starter Pack](https://github.com/GoogleCloudPlatform/agent-starter-pack)
- [LangChain Documentation](https://docs.langchain.com)
- [LangGraph Documentation](https://docs.langchain.com/oss/python/langgraph/overview)
- [DeepAgents](https://docs.langchain.com/oss/python/deepagents/overview)
- [A2A Protocol](https://a2a-protocol.org/latest/specification/)
- [Gemini File Search](https://ai.google.dev/gemini-api/docs/file-search)
- [init_chat_model](https://python.langchain.com/docs/how_to/chat_models_universal_init/)
- [Agent Skills (Anthropic)](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)
