"""Multimodal content handling utilities.

This module provides data classes and utilities for handling
multimodal content (images, audio, video) in LangChain.
"""

import base64
import mimetypes
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
from io import BytesIO

import httpx
import structlog

logger = structlog.get_logger(__name__)

# Supported MIME types by content type
IMAGE_MIME_TYPES = {
    "image/jpeg", "image/png", "image/gif", "image/webp", "image/heic", "image/heif"
}

AUDIO_MIME_TYPES = {
    "audio/wav", "audio/mp3", "audio/mpeg", "audio/aiff", "audio/aac",
    "audio/ogg", "audio/flac", "audio/webm"
}

VIDEO_MIME_TYPES = {
    "video/mp4", "video/mpeg", "video/mov", "video/avi", "video/x-flv",
    "video/mpg", "video/webm", "video/wmv", "video/3gpp"
}


def encode_image_base64(
    source: str | Path | bytes,
    mime_type: str | None = None,
) -> tuple[str, str]:
    """Encode an image to base64.

    Args:
        source: File path, URL, or raw bytes
        mime_type: MIME type (auto-detected if not provided)

    Returns:
        Tuple of (base64_data, mime_type)

    Example:
        data, mime = encode_image_base64("image.png")
        data_url = f"data:{mime};base64,{data}"
    """
    if isinstance(source, bytes):
        data = source
        mime_type = mime_type or "image/jpeg"
    elif isinstance(source, (str, Path)) and Path(source).exists():
        path = Path(source)
        with open(path, "rb") as f:
            data = f.read()
        mime_type = mime_type or mimetypes.guess_type(str(path))[0] or "image/jpeg"
    elif isinstance(source, str) and source.startswith(("http://", "https://")):
        data, mime_type = load_image_from_url(source)
    else:
        raise ValueError(f"Invalid image source: {source}")

    encoded = base64.b64encode(data).decode("utf-8")
    return encoded, mime_type


def encode_audio_base64(
    source: str | Path | bytes,
    mime_type: str | None = None,
) -> tuple[str, str]:
    """Encode audio to base64.

    Args:
        source: File path or raw bytes
        mime_type: MIME type (auto-detected if not provided)

    Returns:
        Tuple of (base64_data, mime_type)
    """
    if isinstance(source, bytes):
        data = source
        mime_type = mime_type or "audio/wav"
    elif isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"Audio file not found: {path}")
        with open(path, "rb") as f:
            data = f.read()
        mime_type = mime_type or mimetypes.guess_type(str(path))[0] or "audio/wav"
    else:
        raise ValueError(f"Invalid audio source: {source}")

    encoded = base64.b64encode(data).decode("utf-8")
    return encoded, mime_type


def load_image_from_url(url: str, timeout: float = 30.0) -> tuple[bytes, str]:
    """Load an image from a URL.

    Args:
        url: Image URL
        timeout: Request timeout

    Returns:
        Tuple of (image_bytes, mime_type)
    """
    with httpx.Client(timeout=timeout) as client:
        response = client.get(url, follow_redirects=True)
        response.raise_for_status()

        mime_type = response.headers.get("content-type", "image/jpeg").split(";")[0]
        return response.content, mime_type


@dataclass
class ImageContent:
    """Image content for multimodal messages.

    Attributes:
        source: Image source (URL, file path, or base64 data)
        mime_type: Image MIME type
        detail: Detail level for vision models (low, high, auto)
    """

    source: str
    mime_type: str = "image/jpeg"
    detail: Literal["low", "high", "auto"] = "auto"

    @classmethod
    def from_file(cls, path: str | Path, detail: str = "auto") -> "ImageContent":
        """Create from a local file.

        Args:
            path: Path to image file
            detail: Vision detail level

        Returns:
            ImageContent instance
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")

        data, mime_type = encode_image_base64(path)
        data_url = f"data:{mime_type};base64,{data}"

        return cls(source=data_url, mime_type=mime_type, detail=detail)

    @classmethod
    def from_url(cls, url: str, detail: str = "auto") -> "ImageContent":
        """Create from a URL.

        Args:
            url: Image URL
            detail: Vision detail level

        Returns:
            ImageContent instance
        """
        # For URLs, we can pass directly (most LLMs support this)
        return cls(source=url, detail=detail)

    @classmethod
    def from_bytes(
        cls,
        data: bytes,
        mime_type: str = "image/jpeg",
        detail: str = "auto",
    ) -> "ImageContent":
        """Create from raw bytes.

        Args:
            data: Image bytes
            mime_type: MIME type
            detail: Vision detail level

        Returns:
            ImageContent instance
        """
        encoded = base64.b64encode(data).decode("utf-8")
        data_url = f"data:{mime_type};base64,{encoded}"
        return cls(source=data_url, mime_type=mime_type, detail=detail)

    def to_langchain_format(self) -> dict:
        """Convert to LangChain message format."""
        return {
            "type": "image_url",
            "image_url": {
                "url": self.source,
                "detail": self.detail,
            },
        }


@dataclass
class AudioContent:
    """Audio content for multimodal messages.

    Note: Audio is primarily supported by Gemini 2.0+ models.

    Attributes:
        source: Audio source (file path or base64 data URL)
        mime_type: Audio MIME type
        duration: Audio duration in seconds (if known)
    """

    source: str
    mime_type: str = "audio/wav"
    duration: float | None = None

    @classmethod
    def from_file(cls, path: str | Path) -> "AudioContent":
        """Create from a local file.

        Args:
            path: Path to audio file

        Returns:
            AudioContent instance
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Audio not found: {path}")

        data, mime_type = encode_audio_base64(path)
        data_url = f"data:{mime_type};base64,{data}"

        return cls(source=data_url, mime_type=mime_type)

    @classmethod
    def from_bytes(
        cls,
        data: bytes,
        mime_type: str = "audio/wav",
    ) -> "AudioContent":
        """Create from raw bytes.

        Args:
            data: Audio bytes
            mime_type: MIME type

        Returns:
            AudioContent instance
        """
        encoded = base64.b64encode(data).decode("utf-8")
        data_url = f"data:{mime_type};base64,{encoded}"
        return cls(source=data_url, mime_type=mime_type)

    def to_langchain_format(self) -> dict:
        """Convert to LangChain/Gemini format.

        Note: Audio format varies by provider. This targets Gemini.
        """
        # For Gemini, audio is passed as inline_data
        if self.source.startswith("data:"):
            # Extract base64 data from data URL
            _, data = self.source.split(",", 1)
            return {
                "type": "media",
                "mime_type": self.mime_type,
                "data": data,
            }
        return {
            "type": "media",
            "file_uri": self.source,
            "mime_type": self.mime_type,
        }


