"""Base storage backend interface."""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import AsyncIterator


class StorageBackend(ABC):
    """Abstract base class for storage backends.

    Storage backends provide a consistent interface for file operations
    across different storage systems (memory, filesystem, cloud storage).
    """

    @abstractmethod
    async def read(self, path: str) -> str:
        """Read file contents.

        Args:
            path: Path to the file

        Returns:
            File contents as string

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        pass

    @abstractmethod
    async def write(self, path: str, content: str) -> None:
        """Write content to file.

        Args:
            path: Path to write to
            content: Content to write
        """
        pass

    @abstractmethod
    async def delete(self, path: str) -> None:
        """Delete a file or directory.

        Args:
            path: Path to delete
        """
        pass

    @abstractmethod
    async def exists(self, path: str) -> bool:
        """Check if file or directory exists.

        Args:
            path: Path to check

        Returns:
            True if exists, False otherwise
        """
        pass

    @abstractmethod
    async def list_dir(self, path: str) -> list[str]:
        """List directory contents.

        Args:
            path: Directory path

        Returns:
            List of entries in directory

        Raises:
            FileNotFoundError: If directory doesn't exist
        """
        pass

    @abstractmethod
    async def mkdir(self, path: str) -> None:
        """Create directory.

        Args:
            path: Directory path to create
        """
        pass

    @abstractmethod
    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob pattern matching.

        Args:
            pattern: Glob pattern (e.g., "**/*.py")

        Yields:
            Matching file paths
        """
        pass

    async def read_bytes(self, path: str) -> bytes:
        """Read file as bytes.

        Args:
            path: Path to the file

        Returns:
            File contents as bytes
        """
        content = await self.read(path)
        return content.encode("utf-8")

    async def write_bytes(self, path: str, content: bytes) -> None:
        """Write bytes to file.

        Args:
            path: Path to write to
            content: Bytes to write
        """
        await self.write(path, content.decode("utf-8"))

    def normalize_path(self, path: str) -> str:
        """Normalize path for consistent handling.

        Args:
            path: Path to normalize

        Returns:
            Normalized path string
        """
        return str(Path(path).as_posix())
