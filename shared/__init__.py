"""Shared infrastructure modules for langchain-agent-starter-pack.

This package provides reusable components for building AI agents:

Sub-Agents (shared.subagents):
    Parallel execution framework for multi-agent analysis.
    - SubAgent: Simple parallel executor
    - LLMSubAgent: LLM-powered intelligent executor
    - Orchestrators: Coordinate multi-agent workflows

Patterns (shared.patterns):
    Multi-agent pattern catalog and suggester.
    - Pattern definitions (supervisor, parallel, hierarchical, etc.)
    - Pattern suggester agent for recommendation

Skills (shared.skills):
    Skill framework for progressive capability disclosure.
    - SkillRegistry: Load and manage skills
    - SkillLoader: Progressive skill loading

A2A Protocol (shared.a2a):
    Agent-to-Agent communication protocol for distributed agents.
    - A2AServer: Host agent as service
    - A2AClient: Connect to remote agents

Data Ingestion (shared.data_ingestion):
    RAG pipeline and retrieval components.
    - Ingestion pipeline
    - Retriever configuration

Multimodal (shared.multimodal):
    Support for images, audio, and video content.
    - Content handlers
    - Tool integrations
"""

__version__ = "0.2.0"
