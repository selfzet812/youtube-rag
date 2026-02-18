"""Application configuration with Pydantic validation."""

import os
from functools import lru_cache
from typing import Literal, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .exceptions import ConfigurationError


class Settings(BaseSettings):
    """Application settings with validation."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Environment
    environment: Literal["development", "production", "testing"] = Field(
        default="development",
        description="Application environment"
    )
    debug: bool = Field(default=False, description="Debug mode")
    
    # Telegram
    telegram_bot_token: str = Field(..., description="Telegram bot token")
    telegram_max_message_length: int = Field(default=4096)
    telegram_processing_timeout: int = Field(default=300)
    
    # OpenAI
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_embedding_model: str = Field(default="text-embedding-3-small")
    openai_chat_model: str = Field(default="gpt-4o-mini")
    openai_temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    openai_max_tokens: Optional[int] = Field(default=None)
    
    # Pinecone
    pinecone_api_key: str = Field(..., description="Pinecone API key")
    pinecone_index_name: str = Field(..., description="Pinecone index name")
    pinecone_dimension: int = Field(default=1536)
    pinecone_metric: Literal["cosine", "euclidean", "dotproduct"] = "cosine"
    
    # RAG Configuration
    rag_chunk_size: int = Field(default=1000, gt=0)
    rag_chunk_overlap: int = Field(default=200, ge=0)
    rag_similarity_top_k: int = Field(default=4, gt=0, le=10)
    rag_min_transcript_length: int = Field(default=50, gt=0)
    
    # LangSmith (optional)
    langchain_tracing_v2: bool = Field(default=False)
    langchain_endpoint: str = Field(default="https://api.smith.langchain.com")
    langchain_api_key: Optional[str] = None
    langchain_project: str = Field(default="youtube-rag-assistant")
    
    # Rate Limiting
    rate_limit_per_user: int = Field(default=10, description="Requests per minute")
    rate_limit_window: int = Field(default=60, description="Window in seconds")
    
    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # Cache
    cache_ttl: int = Field(default=3600, description="Cache TTL in seconds")
    enable_cache: bool = Field(default=True)
    
    @field_validator("telegram_bot_token", "openai_api_key", "pinecone_api_key")
    @classmethod
    def validate_api_keys(cls, v: str, info) -> str:
        """Validate that API keys are not empty or placeholder."""
        if not v or v.startswith("your_"):
            field_name = info.field_name
            raise ConfigurationError(
                f"{field_name} is required and must be a valid API key"
            )
        return v
    
    @field_validator("rag_chunk_overlap")
    @classmethod
    def validate_chunk_overlap(cls, v: int, info) -> int:
        """Ensure chunk overlap is less than chunk size."""
        data = info.data
        if "rag_chunk_size" in data and v >= data["rag_chunk_size"]:
            raise ConfigurationError(
                "rag_chunk_overlap must be less than rag_chunk_size"
            )
        return v
    
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.environment == "production"
    
    def is_development(self) -> bool:
        """Check if running in development."""
        return self.environment == "development"
    
    def is_testing(self) -> bool:
        """Check if running in testing."""
        return self.environment == "testing"
    
    def enable_langsmith(self) -> bool:
        """Check if LangSmith tracing is enabled."""
        return self.langchain_tracing_v2 and self.langchain_api_key is not None


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    try:
        return Settings()
    except Exception as e:
        raise ConfigurationError(
            f"Failed to load configuration: {str(e)}",
            original_error=e
        )


# Export singleton instance
settings = get_settings()
