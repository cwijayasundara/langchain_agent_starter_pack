"""Ephemeral in-memory state backend."""

from pathlib import PurePosixPath
from typing import AsyncIterator
import fnmatch

from shared.harness.backends.base import StorageBackend


class StateBackend(StorageBackend):
    """Ephemeral in-memory storage backend.

    Stores all data in memory. Data is lost when the process ends.
    Useful for testing and temporary workspaces.
    """

    def __init__(self):
        self._files: dict[str, str] = {}
        self._dirs: set[str] = {"/"}

    async def read(self, path: str) -> str:
        """Read file contents from memory."""
        path = self.normalize_path(path)
        if path not in self._files:
            raise FileNotFoundError(f"File not found: {path}")
        return self._files[path]

    async def write(self, path: str, content: str) -> None:
        """Write content to memory."""
        path = self.normalize_path(path)
        # Ensure parent directories exist
        parent = str(PurePosixPath(path).parent)
        await self.mkdir(parent)
        self._files[path] = content

    async def delete(self, path: str) -> None:
        """Delete a file from memory."""
        path = self.normalize_path(path)
        if path in self._files:
            del self._files[path]
        elif path in self._dirs:
            # Remove directory and all contents
            self._dirs.discard(path)
            prefix = path.rstrip("/") + "/"
            to_delete = [k for k in self._files if k.startswith(prefix)]
            for k in to_delete:
                del self._files[k]
            to_delete_dirs = [d for d in self._dirs if d.startswith(prefix)]
            for d in to_delete_dirs:
                self._dirs.discard(d)

    async def exists(self, path: str) -> bool:
        """Check if path exists in memory."""
        path = self.normalize_path(path)
        return path in self._files or path in self._dirs

    async def list_dir(self, path: str) -> list[str]:
        """List directory contents."""
        path = self.normalize_path(path).rstrip("/")
        if path == "":
            path = "/"

        if path not in self._dirs and path != "/":
            raise FileNotFoundError(f"Directory not found: {path}")

        prefix = path.rstrip("/") + "/" if path != "/" else "/"
        results = set()

        # Add files
        for file_path in self._files:
            if file_path.startswith(prefix):
                remainder = file_path[len(prefix):]
                if "/" in remainder:
                    results.add(remainder.split("/")[0])
                else:
                    results.add(remainder)

        # Add directories
        for dir_path in self._dirs:
            if dir_path.startswith(prefix) and dir_path != path:
                remainder = dir_path[len(prefix):]
                if "/" in remainder:
                    results.add(remainder.split("/")[0])
                elif remainder:
                    results.add(remainder)

        return sorted(results)

    async def mkdir(self, path: str) -> None:
        """Create directory in memory."""
        path = self.normalize_path(path)
        parts = PurePosixPath(path).parts
        current = ""
        for part in parts:
            current = f"{current}/{part}" if current else f"/{part}"
            current = current.replace("//", "/")
            self._dirs.add(current)

    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob pattern matching."""
        pattern = self.normalize_path(pattern)
        for path in self._files:
            if fnmatch.fnmatch(path, pattern):
                yield path

    def clear(self) -> None:
        """Clear all data."""
        self._files.clear()
        self._dirs = {"/"}
