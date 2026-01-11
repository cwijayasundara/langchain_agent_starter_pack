"""Backend factory."""

from functools import lru_cache

from app.core.config import get_settings
from app.core.backends.base import StorageBackend
from app.core.backends.state import StateBackend
from app.core.backends.filesystem import FilesystemBackend
from app.core.backends.gcs import GCSBackend
from app.core.backends.composite import CompositeBackend


@lru_cache
def get_backend() -> StorageBackend:
    """Get configured storage backend."""
    settings = get_settings()

    if settings.storage_backend == "state":
        return StateBackend()

    elif settings.storage_backend == "filesystem":
        return FilesystemBackend(base_path=settings.storage_path)

    elif settings.storage_backend == "gcs":
        if not settings.gcs_bucket:
            raise ValueError("GCS_BUCKET must be set for GCS backend")
        return GCSBackend(bucket_name=settings.gcs_bucket)

    elif settings.storage_backend == "composite":
        state = StateBackend()
        filesystem = FilesystemBackend(base_path=settings.storage_path)
        gcs = None
        if settings.gcs_bucket:
            gcs = GCSBackend(bucket_name=settings.gcs_bucket)

        return CompositeBackend(
            state_backend=state,
            filesystem_backend=filesystem,
            gcs_backend=gcs,
        )

    else:
        raise ValueError(f"Unknown storage backend: {settings.storage_backend}")
