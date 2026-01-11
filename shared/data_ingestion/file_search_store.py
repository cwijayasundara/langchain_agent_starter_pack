"""Gemini File Search Store management.

This module provides a wrapper around the Gemini File Search API for
creating and managing file search stores used in RAG applications.

Reference: https://ai.google.dev/gemini-api/docs/file-search
"""

import os
from dataclasses import dataclass, field
from typing import Any
from pathlib import Path

from google import genai
from google.genai import types

import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ChunkingConfig:
    """Configuration for document chunking.

    Attributes:
        max_tokens_per_chunk: Maximum tokens per chunk (default: 200)
        max_overlap_tokens: Token overlap between chunks (default: 20)
        use_whitespace: Use whitespace-based chunking (default: True)
    """

    max_tokens_per_chunk: int = 200
    max_overlap_tokens: int = 20
    use_whitespace: bool = True

    def to_api_config(self) -> dict:
        """Convert to API configuration format."""
        if self.use_whitespace:
            return {
                "chunking_config": {
                    "white_space_config": {
                        "max_tokens_per_chunk": self.max_tokens_per_chunk,
                        "max_overlap_tokens": self.max_overlap_tokens,
                    }
                }
            }
        return {}


@dataclass
class FileMetadata:
    """Custom metadata for a file.

    Attributes:
        key: Metadata key
        value: String or numeric value
    """

    key: str
    value: str | int | float

    def to_api_format(self) -> dict:
        """Convert to API format."""
        if isinstance(self.value, (int, float)):
            return {"key": self.key, "numeric_value": self.value}
        return {"key": self.key, "string_value": str(self.value)}


@dataclass
class FileSearchConfig:
    """Configuration for file search store.

    Attributes:
        display_name: Human-readable name for the store
        api_key: Gemini API key (uses GEMINI_API_KEY env var if not provided)
        chunking: Chunking configuration
    """

    display_name: str
    api_key: str | None = None
    chunking: ChunkingConfig = field(default_factory=ChunkingConfig)

    def __post_init__(self):
        if not self.api_key:
            self.api_key = os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("Gemini API key required. Set GEMINI_API_KEY or pass api_key.")


