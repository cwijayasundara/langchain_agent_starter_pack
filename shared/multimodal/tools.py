"""Multimodal tools for LangChain agents.

This module provides tools for processing multimodal content
(images, audio, video) within LangChain agents.
"""

from typing import Annotated
from pathlib import Path

from langchain_core.tools import tool
from langchain_core.messages import HumanMessage

import structlog

from shared.multimodal.content import ImageContent, AudioContent, VideoContent
from shared.multimodal.messages import (
    create_image_message,
    create_audio_message,
    create_video_message,
)

logger = structlog.get_logger(__name__)


def _get_vision_llm():
    """Get a vision-capable LLM."""
    from langchain.chat_models import init_chat_model

    # Default to Gemini for multimodal
    return init_chat_model(
        model="gemini-2.0-flash",
        model_provider="google_vertexai",
    )


def _get_multimodal_llm():
    """Get a multimodal LLM (Gemini for audio/video support)."""
    from langchain.chat_models import init_chat_model

    return init_chat_model(
        model="gemini-2.0-flash",
        model_provider="google_vertexai",
    )


@tool
async def image_analysis_tool(
    image_source: Annotated[str, "Image URL or local file path"],
    prompt: Annotated[str, "Analysis prompt describing what to look for"] = "Describe this image in detail",
) -> str:
    """Analyze an image and return a description.

    Use this tool to:
    - Describe image contents
    - Identify objects, people, or text
    - Answer questions about images
    - Compare visual elements

    Args:
        image_source: URL or path to the image
        prompt: What to analyze in the image

    Returns:
        Detailed analysis of the image

    Example:
        result = await image_analysis_tool(
            "https://example.com/chart.png",
            "What trends does this chart show?"
        )
    """
    try:
        llm = _get_vision_llm()

        # Create image content
        if image_source.startswith(("http://", "https://")):
            image = ImageContent.from_url(image_source)
        else:
            image = ImageContent.from_file(image_source)

        message = create_image_message(prompt, image)
        response = await llm.ainvoke([message])

        logger.info(
            "image_analyzed",
            source=image_source[:100],
            prompt_preview=prompt[:50],
        )

        return response.content

    except Exception as e:
        logger.error("image_analysis_failed", source=image_source, error=str(e))
        return f"Error analyzing image: {e}"


@tool
async def audio_transcription_tool(
    audio_path: Annotated[str, "Path to the audio file"],
    task: Annotated[str, "Task: 'transcribe', 'summarize', or 'analyze'"] = "transcribe",
    language: Annotated[str | None, "Audio language hint"] = None,
) -> str:
    """Transcribe or analyze audio content.

    Use this tool to:
    - Transcribe speech to text
    - Summarize audio content
    - Analyze audio for key points
    - Extract information from recordings

    Note: Best supported by Gemini 2.0+ models.

    Args:
        audio_path: Path to audio file (WAV, MP3, etc.)
        task: What to do with the audio
        language: Optional language hint

    Returns:
        Transcription, summary, or analysis

    Example:
        result = await audio_transcription_tool(
            "meeting.wav",
            task="summarize"
        )
    """
    try:
        llm = _get_multimodal_llm()

        prompts = {
            "transcribe": "Transcribe this audio accurately, including speaker identification if possible.",
            "summarize": "Listen to this audio and provide a concise summary of the main points.",
            "analyze": "Analyze this audio content. Identify key topics, sentiment, and any notable information.",
        }

        prompt = prompts.get(task, prompts["transcribe"])
        if language:
            prompt += f" The audio is in {language}."

        audio = AudioContent.from_file(audio_path)
        message = create_audio_message(prompt, audio)
        response = await llm.ainvoke([message])

        logger.info(
            "audio_processed",
            path=audio_path,
            task=task,
        )

        return response.content

    except Exception as e:
        logger.error("audio_processing_failed", path=audio_path, error=str(e))
        return f"Error processing audio: {e}"


