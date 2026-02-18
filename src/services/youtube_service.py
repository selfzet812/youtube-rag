"""YouTube transcript service with retry logic and error handling."""

from typing import Optional
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

from ..core.exceptions import TranscriptError
from ..core.logging import get_logger

logger = get_logger(__name__)


class YouTubeService:
    """Service for fetching YouTube transcripts."""
    
    def __init__(self):
        """Initialize YouTube service."""
        self._api = YouTubeTranscriptApi()
    
    def fetch_transcript(
        self,
        video_id: str,
        languages: Optional[list[str]] = None
    ) -> str:
        """
        Fetch transcript for YouTube video.
        
        Args:
            video_id: YouTube video ID
            languages: Preferred languages (default: ['ru', 'en'])
        
        Returns:
            Concatenated transcript text
        
        Raises:
            TranscriptError: If transcript cannot be fetched
        """
        if languages is None:
            languages = ['ru', 'en']
        
        logger.info(f"Fetching transcript for video {video_id}")
        
        try:
            # Try each language in order
            transcript_data = None
            last_error = None
            
            for lang in languages:
                try:
                    logger.debug(f"Attempting to fetch {lang} transcript")
                    transcript_data = self._api.fetch(video_id, languages=[lang])
                    logger.info(f"Successfully fetched {lang} transcript")
                    break
                except Exception as e:
                    last_error = e
                    logger.debug(f"Failed to fetch {lang} transcript: {e}")
                    continue
            
            # If all languages failed, try without language specification
            if transcript_data is None:
                try:
                    logger.debug("Attempting to fetch any available transcript")
                    transcript_data = self._api.fetch(video_id)
                    logger.info("Successfully fetched transcript (auto-detected language)")
                except Exception as e:
                    last_error = e
            
            if transcript_data is None:
                raise TranscriptError(
                    f"No transcript found for video {video_id}",
                    details={
                        "video_id": video_id,
                        "languages_tried": languages,
                        "last_error": str(last_error) if last_error else None
                    },
                    original_error=last_error
                )
            
            # Extract and concatenate text
            full_text = " ".join([entry.text for entry in transcript_data])
            
            logger.info(
                f"Transcript fetched: {len(transcript_data)} entries, "
                f"{len(full_text)} characters"
            )
            
            return full_text
            
        except TranscriptsDisabled:
            logger.error(f"Transcripts disabled for video {video_id}")
            raise TranscriptError(
                f"Transcripts are disabled for video {video_id}",
                details={"video_id": video_id}
            )
        
        except NoTranscriptFound:
            logger.error(f"No transcript found for video {video_id}")
            raise TranscriptError(
                f"No transcript found for video {video_id}",
                details={"video_id": video_id}
            )
        
        except VideoUnavailable:
            logger.error(f"Video {video_id} is unavailable")
            raise TranscriptError(
                f"Video {video_id} is unavailable",
                details={"video_id": video_id}
            )
        
        except TranscriptError:
            # Re-raise our custom errors
            raise
        
        except Exception as e:
            logger.error(f"Unexpected error fetching transcript: {e}", exc_info=True)
            raise TranscriptError(
                f"Failed to fetch transcript for video {video_id}",
                details={"video_id": video_id},
                original_error=e
            )
    
    def is_transcript_available(self, video_id: str) -> bool:
        """
        Check if transcript is available for video.
        
        Args:
            video_id: YouTube video ID
        
        Returns:
            True if transcript is available
        """
        try:
            transcripts = self._api.list(video_id)
            return transcripts is not None
        except Exception:
            return False
