"""Text formatting utilities."""

import re
from typing import Optional


def format_timestamp(seconds: float) -> str:
    """
    Format timestamp in HH:MM:SS or MM:SS format.
    
    Args:
        seconds: Time in seconds
    
    Returns:
        Formatted timestamp string
    """
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable format.
    
    Args:
        seconds: Duration in seconds
    
    Returns:
        Human-readable duration string
    """
    if seconds < 60:
        return f"{int(seconds)} сек"
    elif seconds < 3600:
        minutes = int(seconds // 60)
        return f"{minutes} мин"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        if minutes > 0:
            return f"{hours} ч {minutes} мин"
        return f"{hours} ч"


def truncate_text(
    text: str,
    max_length: int = 100,
    suffix: str = "..."
) -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to append
    
    Returns:
        Truncated text
    """
    if not text:
        return ""
    
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def sanitize_telegram_text(text: str) -> str:
    """
    Sanitize text for Telegram HTML/Markdown.
    
    Args:
        text: Text to sanitize
    
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Escape HTML special characters
    replacements = {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
    }
    
    for old, new in replacements.items():
        text = text.replace(old, new)
    
    return text


def format_video_url(video_id: str, timestamp: Optional[float] = None) -> str:
    """
    Format YouTube video URL.
    
    Args:
        video_id: YouTube video ID
        timestamp: Optional timestamp in seconds
    
    Returns:
        Formatted YouTube URL
    """
    url = f"https://www.youtube.com/watch?v={video_id}"
    
    if timestamp is not None and timestamp > 0:
        url += f"&t={int(timestamp)}s"
    
    return url


def format_size(bytes_size: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        bytes_size: Size in bytes
    
    Returns:
        Human-readable size string
    """
    for unit in ["B", "KB", "MB", "GB"]:
        if bytes_size < 1024.0:
            return f"{bytes_size:.1f} {unit}"
        bytes_size /= 1024.0
    
    return f"{bytes_size:.1f} TB"


def extract_keywords(text: str, max_keywords: int = 10) -> list[str]:
    """
    Extract keywords from text (simple implementation).
    
    Args:
        text: Text to extract keywords from
        max_keywords: Maximum number of keywords
    
    Returns:
        List of keywords
    """
    if not text:
        return []
    
    # Remove special characters and convert to lowercase
    text = re.sub(r"[^\w\s]", " ", text.lower())
    
    # Split into words and filter
    words = text.split()
    
    # Filter stop words (basic Russian/English)
    stop_words = {
        "и", "в", "на", "с", "по", "для", "это", "что", "как", "или",
        "the", "is", "in", "at", "of", "on", "and", "or", "to", "a"
    }
    
    keywords = [w for w in words if len(w) > 3 and w not in stop_words]
    
    # Count occurrences
    keyword_counts = {}
    for word in keywords:
        keyword_counts[word] = keyword_counts.get(word, 0) + 1
    
    # Sort by frequency
    sorted_keywords = sorted(
        keyword_counts.items(),
        key=lambda x: x[1],
        reverse=True
    )
    
    return [word for word, _ in sorted_keywords[:max_keywords]]
