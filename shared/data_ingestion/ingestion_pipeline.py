"""Data ingestion pipeline for RAG applications.

This module provides a high-level pipeline for ingesting documents
into Gemini File Search Store for RAG applications.
"""

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from concurrent.futures import ThreadPoolExecutor
import mimetypes

import structlog

from shared.data_ingestion.file_search_store import (
    FileSearchStore,
    FileSearchConfig,
    ChunkingConfig,
    FileMetadata,
)

logger = structlog.get_logger(__name__)

# Supported file types for Gemini File Search
SUPPORTED_EXTENSIONS = {
    # Documents
    ".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt",
    # Spreadsheets
    ".xls", ".xlsx", ".csv",
    # Code
    ".py", ".js", ".ts", ".java", ".go", ".rs", ".cpp", ".c", ".h",
    ".html", ".css", ".json", ".xml", ".yaml", ".yml", ".toml",
    # Markup
    ".md", ".rst", ".tex",
}


@dataclass
class IngestionResult:
    """Result of ingesting a single file.

    Attributes:
        file_path: Original file path
        file_name: Name in the store
        success: Whether ingestion succeeded
        error: Error message if failed
        metadata: File metadata
    """

    file_path: str
    file_name: str | None = None
    success: bool = True
    error: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class BatchIngestionResult:
    """Result of batch ingestion.

    Attributes:
        total: Total files processed
        successful: Successfully ingested files
        failed: Failed files
        results: Individual file results
        store_name: File search store name
    """

    total: int = 0
    successful: int = 0
    failed: int = 0
    results: list[IngestionResult] = field(default_factory=list)
    store_name: str | None = None

    def add_result(self, result: IngestionResult) -> None:
        """Add a result to the batch."""
        self.results.append(result)
        self.total += 1
        if result.success:
            self.successful += 1
        else:
            self.failed += 1


