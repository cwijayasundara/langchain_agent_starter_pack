"""Multimodal support for LangChain agents.

This module provides utilities for handling multimodal content
(images, audio, video) with LangChain and Gemini models.

Supports:
- Image analysis (all providers)
- Audio transcription and analysis (Gemini 2.0+)
- Video understanding (Gemini 2.0+)
"""

from shared.multimodal.content import (
    MultimodalContent,
    ImageContent,
    AudioContent,
    VideoContent,
    encode_image_base64,
    encode_audio_base64,
    load_image_from_url,
)
from shared.multimodal.messages import (
    create_multimodal_message,
    create_image_message,
    create_audio_message,
    create_video_message,
)
from shared.multimodal.tools import (
    image_analysis_tool,
    audio_transcription_tool,
    video_analysis_tool,
)

__all__ = [
    # Content types
    "MultimodalContent",
    "ImageContent",
    "AudioContent",
    "VideoContent",
    "encode_image_base64",
    "encode_audio_base64",
    "load_image_from_url",
    # Message creation
    "create_multimodal_message",
    "create_image_message",
    "create_audio_message",
    "create_video_message",
    # Tools
    "image_analysis_tool",
    "audio_transcription_tool",
    "video_analysis_tool",
]
