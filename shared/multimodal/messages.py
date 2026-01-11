"""Multimodal message creation utilities.

This module provides functions for creating LangChain messages
with multimodal content (images, audio, video).
"""

from pathlib import Path

from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from shared.multimodal.content import (
    MultimodalContent,
    ImageContent,
    AudioContent,
    VideoContent,
)


def create_multimodal_message(
    text: str,
    images: list[str | ImageContent] | None = None,
    audio: list[str | AudioContent] | None = None,
    video: list[str | VideoContent] | None = None,
) -> HumanMessage:
    """Create a multimodal HumanMessage.

    Args:
        text: Text content
        images: List of image URLs, paths, or ImageContent objects
        audio: List of audio paths or AudioContent objects
        video: List of video URIs or VideoContent objects

    Returns:
        HumanMessage with multimodal content

    Example:
        # With image URL
        msg = create_multimodal_message(
            "What's in this image?",
            images=["https://example.com/image.jpg"],
        )

        # With local files
        msg = create_multimodal_message(
            "Describe these",
            images=["photo1.png", "photo2.jpg"],
        )

        # With audio (Gemini)
        msg = create_multimodal_message(
            "Transcribe this audio",
            audio=["recording.wav"],
        )

        # With video (Gemini)
        msg = create_multimodal_message(
            "What happens in this video?",
            video=["gs://bucket/video.mp4"],
        )
    """
    content = MultimodalContent(text=text)

    if images:
        for img in images:
            content.add_image(img)

    if audio:
        for aud in audio:
            content.add_audio(aud)

    if video:
        for vid in video:
            content.add_video(vid)

    return HumanMessage(content=content.to_langchain_content())


def create_image_message(
    text: str,
    image: str | Path | ImageContent,
    detail: str = "auto",
) -> HumanMessage:
    """Create a message with a single image.

    Args:
        text: Text prompt
        image: Image URL, path, or ImageContent
        detail: Vision detail level (low, high, auto)

    Returns:
        HumanMessage with image

    Example:
        msg = create_image_message(
            "What objects are in this image?",
            "https://example.com/photo.jpg",
        )

        # Use with any vision model
        response = llm.invoke([msg])
    """
    if isinstance(image, ImageContent):
        img_content = image
    elif isinstance(image, str) and image.startswith(("http://", "https://")):
        img_content = ImageContent.from_url(image, detail=detail)
    else:
        img_content = ImageContent.from_file(image, detail=detail)

    return HumanMessage(content=[
        {"type": "text", "text": text},
        img_content.to_langchain_format(),
    ])


def create_audio_message(
    text: str,
    audio: str | Path | AudioContent,
) -> HumanMessage:
    """Create a message with audio content.

    Note: Audio is primarily supported by Gemini 2.0+ models.

    Args:
        text: Text prompt
        audio: Audio path or AudioContent

    Returns:
        HumanMessage with audio

    Example:
        msg = create_audio_message(
            "Transcribe this recording and summarize the main points",
            "meeting_recording.wav",
        )

        # Use with Gemini
        llm = get_llm(model="gemini-2.0-flash")
        response = llm.invoke([msg])
    """
    if isinstance(audio, AudioContent):
        audio_content = audio
    else:
        audio_content = AudioContent.from_file(audio)

    return HumanMessage(content=[
        {"type": "text", "text": text},
        audio_content.to_langchain_format(),
    ])


def create_video_message(
    text: str,
    video: str | VideoContent,
) -> HumanMessage:
    """Create a message with video content.

    Note: Video is primarily supported by Gemini 2.0+ models.

    Args:
        text: Text prompt
        video: Video URI (GCS recommended) or VideoContent

    Returns:
        HumanMessage with video

    Example:
        # With GCS URI (recommended for large videos)
        msg = create_video_message(
            "Describe what happens in this video",
            "gs://my-bucket/videos/demo.mp4",
        )

        # With local file (warning: size limits)
        msg = create_video_message(
            "What is the main topic?",
            "short_clip.mp4",
        )

        # Use with Gemini
        llm = get_llm(model="gemini-2.0-flash")
        response = llm.invoke([msg])
    """
    if isinstance(video, VideoContent):
        video_content = video
    elif isinstance(video, str) and video.startswith("gs://"):
        video_content = VideoContent.from_gcs(video)
    else:
        video_content = VideoContent.from_file(video)

    return HumanMessage(content=[
        {"type": "text", "text": text},
        video_content.to_langchain_format(),
    ])


def create_comparison_message(
    text: str,
    images: list[str | ImageContent],
) -> HumanMessage:
    """Create a message for comparing multiple images.

    Args:
        text: Comparison prompt
        images: List of images to compare

    Returns:
        HumanMessage with multiple images

    Example:
        msg = create_comparison_message(
            "Compare these two product designs and list the differences",
            ["design_v1.png", "design_v2.png"],
        )
    """
    return create_multimodal_message(text, images=images)


def create_document_analysis_message(
    text: str,
    document_images: list[str | ImageContent],
) -> HumanMessage:
    """Create a message for analyzing document images.

    Useful for OCR, form analysis, or document understanding.

    Args:
        text: Analysis prompt
        document_images: Document page images

    Returns:
        HumanMessage with document images

    Example:
        # Analyze a multi-page document
        pages = ["page1.png", "page2.png", "page3.png"]
        msg = create_document_analysis_message(
            "Extract all the key information from this contract, including dates, parties, and obligations",
            pages,
        )
    """
    return create_multimodal_message(
        text,
        images=[
            ImageContent.from_file(img, detail="high") if not isinstance(img, ImageContent) else img
            for img in document_images
        ],
    )
