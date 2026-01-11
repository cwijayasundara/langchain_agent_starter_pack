"""RAG tool using Vertex AI Search."""

from langchain_core.tools import tool
from app.core.config import get_settings


@tool
def rag_search_tool(query: str) -> str:
    """
    Search the knowledge base for relevant information.

    Args:
        query: The search query.

    Returns:
        Relevant documents from the knowledge base.
    """
    settings = get_settings()

    if not settings.search_engine_id:
        return "Knowledge base not configured."

    try:
        from langchain_google_community import VertexAISearchRetriever

        retriever = VertexAISearchRetriever(
            project_id=settings.project_id,
            search_engine_id=settings.search_engine_id,
            max_documents=5,
        )

        docs = retriever.invoke(query)

        if not docs:
            return "No relevant documents found."

        results = []
        for i, doc in enumerate(docs, 1):
            content = doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content
            results.append(f"[{i}] {content}")

        return "\n\n".join(results)
    except Exception as e:
        return f"Knowledge base search failed: {e}"
