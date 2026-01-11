"""RAG tool using Vertex AI Search."""

from langchain_core.tools import tool

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@tool
def rag_search_tool(query: str) -> str:
    """
    Search the knowledge base for relevant information.

    Use this tool to find information from internal documents and data sources.

    Args:
        query: The search query to look up in the knowledge base.

    Returns:
        Relevant documents and information from the knowledge base.
    """
    settings = get_settings()

    if not settings.search_engine_id:
        return "Knowledge base search is not configured."

    try:
        from langchain_google_community import VertexAISearchRetriever

        retriever = VertexAISearchRetriever(
            project_id=settings.project_id,
            search_engine_id=settings.search_engine_id,
            location_id="global",
            max_documents=5,
        )

        docs = retriever.invoke(query)

        if not docs:
            return "No relevant documents found in the knowledge base."

        results = []
        for i, doc in enumerate(docs, 1):
            content = doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content
            source = doc.metadata.get("source", "Unknown source")
            results.append(f"[{i}] {content}\nSource: {source}")

        logger.info("rag_search_completed", query=query, num_results=len(docs))
        return "\n\n".join(results)

    except Exception as e:
        logger.error("rag_search_failed", error=str(e))
        return f"Knowledge base search failed: {e}"
