"""Google Cloud Storage backend."""

from typing import AsyncIterator
import asyncio
from functools import partial

from google.cloud import storage
from google.cloud.exceptions import NotFound

from shared.harness.backends.base import StorageBackend


class GCSBackend(StorageBackend):
    """Google Cloud Storage backend.

    Stores files in GCS bucket. Suitable for distributed deployments
    and persistent storage across multiple instances.

    Requires google-cloud-storage package and GCP credentials.
    """

    def __init__(self, bucket_name: str, prefix: str = "workspace"):
        """Initialize GCS backend.

        Args:
            bucket_name: GCS bucket name
            prefix: Prefix for all paths within the bucket
        """
        self.bucket_name = bucket_name
        self.prefix = prefix.strip("/")
        self._client: storage.Client | None = None
        self._bucket: storage.Bucket | None = None

    @property
    def client(self) -> storage.Client:
        """Get lazy-initialized GCS client."""
        if self._client is None:
            self._client = storage.Client()
        return self._client

    @property
    def bucket(self) -> storage.Bucket:
        """Get lazy-initialized bucket reference."""
        if self._bucket is None:
            self._bucket = self.client.bucket(self.bucket_name)
        return self._bucket

    def _blob_name(self, path: str) -> str:
        """Get blob name from path."""
        path = self.normalize_path(path).lstrip("/")
        return f"{self.prefix}/{path}" if self.prefix else path

    async def _run_sync(self, func, *args, **kwargs):
        """Run sync function in executor."""
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, partial(func, *args, **kwargs))

    async def read(self, path: str) -> str:
        """Read file from GCS."""
        blob_name = self._blob_name(path)
        blob = self.bucket.blob(blob_name)

        try:
            content = await self._run_sync(blob.download_as_text)
            return content
        except NotFound:
            raise FileNotFoundError(f"File not found: {path}")

    async def write(self, path: str, content: str) -> None:
        """Write content to GCS."""
        blob_name = self._blob_name(path)
        blob = self.bucket.blob(blob_name)
        await self._run_sync(blob.upload_from_string, content, content_type="text/plain")

    async def delete(self, path: str) -> None:
        """Delete blob from GCS."""
        blob_name = self._blob_name(path)

        # Check if it's a "directory" (prefix)
        prefix = blob_name.rstrip("/") + "/"
        blobs = list(self.bucket.list_blobs(prefix=prefix, max_results=1))

        if blobs:
            # Delete all blobs with this prefix
            blobs_to_delete = list(self.bucket.list_blobs(prefix=prefix))
            for blob in blobs_to_delete:
                await self._run_sync(blob.delete)
        else:
            # Delete single blob
            blob = self.bucket.blob(blob_name)
            try:
                await self._run_sync(blob.delete)
            except NotFound:
                pass

    async def exists(self, path: str) -> bool:
        """Check if blob exists in GCS."""
        blob_name = self._blob_name(path)
        blob = self.bucket.blob(blob_name)

        # Check if blob exists
        if await self._run_sync(blob.exists):
            return True

        # Check if it's a "directory" prefix
        prefix = blob_name.rstrip("/") + "/"
        blobs = list(self.bucket.list_blobs(prefix=prefix, max_results=1))
        return len(blobs) > 0

    async def list_dir(self, path: str) -> list[str]:
        """List directory contents in GCS."""
        blob_name = self._blob_name(path)
        prefix = blob_name.rstrip("/") + "/" if blob_name else ""

        # Use delimiter to get only immediate children
        iterator = self.bucket.list_blobs(prefix=prefix, delimiter="/")
        blobs = list(iterator)
        prefixes = list(iterator.prefixes)

        results = set()

        # Add files
        for blob in blobs:
            name = blob.name[len(prefix):].rstrip("/")
            if name:
                results.add(name)

        # Add directories
        for p in prefixes:
            name = p[len(prefix):].rstrip("/")
            if name:
                results.add(name)

        return sorted(results)

    async def mkdir(self, path: str) -> None:
        """Create directory marker in GCS.

        GCS doesn't need explicit directory creation, but this
        can create a placeholder if needed.
        """
        pass

    async def glob(self, pattern: str) -> AsyncIterator[str]:
        """Glob pattern matching in GCS."""
        import fnmatch

        pattern = self.normalize_path(pattern).lstrip("/")
        full_pattern = f"{self.prefix}/{pattern}" if self.prefix else pattern

        # List all blobs and filter
        for blob in self.bucket.list_blobs(prefix=self.prefix):
            if fnmatch.fnmatch(blob.name, full_pattern):
                # Return path relative to prefix
                rel_path = blob.name[len(self.prefix):].lstrip("/") if self.prefix else blob.name
                yield "/" + rel_path

    async def read_bytes(self, path: str) -> bytes:
        """Read file as bytes from GCS."""
        blob_name = self._blob_name(path)
        blob = self.bucket.blob(blob_name)

        try:
            content = await self._run_sync(blob.download_as_bytes)
            return content
        except NotFound:
            raise FileNotFoundError(f"File not found: {path}")

    async def write_bytes(self, path: str, content: bytes) -> None:
        """Write bytes to GCS."""
        blob_name = self._blob_name(path)
        blob = self.bucket.blob(blob_name)
        await self._run_sync(
            blob.upload_from_string, content, content_type="application/octet-stream"
        )