class FileSearchStore:
    """Manages a Gemini File Search Store for RAG.

    This class provides methods to create, manage, and query file search stores
    using the Gemini File Search API.

    Example:
        # Create a store
        store = FileSearchStore.create(
            config=FileSearchConfig(display_name="my-knowledge-base")
        )

        # Upload documents
        await store.upload_file("document.pdf")
        await store.upload_directory("./docs", pattern="*.md")

        # Use with Gemini for RAG
        response = await store.query("What is the main topic?")

        # Clean up
        store.delete()
    """

    def __init__(self, store_name: str, client: genai.Client):
        """Initialize with existing store.

        Args:
            store_name: Full store name (e.g., "fileSearchStores/abc123")
            client: Gemini client instance
        """
        self.store_name = store_name
        self.client = client
        self._files: list[str] = []

    @classmethod
    def create(cls, config: FileSearchConfig) -> "FileSearchStore":
        """Create a new file search store.

        Args:
            config: Store configuration

        Returns:
            FileSearchStore instance
        """
        client = genai.Client(api_key=config.api_key)

        store = client.file_search_stores.create(
            config={"display_name": config.display_name}
        )

        logger.info(
            "file_search_store_created",
            store_name=store.name,
            display_name=config.display_name,
        )

        return cls(store_name=store.name, client=client)

    @classmethod
    def get(cls, store_name: str, api_key: str | None = None) -> "FileSearchStore":
        """Get an existing file search store.

        Args:
            store_name: Store name or ID
            api_key: Gemini API key

        Returns:
            FileSearchStore instance
        """
        api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Gemini API key required")

        client = genai.Client(api_key=api_key)

        # Normalize store name
        if not store_name.startswith("fileSearchStores/"):
            store_name = f"fileSearchStores/{store_name}"

        # Verify store exists
        store = client.file_search_stores.get(name=store_name)

        logger.info("file_search_store_retrieved", store_name=store.name)

        return cls(store_name=store.name, client=client)

    @classmethod
    def list_stores(cls, api_key: str | None = None) -> list[dict]:
        """List all file search stores.

        Args:
            api_key: Gemini API key

        Returns:
            List of store info dictionaries
        """
        api_key = api_key or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Gemini API key required")

        client = genai.Client(api_key=api_key)

        stores = []
        for store in client.file_search_stores.list():
            stores.append({
                "name": store.name,
                "display_name": getattr(store, "display_name", None),
                "create_time": getattr(store, "create_time", None),
            })

        return stores

    def upload_file(
        self,
        file_path: str | Path,
        display_name: str | None = None,
        metadata: list[FileMetadata] | None = None,
        chunking: ChunkingConfig | None = None,
    ) -> str:
        """Upload and index a file.

        Args:
            file_path: Path to the file
            display_name: Optional display name
            metadata: Custom metadata for filtering
            chunking: Chunking configuration override

        Returns:
            File name in the store
        """
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        config: dict[str, Any] = {}
        if display_name:
            config["display_name"] = display_name

        if chunking:
            config.update(chunking.to_api_config())

        # Upload directly to store
        operation = self.client.file_search_stores.upload_to_file_search_store(
            file=str(file_path),
            file_search_store_name=self.store_name,
            config=config if config else None,
        )

        # Wait for completion
        result = operation.result()

        logger.info(
            "file_uploaded",
            file_path=str(file_path),
            store_name=self.store_name,
            file_name=result.name if hasattr(result, "name") else "unknown",
        )

        if hasattr(result, "name"):
            self._files.append(result.name)

        # Add metadata if provided
        if metadata and hasattr(result, "name"):
            self._add_file_metadata(result.name, metadata)

        return result.name if hasattr(result, "name") else str(file_path)

    def upload_directory(
        self,
        directory: str | Path,
        pattern: str = "*",
        recursive: bool = True,
        metadata: list[FileMetadata] | None = None,
        chunking: ChunkingConfig | None = None,
    ) -> list[str]:
        """Upload all matching files from a directory.

        Args:
            directory: Directory path
            pattern: Glob pattern (e.g., "*.pdf", "*.md")
            recursive: Search subdirectories
            metadata: Common metadata for all files
            chunking: Chunking configuration

        Returns:
            List of uploaded file names
        """
        directory = Path(directory)

        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        if recursive:
            files = list(directory.rglob(pattern))
        else:
            files = list(directory.glob(pattern))

        uploaded = []
        for file_path in files:
            if file_path.is_file():
                try:
                    name = self.upload_file(
                        file_path=file_path,
                        metadata=metadata,
                        chunking=chunking,
                    )
                    uploaded.append(name)
                except Exception as e:
                    logger.error(
                        "file_upload_failed",
                        file_path=str(file_path),
                        error=str(e),
                    )

        logger.info(
            "directory_uploaded",
            directory=str(directory),
            pattern=pattern,
            files_uploaded=len(uploaded),
        )

        return uploaded

    def import_file(
        self,
        file_name: str,
        metadata: list[FileMetadata] | None = None,
    ) -> str:
        """Import an already-uploaded Gemini file into the store.

        Use this when you've already uploaded a file via client.files.upload().

        Args:
            file_name: Gemini file name (e.g., "files/abc123")
            metadata: Custom metadata

        Returns:
            Imported file name
        """
        custom_metadata = None
        if metadata:
            custom_metadata = [m.to_api_format() for m in metadata]

        operation = self.client.file_search_stores.import_file(
            file_search_store_name=self.store_name,
            file_name=file_name,
            custom_metadata=custom_metadata,
        )

        result = operation.result()

        logger.info(
            "file_imported",
            file_name=file_name,
            store_name=self.store_name,
        )

        if hasattr(result, "name"):
            self._files.append(result.name)

        return result.name if hasattr(result, "name") else file_name

    def _add_file_metadata(
        self,
        file_name: str,
        metadata: list[FileMetadata],
    ) -> None:
        """Add metadata to an indexed file (internal use)."""
        # Note: Metadata is typically set during import
        # This is a placeholder for future API support
        pass

    def query(
        self,
        prompt: str,
        model: str = "gemini-2.5-flash",
        metadata_filter: str | None = None,
    ) -> dict:
        """Query the file search store with a prompt.

        Args:
            prompt: Query prompt
            model: Gemini model to use
            metadata_filter: Filter expression (e.g., "author=John")

        Returns:
            Response with answer and citations
        """
        file_search_config = types.FileSearch(
            file_search_store_names=[self.store_name],
        )

        if metadata_filter:
            file_search_config = types.FileSearch(
                file_search_store_names=[self.store_name],
                metadata_filter=metadata_filter,
            )

        response = self.client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(file_search=file_search_config)],
            ),
        )

        result = {
            "text": response.text if hasattr(response, "text") else "",
            "citations": [],
        }

        # Extract citations from grounding metadata
        if hasattr(response, "candidates") and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, "grounding_metadata"):
                result["grounding_metadata"] = candidate.grounding_metadata

        logger.info(
            "query_completed",
            prompt_preview=prompt[:100],
            model=model,
            has_citations=bool(result.get("citations")),
        )

        return result

    def list_files(self) -> list[dict]:
        """List files in the store.

        Returns:
            List of file info dictionaries
        """
        files = []
        for file in self.client.file_search_stores.list_files(
            file_search_store_name=self.store_name
        ):
            files.append({
                "name": file.name,
                "display_name": getattr(file, "display_name", None),
                "state": getattr(file, "state", None),
            })
        return files

    def delete_file(self, file_name: str) -> bool:
        """Delete a file from the store.

        Args:
            file_name: File name to delete

        Returns:
            True if deleted successfully
        """
        try:
            self.client.file_search_stores.delete_file(
                file_search_store_name=self.store_name,
                file_name=file_name,
            )
            if file_name in self._files:
                self._files.remove(file_name)
            logger.info("file_deleted", file_name=file_name)
            return True
        except Exception as e:
            logger.error("file_delete_failed", file_name=file_name, error=str(e))
            return False

    def delete(self, force: bool = False) -> bool:
        """Delete the file search store.

        Args:
            force: Force delete even if files exist

        Returns:
            True if deleted successfully
        """
        try:
            self.client.file_search_stores.delete(
                name=self.store_name,
                config={"force": force},
            )
            logger.info("store_deleted", store_name=self.store_name)
            return True
        except Exception as e:
            logger.error("store_delete_failed", store_name=self.store_name, error=str(e))
            return False

    @property
    def name(self) -> str:
        """Get the store name."""
        return self.store_name

    @property
    def store_id(self) -> str:
        """Get the store ID (without prefix)."""
        return self.store_name.replace("fileSearchStores/", "")
