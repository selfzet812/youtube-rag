"""Custom exceptions for YouTube RAG Assistant."""

from typing import Optional


class YouTubeRAGException(Exception):
    """Base exception for all application errors."""
    
    def __init__(
        self,
        message: str,
        details: Optional[dict] = None,
        original_error: Optional[Exception] = None
    ):
        self.message = message
        self.details = details or {}
        self.original_error = original_error
        super().__init__(self.message)
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class ConfigurationError(YouTubeRAGException):
    """Raised when application configuration is invalid."""
    pass


class VideoProcessingError(YouTubeRAGException):
    """Raised when video processing fails."""
    pass


class TranscriptError(YouTubeRAGException):
    """Raised when transcript fetching fails."""
    pass


class VectorStoreError(YouTubeRAGException):
    """Raised when vector store operations fail."""
    pass


class RateLimitError(YouTubeRAGException):
    """Raised when rate limit is exceeded."""
    pass


class ValidationError(YouTubeRAGException):
    """Raised when input validation fails."""
    pass
