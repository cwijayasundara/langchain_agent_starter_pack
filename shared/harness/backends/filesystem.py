"""Local filesystem storage backend."""

import os
from pathlib import Path
from typing import AsyncIterator

import aiofiles
import aiofiles.os

from shared.harness.backends.base import StorageBackend


class FilesystemBackend(StorageBackend):
    """Local filesystem storage backend.

    Stores files on the local disk. Suitable for local development
    and single-instance deployments.

    Security: Path validation prevents directory traversal attacks.
    """

    def __init__(self, base_path: str = "./workspace"):
        """Initialize filesystem backend.

        Args:
            base_path: Base directory for all file operations.
                      All paths are relative to this directory.
        """
        self.base_path = Path(base_path).resolve()
        self.base_path.mkdir(parents=True, exist_ok=True)

    def _resolve_path(self, path: str) -> Path:
        """Resolve path relative to base and validate it's within base.

        Args:
            path: Path to resolve

        Returns:
            Resolved absolute path

        Raises:
            ValueError: If path escapes base directory
        """
        path = self.normalize_path(path)
        if path.startswith("/"):
            path = path[1:]
        resolved = (self.base_path / path).resolve()

        # Security: ensure path is within base_path
        if not str(resolved).startswith(str(self.base_path)):
            raise ValueError(f"Path escapes base directory: {path}")

        return resolved

    async def read(self, path: str) -> str:
        """Read file from filesystem."""
        resolved = self._resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {path}")
        async with aiofiles.open(resolved, "r", encoding="utf-8") as f:
            return await f.read()

    async def write(self, path: str, content: str) -> None:
        """Write content to filesystem."""
        resolved = self._resolve_path(path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(resolved, "w", encoding="utf-8") as f:
            await f.write(content)

    async def delete(self, path: str) -> None:
        """Delete file or directory from filesystem."""
        resolved = self._resolve_path(path)
        if resolved.is_file():
            await aiofiles.os.remove(resolved)
        elif resolved.is_dir():
            import shutil
            shutil.rmtree(resolved)

    async def exists(self, path: str) -> bool:
        """Check if path exists on filesystem."""
        resolved = self._resolve_path(path)
        return resolved.exists()

    async def list_dir(self, path: str) -> list[str]:
        """List directory contents."""
        resolved = self._resolve_path(path)
        if not resolved.is_dir():
            raise FileNotFoundError(f"Directory not found: {path}")
        return sorted([entry.name for entry in resolved.iterdir()])

    async def mkdir(self, path: str) -> None:
        """Create directory on filesystem."""
        resolved = self._resolve_path(path)
        resolved.mkdir(parents=True, exist_ok=True)

    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob pattern matching."""
        pattern = self.normalize_path(pattern)
        if pattern.startswith("/"):
            pattern = pattern[1:]

        for match in self.base_path.glob(pattern):
            if match.is_file():
                # Return path relative to base
                rel_path = match.relative_to(self.base_path)
                yield "/" + str(rel_path.as_posix())

    async def read_bytes(self, path: str) -> bytes:
        """Read file as bytes."""
        resolved = self._resolve_path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"File not found: {path}")
        async with aiofiles.open(resolved, "rb") as f:
            return await f.read()

    async def write_bytes(self, path: str, content: bytes) -> None:
        """Write bytes to file."""
        resolved = self._resolve_path(path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(resolved, "wb") as f:
            await f.write(content)
