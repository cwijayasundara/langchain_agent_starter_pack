"""Filesystem middleware for agent file operations."""

from shared.harness.backends import StorageBackend, get_default_backend


class FilesystemMiddleware:
    """Middleware providing file operations to agents.

    Wraps the storage backend and provides common file operations
    that agents can use through tools. This middleware abstracts
    the underlying storage system from the agent.

    Example:
        from shared.harness.middleware import FilesystemMiddleware
        from shared.harness.backends import FilesystemBackend

        backend = FilesystemBackend(base_path="./workspace")
        fs = FilesystemMiddleware(backend=backend)

        # Use in agent
        content = await fs.read_file("/docs/readme.md")
    """

    def __init__(self, backend: StorageBackend | None = None):
        """Initialize filesystem middleware.

        Args:
            backend: Storage backend to use. If None, uses the default
                    backend from the factory.
        """
        self._backend = backend

    @property
    def backend(self) -> StorageBackend:
        """Get the storage backend, lazy-loading default if needed."""
        if self._backend is None:
            self._backend = get_default_backend()
        return self._backend

    async def read_file(self, path: str) -> str:
        """Read file contents.

        Args:
            path: Path to the file

        Returns:
            File contents as string

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        return await self.backend.read(path)

    async def write_file(self, path: str, content: str) -> None:
        """Write content to file.

        Args:
            path: Path to write to
            content: Content to write
        """
        await self.backend.write(path, content)

    async def list_directory(self, path: str = "/") -> list[str]:
        """List directory contents.

        Args:
            path: Directory path (default: root)

        Returns:
            List of entries in directory
        """
        return await self.backend.list_dir(path)

    async def file_exists(self, path: str) -> bool:
        """Check if file exists.

        Args:
            path: Path to check

        Returns:
            True if file exists
        """
        return await self.backend.exists(path)

    async def delete_file(self, path: str) -> None:
        """Delete file.

        Args:
            path: Path to delete
        """
        await self.backend.delete(path)

    async def create_directory(self, path: str) -> None:
        """Create directory.

        Args:
            path: Directory path to create
        """
        await self.backend.mkdir(path)

    async def glob_files(self, pattern: str) -> list[str]:
        """Find files matching pattern.

        Args:
            pattern: Glob pattern (e.g., "**/*.py")

        Returns:
            List of matching file paths
        """
        results = []
        async for path in self.backend.glob(pattern):
            results.append(path)
        return results

    async def read_lines(self, path: str, start: int = 0, end: int | None = None) -> str:
        """Read specific lines from file.

        Args:
            path: Path to the file
            start: Starting line (0-indexed)
            end: Ending line (exclusive, None for end of file)

        Returns:
            Content of selected lines
        """
        content = await self.backend.read(path)
        lines = content.split("\n")

        if end is None:
            end = len(lines)

        selected = lines[start:end]
        return "\n".join(selected)

    async def append_file(self, path: str, content: str) -> None:
        """Append content to file.

        Args:
            path: Path to the file
            content: Content to append
        """
        try:
            existing = await self.backend.read(path)
            new_content = existing + content
        except FileNotFoundError:
            new_content = content

        await self.backend.write(path, new_content)

    async def search_in_file(self, path: str, pattern: str) -> list[tuple[int, str]]:
        """Search for pattern in file, return matching lines with numbers.

        Args:
            path: Path to the file
            pattern: Regex pattern to search for

        Returns:
            List of (line_number, line_content) tuples for matches
        """
        import re

        content = await self.backend.read(path)
        lines = content.split("\n")
        matches = []

        regex = re.compile(pattern)
        for i, line in enumerate(lines, start=1):
            if regex.search(line):
                matches.append((i, line))

        return matches

    async def get_file_info(self, path: str) -> dict:
        """Get file information.

        Args:
            path: Path to the file

        Returns:
            Dictionary with file info (exists, path, size_bytes, line_count)
        """
        exists = await self.backend.exists(path)
        if not exists:
            return {"exists": False, "path": path}

        try:
            content = await self.backend.read(path)
            lines = content.count("\n") + 1
            size = len(content.encode("utf-8"))

            return {
                "exists": True,
                "path": path,
                "size_bytes": size,
                "line_count": lines,
            }
        except Exception:
            return {"exists": True, "path": path, "error": "Could not read file info"}
