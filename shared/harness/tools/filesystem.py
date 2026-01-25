"""Filesystem tools for agents.

This module provides LangChain-compatible tools for file operations,
bound to a FilesystemMiddleware instance.

Example:
    from shared.harness.tools import get_filesystem_tools
    from shared.harness.middleware import FilesystemMiddleware
    from shared.harness.backends import FilesystemBackend

    backend = FilesystemBackend(base_path="./workspace")
    fs = FilesystemMiddleware(backend=backend)
    tools = get_filesystem_tools(fs)

    # Use with a LangChain agent
    agent = create_react_agent(llm, tools)
"""

from typing import Annotated

from langchain_core.tools import tool

from shared.harness.middleware import FilesystemMiddleware


def get_filesystem_tools(fs: FilesystemMiddleware) -> list:
    """Get filesystem tools bound to a middleware instance.

    Args:
        fs: FilesystemMiddleware instance to bind tools to

    Returns:
        List of LangChain tools for file operations
    """

    @tool
    async def read_file(
        path: Annotated[str, "Path to the file to read"],
    ) -> str:
        """Read the contents of a file."""
        try:
            content = await fs.read_file(path)
            return content
        except FileNotFoundError:
            return f"Error: File not found: {path}"
        except Exception as e:
            return f"Error reading file: {str(e)}"

    @tool
    async def write_file(
        path: Annotated[str, "Path to write the file to"],
        content: Annotated[str, "Content to write to the file"],
    ) -> str:
        """Write content to a file. Creates parent directories if needed."""
        try:
            await fs.write_file(path, content)
            return f"Successfully wrote to {path}"
        except Exception as e:
            return f"Error writing file: {str(e)}"

    @tool
    async def list_directory(
        path: Annotated[str, "Directory path to list"] = "/",
    ) -> str:
        """List the contents of a directory."""
        try:
            entries = await fs.list_directory(path)
            if not entries:
                return f"Directory {path} is empty"
            return "\n".join(entries)
        except FileNotFoundError:
            return f"Error: Directory not found: {path}"
        except Exception as e:
            return f"Error listing directory: {str(e)}"

    @tool
    async def glob_files(
        pattern: Annotated[str, "Glob pattern (e.g., '**/*.py')"],
    ) -> str:
        """Find files matching a glob pattern."""
        try:
            files = await fs.glob_files(pattern)
            if not files:
                return f"No files found matching pattern: {pattern}"
            return "\n".join(files)
        except Exception as e:
            return f"Error searching files: {str(e)}"

    @tool
    async def search_in_file(
        path: Annotated[str, "Path to the file to search"],
        pattern: Annotated[str, "Regex pattern to search for"],
    ) -> str:
        """Search for a pattern in a file. Returns matching lines with line numbers."""
        try:
            matches = await fs.search_in_file(path, pattern)
            if not matches:
                return f"No matches found for pattern '{pattern}' in {path}"

            lines = [f"{num}: {line}" for num, line in matches]
            return f"Found {len(matches)} matches:\n" + "\n".join(lines)
        except FileNotFoundError:
            return f"Error: File not found: {path}"
        except Exception as e:
            return f"Error searching file: {str(e)}"

    @tool
    async def delete_file(
        path: Annotated[str, "Path to the file or directory to delete"],
    ) -> str:
        """Delete a file or directory."""
        try:
            await fs.delete_file(path)
            return f"Successfully deleted {path}"
        except FileNotFoundError:
            return f"Error: Path not found: {path}"
        except Exception as e:
            return f"Error deleting: {str(e)}"

    @tool
    async def file_info(
        path: Annotated[str, "Path to get info for"],
    ) -> str:
        """Get information about a file (exists, size, line count)."""
        try:
            info = await fs.get_file_info(path)
            if not info.get("exists"):
                return f"File does not exist: {path}"

            parts = [f"Path: {info['path']}"]
            if "size_bytes" in info:
                parts.append(f"Size: {info['size_bytes']} bytes")
            if "line_count" in info:
                parts.append(f"Lines: {info['line_count']}")

            return "\n".join(parts)
        except Exception as e:
            return f"Error getting file info: {str(e)}"

    return [
        read_file,
        write_file,
        list_directory,
        glob_files,
        search_in_file,
        delete_file,
        file_info,
    ]


# Convenience constant for tools (requires middleware to be set up)
FILESYSTEM_TOOL_NAMES = [
    "read_file",
    "write_file",
    "list_directory",
    "glob_files",
    "search_in_file",
    "delete_file",
    "file_info",
]
