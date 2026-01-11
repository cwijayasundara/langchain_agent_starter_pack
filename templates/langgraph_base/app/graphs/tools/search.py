"""Web search tool."""

from langchain_core.tools import tool


@tool
def search_tool(query: str) -> str:
    """
    Search the web for information.

    Args:
        query: The search query.

    Returns:
        Search results.
    """
    try:
        from langchain_google_community import GoogleSearchAPIWrapper

        search = GoogleSearchAPIWrapper()
        results = search.results(query, num_results=5)

        if not results:
            return "No results found."

        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(f"{i}. {r.get('title', 'No title')}\n   {r.get('snippet', '')}")

        return "\n\n".join(formatted)
    except Exception as e:
        return f"Search failed: {e}"