@tool
async def video_analysis_tool(
    video_source: Annotated[str, "Video source (GCS URI gs://... or local path)"],
    prompt: Annotated[str, "Analysis prompt"] = "Describe what happens in this video",
    extract_frames: Annotated[bool, "Whether to extract key frames for analysis"] = False,
) -> str:
    """Analyze video content.

    Use this tool to:
    - Describe video content
    - Identify actions and events
    - Extract information from presentations
    - Analyze video for specific elements

    Note: Best supported by Gemini 2.0+ models.
    For best performance, use GCS URIs (gs://bucket/video.mp4).

    Args:
        video_source: GCS URI or local path to video
        prompt: What to analyze in the video
        extract_frames: Whether to extract key frames (not yet implemented)

    Returns:
        Video analysis

    Example:
        result = await video_analysis_tool(
            "gs://my-bucket/demo.mp4",
            "What are the main steps shown in this tutorial?"
        )
    """
    try:
        llm = _get_multimodal_llm()

        if video_source.startswith("gs://"):
            video = VideoContent.from_gcs(video_source)
        else:
            video = VideoContent.from_file(video_source)

        message = create_video_message(prompt, video)
        response = await llm.ainvoke([message])

        logger.info(
            "video_analyzed",
            source=video_source[:100],
            prompt_preview=prompt[:50],
        )

        return response.content

    except Exception as e:
        logger.error("video_analysis_failed", source=video_source, error=str(e))
        return f"Error analyzing video: {e}"


@tool
async def compare_images_tool(
    image1: Annotated[str, "First image URL or path"],
    image2: Annotated[str, "Second image URL or path"],
    comparison_type: Annotated[str, "Type of comparison: 'differences', 'similarities', or 'both'"] = "both",
) -> str:
    """Compare two images and describe differences or similarities.

    Use this tool to:
    - Find differences between images
    - Identify common elements
    - Compare before/after states
    - Analyze design variations

    Args:
        image1: First image
        image2: Second image
        comparison_type: What to compare

    Returns:
        Comparison analysis

    Example:
        result = await compare_images_tool(
            "design_v1.png",
            "design_v2.png",
            comparison_type="differences"
        )
    """
    try:
        llm = _get_vision_llm()

        prompts = {
            "differences": "Compare these two images and list all the differences you can find.",
            "similarities": "Compare these two images and describe what they have in common.",
            "both": "Compare these two images. First list the differences, then describe the similarities.",
        }

        prompt = prompts.get(comparison_type, prompts["both"])

        # Create images
        images = []
        for src in [image1, image2]:
            if src.startswith(("http://", "https://")):
                images.append(ImageContent.from_url(src))
            else:
                images.append(ImageContent.from_file(src))

        # Build message content
        content = [
            {"type": "text", "text": prompt},
            images[0].to_langchain_format(),
            images[1].to_langchain_format(),
        ]

        message = HumanMessage(content=content)
        response = await llm.ainvoke([message])

        logger.info(
            "images_compared",
            comparison_type=comparison_type,
        )

        return response.content

    except Exception as e:
        logger.error("image_comparison_failed", error=str(e))
        return f"Error comparing images: {e}"


@tool
async def extract_text_from_image_tool(
    image_source: Annotated[str, "Image URL or path"],
    format_output: Annotated[bool, "Format the extracted text nicely"] = True,
) -> str:
    """Extract text from an image using OCR.

    Use this tool to:
    - Extract text from photos of documents
    - Read text from screenshots
    - Digitize printed content
    - Extract information from forms

    Args:
        image_source: Image URL or path
        format_output: Whether to format the text

    Returns:
        Extracted text

    Example:
        result = await extract_text_from_image_tool("document.jpg")
    """
    try:
        llm = _get_vision_llm()

        if format_output:
            prompt = """Extract all text from this image.
            Format the text with proper paragraphs and structure.
            If there are tables, format them clearly.
            If there are forms, identify the fields and their values."""
        else:
            prompt = "Extract all text from this image exactly as it appears."

        if image_source.startswith(("http://", "https://")):
            image = ImageContent.from_url(image_source, detail="high")
        else:
            image = ImageContent.from_file(image_source, detail="high")

        message = create_image_message(prompt, image)
        response = await llm.ainvoke([message])

        logger.info(
            "text_extracted",
            source=image_source[:100],
        )

        return response.content

    except Exception as e:
        logger.error("text_extraction_failed", source=image_source, error=str(e))
        return f"Error extracting text: {e}"


# List of all multimodal tools for easy import
MULTIMODAL_TOOLS = [
    image_analysis_tool,
    audio_transcription_tool,
    video_analysis_tool,
    compare_images_tool,
    extract_text_from_image_tool,
]