class IngestionPipeline:
    """High-level pipeline for document ingestion.

    This pipeline handles:
    - File discovery and filtering
    - Parallel uploads
    - Metadata extraction
    - Progress tracking
    - Error handling

    Example:
        # Create pipeline
        pipeline = IngestionPipeline(
            store_name="my-knowledge-base",
            api_key="your-api-key",
        )

        # Ingest a directory
        result = await pipeline.ingest_directory(
            "./documents",
            patterns=["*.pdf", "*.md"],
            metadata={"source": "documentation"},
        )

        print(f"Ingested {result.successful}/{result.total} files")

        # Get the store for querying
        store = pipeline.get_store()
        response = store.query("What is the main topic?")
    """

    def __init__(
        self,
        store_name: str | None = None,
        api_key: str | None = None,
        create_store: bool = True,
        chunking: ChunkingConfig | None = None,
        max_workers: int = 4,
    ):
        """Initialize the ingestion pipeline.

        Args:
            store_name: Name for the file search store
            api_key: Gemini API key
            create_store: Create store if it doesn't exist
            chunking: Default chunking configuration
            max_workers: Max parallel uploads
        """
        self.api_key = api_key
        self.chunking = chunking or ChunkingConfig()
        self.max_workers = max_workers
        self._store: FileSearchStore | None = None

        if store_name and create_store:
            config = FileSearchConfig(
                display_name=store_name,
                api_key=api_key,
                chunking=self.chunking,
            )
            self._store = FileSearchStore.create(config)
        elif store_name:
            self._store = FileSearchStore.get(store_name, api_key)

    def get_store(self) -> FileSearchStore:
        """Get the underlying file search store."""
        if not self._store:
            raise ValueError("Store not initialized. Call create_store() first.")
        return self._store

    def create_store(self, name: str) -> FileSearchStore:
        """Create a new file search store.

        Args:
            name: Store display name

        Returns:
            FileSearchStore instance
        """
        config = FileSearchConfig(
            display_name=name,
            api_key=self.api_key,
            chunking=self.chunking,
        )
        self._store = FileSearchStore.create(config)
        return self._store

    def use_store(self, store_name: str) -> FileSearchStore:
        """Use an existing file search store.

        Args:
            store_name: Store name or ID

        Returns:
            FileSearchStore instance
        """
        self._store = FileSearchStore.get(store_name, self.api_key)
        return self._store

    async def ingest_file(
        self,
        file_path: str | Path,
        metadata: dict | None = None,
        chunking: ChunkingConfig | None = None,
    ) -> IngestionResult:
        """Ingest a single file.

        Args:
            file_path: Path to the file
            metadata: Custom metadata
            chunking: Chunking configuration override

        Returns:
            IngestionResult
        """
        file_path = Path(file_path)

        if not self._store:
            raise ValueError("Store not initialized")

        # Check if file type is supported
        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return IngestionResult(
                file_path=str(file_path),
                success=False,
                error=f"Unsupported file type: {file_path.suffix}",
            )

        try:
            # Convert metadata dict to FileMetadata list
            file_metadata = None
            if metadata:
                file_metadata = [
                    FileMetadata(key=k, value=v)
                    for k, v in metadata.items()
                ]

            # Upload file
            file_name = await asyncio.to_thread(
                self._store.upload_file,
                file_path=file_path,
                display_name=file_path.name,
                metadata=file_metadata,
                chunking=chunking or self.chunking,
            )

            logger.info(
                "file_ingested",
                file_path=str(file_path),
                file_name=file_name,
            )

            return IngestionResult(
                file_path=str(file_path),
                file_name=file_name,
                success=True,
                metadata=metadata or {},
            )

        except Exception as e:
            logger.error(
                "file_ingestion_failed",
                file_path=str(file_path),
                error=str(e),
            )
            return IngestionResult(
                file_path=str(file_path),
                success=False,
                error=str(e),
            )

    async def ingest_files(
        self,
        file_paths: list[str | Path],
        metadata: dict | None = None,
        chunking: ChunkingConfig | None = None,
    ) -> BatchIngestionResult:
        """Ingest multiple files in parallel.

        Args:
            file_paths: List of file paths
            metadata: Common metadata for all files
            chunking: Chunking configuration

        Returns:
            BatchIngestionResult
        """
        batch_result = BatchIngestionResult(
            store_name=self._store.store_name if self._store else None
        )

        # Create tasks for parallel ingestion
        tasks = [
            self.ingest_file(path, metadata, chunking)
            for path in file_paths
        ]

        # Execute with semaphore for concurrency control
        semaphore = asyncio.Semaphore(self.max_workers)

        async def bounded_ingest(task):
            async with semaphore:
                return await task

        results = await asyncio.gather(
            *[bounded_ingest(task) for task in tasks],
            return_exceptions=True,
        )

        for result in results:
            if isinstance(result, Exception):
                batch_result.add_result(IngestionResult(
                    file_path="unknown",
                    success=False,
                    error=str(result),
                ))
            else:
                batch_result.add_result(result)

        logger.info(
            "batch_ingestion_complete",
            total=batch_result.total,
            successful=batch_result.successful,
            failed=batch_result.failed,
        )

        return batch_result

    async def ingest_directory(
        self,
        directory: str | Path,
        patterns: list[str] | None = None,
        recursive: bool = True,
        metadata: dict | None = None,
        chunking: ChunkingConfig | None = None,
        exclude_patterns: list[str] | None = None,
    ) -> BatchIngestionResult:
        """Ingest all matching files from a directory.

        Args:
            directory: Directory path
            patterns: Glob patterns (default: all supported types)
            recursive: Search subdirectories
            metadata: Common metadata for all files
            chunking: Chunking configuration
            exclude_patterns: Patterns to exclude

        Returns:
            BatchIngestionResult
        """
        directory = Path(directory)

        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        # Default to all supported extensions
        if not patterns:
            patterns = [f"*{ext}" for ext in SUPPORTED_EXTENSIONS]

        # Collect matching files
        all_files: set[Path] = set()
        for pattern in patterns:
            if recursive:
                all_files.update(directory.rglob(pattern))
            else:
                all_files.update(directory.glob(pattern))

        # Apply exclusions
        if exclude_patterns:
            for pattern in exclude_patterns:
                excluded = set(directory.rglob(pattern) if recursive else directory.glob(pattern))
                all_files -= excluded

        # Filter to actual files
        files = [f for f in all_files if f.is_file()]

        logger.info(
            "directory_scan_complete",
            directory=str(directory),
            patterns=patterns,
            files_found=len(files),
        )

        return await self.ingest_files(files, metadata, chunking)

    async def ingest_urls(
        self,
        urls: list[str],
        metadata: dict | None = None,
    ) -> BatchIngestionResult:
        """Ingest documents from URLs.

        Note: URLs must be publicly accessible.
        Currently downloads and uploads - future versions may support direct URL import.

        Args:
            urls: List of document URLs
            metadata: Common metadata

        Returns:
            BatchIngestionResult
        """
        import tempfile
        import httpx

        batch_result = BatchIngestionResult(
            store_name=self._store.store_name if self._store else None
        )

        async with httpx.AsyncClient() as client:
            for url in urls:
                try:
                    # Download file
                    response = await client.get(url, follow_redirects=True)
                    response.raise_for_status()

                    # Determine filename and extension
                    content_type = response.headers.get("content-type", "")
                    ext = mimetypes.guess_extension(content_type.split(";")[0]) or ".bin"

                    # Save to temp file and upload
                    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                        f.write(response.content)
                        temp_path = f.name

                    try:
                        url_metadata = {**(metadata or {}), "source_url": url}
                        result = await self.ingest_file(temp_path, url_metadata)
                        result.file_path = url
                        batch_result.add_result(result)
                    finally:
                        Path(temp_path).unlink()

                except Exception as e:
                    logger.error("url_ingestion_failed", url=url, error=str(e))
                    batch_result.add_result(IngestionResult(
                        file_path=url,
                        success=False,
                        error=str(e),
                    ))

        return batch_result

    def get_stats(self) -> dict:
        """Get ingestion statistics.

        Returns:
            Dictionary with store statistics
        """
        if not self._store:
            return {"error": "Store not initialized"}

        files = self._store.list_files()
        return {
            "store_name": self._store.store_name,
            "file_count": len(files),
            "files": files,
        }

    def cleanup(self, force: bool = False) -> bool:
        """Delete the file search store.

        Args:
            force: Force delete even if files exist

        Returns:
            True if deleted successfully
        """
        if not self._store:
            return True
        return self._store.delete(force=force)
