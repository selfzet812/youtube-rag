"""
YouTube RAG Assistant - AI-powered Telegram bot for YouTube video Q&A.

This package provides a production-ready implementation of a RAG-based
conversational AI system for YouTube content analysis.
"""

__version__ = "1.1.0"
__author__ = "YouTube RAG Assistant Team"
__license__ = "MIT"

from .core.config import Settings
from .core.logging import setup_logging

__all__ = ["Settings", "setup_logging", "__version__"]
