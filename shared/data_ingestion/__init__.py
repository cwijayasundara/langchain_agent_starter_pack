"""Data ingestion pipeline for RAG using Gemini File Search Store.

This module provides a complete data ingestion pipeline for RAG applications
using Google's Gemini File Search API.

Reference: https://ai.google.dev/gemini-api/docs/file-search
"""

from shared.data_ingestion.file_search_store import (
    FileSearchStore,
    FileSearchConfig,
    ChunkingConfig,
    FileMetadata,
)
from shared.data_ingestion.ingestion_pipeline import (
    IngestionPipeline,
    IngestionResult,
    BatchIngestionResult,
)
from shared.data_ingestion.retriever import (
    GeminiFileSearchRetriever,
    create_rag_chain,
)

__all__ = [
    # File Search Store
    "FileSearchStore",
    "FileSearchConfig",
    "ChunkingConfig",
    "FileMetadata",
    # Ingestion Pipeline
    "IngestionPipeline",
    "IngestionResult",
    "BatchIngestionResult",
    # Retriever
    "GeminiFileSearchRetriever",
    "create_rag_chain",
]
