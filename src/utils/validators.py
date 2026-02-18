"""Input validation utilities."""

import re
from typing import Optional
from urllib.parse import urlparse, parse_qs

from ..core.exceptions import ValidationError


class YouTubeURLValidator:
    """Validator for YouTube URLs."""
    
    # YouTube URL patterns
    PATTERNS = [
        r"(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})",
        r"youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})",
    ]
    
    # Valid YouTube video ID pattern
    VIDEO_ID_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{11}$")
    
    @classmethod
    def validate(cls, url: str) -> bool:
        """
        Validate YouTube URL format.
        
        Args:
            url: URL to validate
        
        Returns:
            True if valid YouTube URL
        """
        if not url or not isinstance(url, str):
            return False
        
        # Check if it's a valid URL
        try:
            parsed = urlparse(url.strip())
            if not parsed.scheme or not parsed.netloc:
                return False
        except Exception:
            return False
        
        # Check against patterns
        for pattern in cls.PATTERNS:
            if re.search(pattern, url, re.IGNORECASE):
                return True
        
        return False
    
    @classmethod
    def extract_video_id(cls, url: str) -> Optional[str]:
        """
        Extract video ID from YouTube URL.
        
        Args:
            url: YouTube URL
        
        Returns:
            Video ID or None if not found
        
        Raises:
            ValidationError: If URL is invalid
        """
        if not url or not isinstance(url, str):
            raise ValidationError("URL must be a non-empty string")
        
        url = url.strip()
        
        # Try patterns
        for pattern in cls.PATTERNS:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                video_id = match.group(1)
                # Validate video ID format
                if cls.VIDEO_ID_PATTERN.match(video_id):
                    return video_id
        
        # Try parsing query parameters
        try:
            parsed = urlparse(url)
            if "youtube.com" in parsed.netloc:
                params = parse_qs(parsed.query)
                if "v" in params and params["v"]:
                    video_id = params["v"][0]
                    if cls.VIDEO_ID_PATTERN.match(video_id):
                        return video_id
        except Exception:
            pass
        
        return None
    
    @classmethod
    def is_valid_video_id(cls, video_id: str) -> bool:
        """
        Check if string is a valid YouTube video ID.
        
        Args:
            video_id: Video ID to validate
        
        Returns:
            True if valid video ID format
        """
        if not video_id or not isinstance(video_id, str):
            return False
        return bool(cls.VIDEO_ID_PATTERN.match(video_id))


def validate_youtube_url(url: str) -> str:
    """
    Validate and normalize YouTube URL.
    
    Args:
        url: URL to validate
    
    Returns:
        Normalized URL
    
    Raises:
        ValidationError: If URL is invalid
    """
    if not url or not isinstance(url, str):
        raise ValidationError("URL must be a non-empty string")
    
    url = url.strip()
    
    if not YouTubeURLValidator.validate(url):
        raise ValidationError(
            f"Invalid YouTube URL: {url}",
            details={"url": url}
        )
    
    return url


def extract_video_id(url: str) -> str:
    """
    Extract and validate video ID from URL.
    
    Args:
        url: YouTube URL
    
    Returns:
        Video ID
    
    Raises:
        ValidationError: If video ID cannot be extracted
    """
    video_id = YouTubeURLValidator.extract_video_id(url)
    
    if not video_id:
        raise ValidationError(
            f"Could not extract video ID from URL: {url}",
            details={"url": url}
        )
    
    return video_id


def validate_text_length(text: str, max_length: int, field_name: str = "text") -> str:
    """
    Validate text length.
    
    Args:
        text: Text to validate
        max_length: Maximum allowed length
        field_name: Field name for error message
    
    Returns:
        Validated text
    
    Raises:
        ValidationError: If text is too long
    """
    if not text:
        raise ValidationError(f"{field_name} cannot be empty")
    
    if len(text) > max_length:
        raise ValidationError(
            f"{field_name} is too long (max {max_length} characters)",
            details={"length": len(text), "max_length": max_length}
        )
    
    return text
