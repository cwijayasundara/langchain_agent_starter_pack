"""Storage backends for the harness module.

This module provides pluggable storage backends for agent file operations:

- **StateBackend**: In-memory ephemeral storage for testing and temp workspaces
- **FilesystemBackend**: Local filesystem with path sandboxing
- **GCSBackend**: Google Cloud Storage for distributed deployments
- **CompositeBackend**: Hybrid routing based on path prefixes

Example usage:
    from shared.harness.backends import create_backend, FilesystemBackend

    # Create explicitly
    backend = FilesystemBackend(base_path="./workspace")

    # Or use factory
    backend = create_backend(
        backend_type="composite",
        storage_path="./workspace",
        gcs_bucket="my-bucket",
    )

    # Use the backend
    await backend.write("/docs/readme.md", "# Hello")
    content = await backend.read("/docs/readme.md")
"""

from shared.harness.backends.base import StorageBackend
from shared.harness.backends.state import StateBackend
from shared.harness.backends.filesystem import FilesystemBackend
from shared.harness.backends.gcs import GCSBackend
from shared.harness.backends.composite import CompositeBackend
from shared.harness.backends.factory import (
    create_backend,
    get_default_backend,
    reset_default_backend,
)

__all__ = [
    "StorageBackend",
    "StateBackend",
    "FilesystemBackend",
    "GCSBackend",
    "CompositeBackend",
    "create_backend",
    "get_default_backend",
    "reset_default_backend",
]
