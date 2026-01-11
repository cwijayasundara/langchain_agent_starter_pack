"""Base storage backend interface."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import AsyncIterator


class StorageBackend(ABC):
    """Abstract base class for storage backends."""

    @abstractmethod
    async def read(self, path: str) -> str:
        """Read file contents."""
        pass

    @abstractmethod
    async def write(self, path: str, content: str) -> None:
        """Write content to file."""
        pass

    @abstractmethod
    async def delete(self, path: str) -> None:
        """Delete a file."""
        pass

    @abstractmethod
    async def exists(self, path: str) -> bool:
        """Check if file exists."""
        pass

    @abstractmethod
    async def list_dir(self, path: str) -> list[str]:
        """List directory contents."""
        pass

    @abstractmethod
    async def mkdir(self, path: str) -> None:
        """Create directory."""
        pass

    @abstractmethod
    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob pattern matching."""
        pass

    async def read_bytes(self, path: str) -> bytes:
        """Read file as bytes."""
        content = await self.read(path)
        return content.encode("utf-8")

    async def write_bytes(self, path: str, content: bytes) -> None:
        """Write bytes to file."""
        await self.write(path, content.decode("utf-8"))

    def normalize_path(self, path: str) -> str:
        """Normalize path for consistent handling."""
        return str(Path(path).as_posix())
