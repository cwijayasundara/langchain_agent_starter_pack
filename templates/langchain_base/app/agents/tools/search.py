"""Web search tool using Google Search API."""

from langchain_core.tools import tool

from app.core.config import get_settings


@tool
def search_tool(query: str) -> str:
    """
    Search the web for information.

    Args:
        query: The search query to look up.

    Returns:
        Search results as a formatted string.
    """
    settings = get_settings()

    try:
        from langchain_google_community import GoogleSearchAPIWrapper

        search = GoogleSearchAPIWrapper(
            google_api_key=None,  # Uses default credentials
            google_cse_id=None,  # Configure in environment
        )

        results = search.results(query, num_results=5)

        if not results:
            return "No search results found."

        formatted_results = []
        for i, result in enumerate(results, 1):
            title = result.get("title", "No title")
            snippet = result.get("snippet", "No description")
            link = result.get("link", "")
            formatted_results.append(f"{i}. {title}\n   {snippet}\n   URL: {link}")

        return "\n\n".join(formatted_results)

    except Exception as e:
        return f"Search failed: {e}. Consider using a different approach."
