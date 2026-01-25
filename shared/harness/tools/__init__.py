"""Harness tools for agents.

This module provides LangChain-compatible tools for agent operations:

- **Filesystem tools**: read_file, write_file, list_directory, glob_files,
                       search_in_file, delete_file, file_info

Example usage:
    from shared.harness.tools import get_filesystem_tools
    from shared.harness.middleware import FilesystemMiddleware
    from shared.harness.backends import FilesystemBackend

    # Set up backend and middleware
    backend = FilesystemBackend(base_path="./workspace")
    fs = FilesystemMiddleware(backend=backend)

    # Get tools
    tools = get_filesystem_tools(fs)

    # Use with LangChain agent
    from langchain.agents import create_react_agent
    agent = create_react_agent(llm, tools)
"""

from shared.harness.tools.filesystem import (
    get_filesystem_tools,
    FILESYSTEM_TOOL_NAMES,
)

__all__ = [
    "get_filesystem_tools",
    "FILESYSTEM_TOOL_NAMES",
]