@dataclass
class VideoContent:
    """Video content for multimodal messages.

    Note: Video is primarily supported by Gemini 2.0+ models.

    Attributes:
        source: Video source (file URI or Cloud Storage path)
        mime_type: Video MIME type
        duration: Video duration in seconds (if known)
    """

    source: str
    mime_type: str = "video/mp4"
    duration: float | None = None

    @classmethod
    def from_gcs(cls, gcs_uri: str, mime_type: str = "video/mp4") -> "VideoContent":
        """Create from a Google Cloud Storage URI.

        Args:
            gcs_uri: GCS URI (gs://bucket/path/video.mp4)
            mime_type: Video MIME type

        Returns:
            VideoContent instance
        """
        return cls(source=gcs_uri, mime_type=mime_type)

    @classmethod
    def from_file(cls, path: str | Path) -> "VideoContent":
        """Create from a local file.

        Note: For large videos, prefer uploading to GCS first.

        Args:
            path: Path to video file

        Returns:
            VideoContent instance
        """
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Video not found: {path}")

        mime_type = mimetypes.guess_type(str(path))[0] or "video/mp4"

        # For local files, read and encode (warning: can be large)
        with open(path, "rb") as f:
            data = f.read()

        # Check size - warn if large
        size_mb = len(data) / (1024 * 1024)
        if size_mb > 20:
            logger.warning(
                "large_video_encoded",
                size_mb=size_mb,
                recommendation="Use GCS for large videos",
            )

        encoded = base64.b64encode(data).decode("utf-8")
        data_url = f"data:{mime_type};base64,{encoded}"

        return cls(source=data_url, mime_type=mime_type)

    def to_langchain_format(self) -> dict:
        """Convert to LangChain/Gemini format."""
        if self.source.startswith("gs://"):
            return {
                "type": "media",
                "file_uri": self.source,
                "mime_type": self.mime_type,
            }
        elif self.source.startswith("data:"):
            _, data = self.source.split(",", 1)
            return {
                "type": "media",
                "mime_type": self.mime_type,
                "data": data,
            }
        return {
            "type": "media",
            "file_uri": self.source,
            "mime_type": self.mime_type,
        }


@dataclass
class MultimodalContent:
    """Container for multimodal content.

    Combines text with images, audio, and/or video.

    Attributes:
        text: Text content
        images: List of image content
        audio: List of audio content
        video: List of video content
    """

    text: str = ""
    images: list[ImageContent] = field(default_factory=list)
    audio: list[AudioContent] = field(default_factory=list)
    video: list[VideoContent] = field(default_factory=list)

    def add_image(self, image: ImageContent | str | Path) -> "MultimodalContent":
        """Add an image to the content.

        Args:
            image: ImageContent, URL, or file path

        Returns:
            Self for chaining
        """
        if isinstance(image, ImageContent):
            self.images.append(image)
        elif isinstance(image, str) and image.startswith(("http://", "https://")):
            self.images.append(ImageContent.from_url(image))
        else:
            self.images.append(ImageContent.from_file(image))
        return self

    def add_audio(self, audio: AudioContent | str | Path) -> "MultimodalContent":
        """Add audio to the content.

        Args:
            audio: AudioContent or file path

        Returns:
            Self for chaining
        """
        if isinstance(audio, AudioContent):
            self.audio.append(audio)
        else:
            self.audio.append(AudioContent.from_file(audio))
        return self

    def add_video(self, video: VideoContent | str) -> "MultimodalContent":
        """Add video to the content.

        Args:
            video: VideoContent, GCS URI, or file path

        Returns:
            Self for chaining
        """
        if isinstance(video, VideoContent):
            self.video.append(video)
        elif isinstance(video, str) and video.startswith("gs://"):
            self.video.append(VideoContent.from_gcs(video))
        else:
            self.video.append(VideoContent.from_file(video))
        return self

    def to_langchain_content(self) -> list[dict]:
        """Convert to LangChain message content format.

        Returns:
            List of content parts for a HumanMessage
        """
        parts = []

        # Add text first
        if self.text:
            parts.append({"type": "text", "text": self.text})

        # Add images
        for img in self.images:
            parts.append(img.to_langchain_format())

        # Add audio (Gemini format)
        for aud in self.audio:
            parts.append(aud.to_langchain_format())

        # Add video (Gemini format)
        for vid in self.video:
            parts.append(vid.to_langchain_format())

        return parts
