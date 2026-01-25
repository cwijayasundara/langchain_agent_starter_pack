"""Composite storage backend for hybrid local+cloud storage."""

from typing import AsyncIterator

from shared.harness.backends.base import StorageBackend
from shared.harness.backends.state import StateBackend
from shared.harness.backends.filesystem import FilesystemBackend
from shared.harness.backends.gcs import GCSBackend


class CompositeBackend(StorageBackend):
    """Composite backend that routes to different backends based on path.

    Routes paths based on prefix:
    - /tmp/* -> StateBackend (ephemeral)
    - /workspace/* -> FilesystemBackend (local)
    - /artifacts/* -> GCSBackend (persistent cloud)

    This allows mixing fast local storage with persistent cloud storage.
    """

    def __init__(
        self,
        state_backend: StateBackend | None = None,
        filesystem_backend: FilesystemBackend | None = None,
        gcs_backend: GCSBackend | None = None,
    ):
        """Initialize composite backend.

        Args:
            state_backend: In-memory backend for /tmp/ paths
            filesystem_backend: Local filesystem backend for /workspace/ paths
            gcs_backend: GCS backend for /artifacts/ paths
        """
        self.state = state_backend or StateBackend()
        self.filesystem = filesystem_backend
        self.gcs = gcs_backend

        # Route prefixes to backends
        self._routes: list[tuple[str, StorageBackend]] = [
            ("/tmp/", self.state),
        ]

        if self.filesystem:
            self._routes.append(("/workspace/", self.filesystem))

        if self.gcs:
            self._routes.append(("/artifacts/", self.gcs))

        # Default backend for unmatched paths
        self._default = self.filesystem or self.state

    def _get_backend(self, path: str) -> tuple[StorageBackend, str]:
        """Get appropriate backend and adjusted path.

        Args:
            path: Original path

        Returns:
            Tuple of (backend, adjusted_path)
        """
        path = self.normalize_path(path)
        if not path.startswith("/"):
            path = "/" + path

        for prefix, backend in self._routes:
            if path.startswith(prefix):
                # Remove prefix for backend-relative path
                rel_path = path[len(prefix) - 1:]  # Keep leading /
                return backend, rel_path

        return self._default, path

    async def read(self, path: str) -> str:
        """Read from appropriate backend."""
        backend, rel_path = self._get_backend(path)
        return await backend.read(rel_path)

    async def write(self, path: str, content: str) -> None:
        """Write to appropriate backend."""
        backend, rel_path = self._get_backend(path)
        await backend.write(rel_path, content)

    async def delete(self, path: str) -> None:
        """Delete from appropriate backend."""
        backend, rel_path = self._get_backend(path)
        await backend.delete(rel_path)

    async def exists(self, path: str) -> bool:
        """Check existence in appropriate backend."""
        backend, rel_path = self._get_backend(path)
        return await backend.exists(rel_path)

    async def list_dir(self, path: str) -> list[str]:
        """List directory in appropriate backend."""
        backend, rel_path = self._get_backend(path)
        return await backend.list_dir(rel_path)

    async def mkdir(self, path: str) -> None:
        """Create directory in appropriate backend."""
        backend, rel_path = self._get_backend(path)
        await backend.mkdir(rel_path)

    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob across all backends."""
        pattern = self.normalize_path(pattern)
        if not pattern.startswith("/"):
            pattern = "/" + pattern

        seen = set()

        for prefix, backend in self._routes:
            if pattern.startswith(prefix) or "*" in pattern:
                # Adjust pattern for backend
                if pattern.startswith(prefix):
                    rel_pattern = pattern[len(prefix) - 1:]
                else:
                    rel_pattern = pattern

                async for match in backend.glob(rel_pattern):
                    # Add prefix back to result
                    full_path = prefix[:-1] + match if pattern.startswith(prefix) else match
                    if full_path not in seen:
                        seen.add(full_path)
                        yield full_path

    async def read_bytes(self, path: str) -> bytes:
        """Read bytes from appropriate backend."""
        backend, rel_path = self._get_backend(path)
        return await backend.read_bytes(rel_path)

    async def write_bytes(self, path: str, content: bytes) -> None:
        """Write bytes to appropriate backend."""
        backend, rel_path = self._get_backend(path)
        await backend.write_bytes(rel_path, content)

    def get_backend_for_path(self, path: str) -> str:
        """Get the name of backend that handles this path.

        Args:
            path: Path to check

        Returns:
            Backend name ("state", "filesystem", "gcs", or "unknown")
        """
        backend, _ = self._get_backend(path)
        if backend is self.state:
            return "state"
        elif backend is self.filesystem:
            return "filesystem"
        elif backend is self.gcs:
            return "gcs"
        return "unknown"
