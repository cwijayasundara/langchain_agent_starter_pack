"""Backend factory for creating storage backends."""

from typing import Literal

from shared.harness.backends.base import StorageBackend
from shared.harness.backends.state import StateBackend
from shared.harness.backends.filesystem import FilesystemBackend
from shared.harness.backends.gcs import GCSBackend
from shared.harness.backends.composite import CompositeBackend


def create_backend(
    backend_type: Literal["state", "filesystem", "gcs", "composite"] = "filesystem",
    storage_path: str = "./workspace",
    gcs_bucket: str | None = None,
) -> StorageBackend:
    """Create a storage backend based on configuration.

    This is a standalone factory function that doesn't depend on
    application settings. Use this when you want explicit control
    over backend configuration.

    Args:
        backend_type: Type of backend to create
        storage_path: Base path for filesystem backend
        gcs_bucket: GCS bucket name (required for gcs backend)

    Returns:
        Configured storage backend

    Raises:
        ValueError: If invalid backend type or missing required config
    """
    if backend_type == "state":
        return StateBackend()

    elif backend_type == "filesystem":
        return FilesystemBackend(base_path=storage_path)

    elif backend_type == "gcs":
        if not gcs_bucket:
            raise ValueError("gcs_bucket must be provided for GCS backend")
        return GCSBackend(bucket_name=gcs_bucket)

    elif backend_type == "composite":
        state = StateBackend()
        filesystem = FilesystemBackend(base_path=storage_path)
        gcs = GCSBackend(bucket_name=gcs_bucket) if gcs_bucket else None

        return CompositeBackend(
            state_backend=state,
            filesystem_backend=filesystem,
            gcs_backend=gcs,
        )

    else:
        raise ValueError(f"Unknown storage backend: {backend_type}")


# Cache for default backend instance
_default_backend: StorageBackend | None = None


def get_default_backend(
    backend_type: str = "filesystem",
    storage_path: str = "./workspace",
    gcs_bucket: str | None = None,
) -> StorageBackend:
    """Get or create the default backend instance.

    This provides a cached singleton backend for applications that
    want a shared backend instance.

    Args:
        backend_type: Type of backend (only used on first call)
        storage_path: Storage path (only used on first call)
        gcs_bucket: GCS bucket (only used on first call)

    Returns:
        Cached storage backend instance
    """
    global _default_backend
    if _default_backend is None:
        _default_backend = create_backend(
            backend_type=backend_type,  # type: ignore
            storage_path=storage_path,
            gcs_bucket=gcs_bucket,
        )
    return _default_backend


def reset_default_backend() -> None:
    """Reset the default backend instance.

    Useful for testing or reconfiguration.
    """
    global _default_backend
    _default_backend = None
