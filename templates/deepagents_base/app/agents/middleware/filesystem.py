"""Filesystem middleware for agent file operations."""

from app.core.backends import StorageBackend, get_backend


class FilesystemMiddleware:
    """Middleware providing file operations to agents.

    Wraps the storage backend and provides common file operations
    that agents can use through tools.
    """

    def __init__(self, backend: StorageBackend | None = None):
        self._backend = backend

    @property
    def backend(self) -> StorageBackend:
        if self._backend is None:
            self._backend = get_backend()
        return self._backend

    async def read_file(self, path: str) -> str:
        """Read file contents."""
        return await self.backend.read(path)

    async def write_file(self, path: str, content: str) -> None:
        """Write content to file."""
        await self.backend.write(path, content)

    async def list_directory(self, path: str = "/") -> list[str]:
        """List directory contents."""
        return await self.backend.list_dir(path)

    async def file_exists(self, path: str) -> bool:
        """Check if file exists."""
        return await self.backend.exists(path)

    async def delete_file(self, path: str) -> None:
        """Delete file."""
        await self.backend.delete(path)

    async def create_directory(self, path: str) -> None:
        """Create directory."""
        await self.backend.mkdir(path)

    async def glob_files(self, pattern: str) -> list[str]:
        """Find files matching pattern."""
        results = []
        async for path in self.backend.glob(pattern):
            results.append(path)
        return results

    async def read_lines(self, path: str, start: int = 0, end: int | None = None) -> str:
        """Read specific lines from file."""
        content = await self.backend.read(path)
        lines = content.split("\n")

        if end is None:
            end = len(lines)

        selected = lines[start:end]
        return "\n".join(selected)

    async def append_file(self, path: str, content: str) -> None:
        """Append content to file."""
        try:
            existing = await self.backend.read(path)
            new_content = existing + content
        except FileNotFoundError:
            new_content = content

        await self.backend.write(path, new_content)

    async def search_in_file(self, path: str, pattern: str) -> list[tuple[int, str]]:
        """Search for pattern in file, return matching lines with numbers."""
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
        """Get file information."""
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
