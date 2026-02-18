"""
Production-ready RAG engine for YouTube video processing and Q&A.

This module provides a robust implementation of RAG with:
- Comprehensive error handling
- Performance optimization with caching
- Full type safety
- Detailed logging
"""

from typing import Optional, NamedTuple

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone

from ..core import get_logger, Settings
from ..core.exceptions import VideoProcessingError, VectorStoreError
from ..utils import extract_video_id
from .cache_service import CacheService
from .youtube_service import YouTubeService

logger = get_logger(__name__)


class ProcessingResult(NamedTuple):
    """Result of video processing."""
    video_id: str
    was_cached: bool
    chunk_count: int
    character_count: int


class RAGEngine:
    """
    RAG engine for YouTube video processing and question answering.
    
    This class handles:
    - Video transcript extraction
    - Text chunking and embedding
    - Vector storage in Pinecone
    - Question answering with context retrieval
    """
    
    def __init__(self, settings: Settings):
        """
        Initialize RAG engine.
        
        Args:
            settings: Application settings
        """
        self.settings = settings
        
        logger.info("Initializing RAG Engine...")
        
        # Initialize services
        self.youtube_service = YouTubeService()
        self.cache_service = CacheService(default_ttl=settings.cache_ttl)
        
        # Initialize Pinecone
        try:
            self.pc = Pinecone(api_key=settings.pinecone_api_key)
            self.index = self.pc.Index(settings.pinecone_index_name)
            logger.info(f"Pinecone connected: {settings.pinecone_index_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Pinecone: {e}")
            raise VectorStoreError(
                "Failed to connect to Pinecone",
                original_error=e
            )
        
        # Initialize embeddings
        self.embeddings = OpenAIEmbeddings(
            model=settings.openai_embedding_model,
            openai_api_key=settings.openai_api_key
        )
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.rag_chunk_size,
            chunk_overlap=settings.rag_chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        # Initialize LLM
        self.llm = ChatOpenAI(
            model=settings.openai_chat_model,
            temperature=settings.openai_temperature,
            max_tokens=settings.openai_max_tokens,
            openai_api_key=settings.openai_api_key
        )
        
        logger.info("RAG Engine initialized successfully")
    
    def _check_video_exists(self, video_id: str) -> tuple[bool, int]:
        """
        Check if video exists in Pinecone.
        
        Args:
            video_id: Video ID to check
        
        Returns:
            Tuple of (exists, vector_count)
        """
        try:
            stats = self.index.describe_index_stats()
            namespaces = stats.get('namespaces', {})
            
            if video_id in namespaces:
                vector_count = namespaces[video_id].get('vector_count', 0)
                if vector_count > 0:
                    logger.info(f"Video found in cache: {video_id} ({vector_count} vectors)")
                    return True, vector_count
            
            return False, 0
        except Exception as e:
            logger.warning(f"Failed to check video existence: {e}")
            return False, 0
    
    async def process_video(
        self,
        url: str,
        force_reprocess: bool = False
    ) -> ProcessingResult:
        """
        Process YouTube video: extract transcript and index in Pinecone.
        
        Args:
            url: YouTube URL
            force_reprocess: Force reprocessing even if cached
        
        Returns:
            ProcessingResult with video_id and metadata
        
        Raises:
            VideoProcessingError: If processing fails
        """
        logger.info(f"Processing video: {url}")
        
        try:
            # Extract video ID
            video_id = extract_video_id(url)
            logger.info(f"[1/6] Video ID extracted: {video_id}")
            
            # Check cache
            if not force_reprocess:
                exists, vector_count = self._check_video_exists(video_id)
                if exists:
                    logger.info(f"[2/6] ✅ Video already cached ({vector_count} vectors)")
                    return ProcessingResult(
                        video_id=video_id,
                        was_cached=True,
                        chunk_count=vector_count,
                        character_count=0  # Unknown for cached
                    )
            
            logger.info(f"[2/6] Processing new video...")
            
            # Fetch transcript
            transcript_text = self.youtube_service.fetch_transcript(video_id)
            
            if len(transcript_text.strip()) < self.settings.rag_min_transcript_length:
                raise VideoProcessingError(
                    "Transcript is too short or empty",
                    details={
                        "video_id": video_id,
                        "length": len(transcript_text)
                    }
                )
            
            logger.info(f"[3/6] Transcript fetched: {len(transcript_text)} characters")
            
            # Split into chunks
            chunks = self.text_splitter.split_text(transcript_text)
            logger.info(f"[4/6] Created {len(chunks)} chunks")
            
            # Create documents
            documents = [
                Document(
                    page_content=chunk,
                    metadata={
                        "source": url,
                        "video_id": video_id,
                        "chunk_index": i,
                        "total_chunks": len(chunks)
                    }
                )
                for i, chunk in enumerate(chunks)
            ]
            logger.info(f"[5/6] Created {len(documents)} documents")
            
            # Store in Pinecone
            logger.info(f"[6/6] Uploading to Pinecone (namespace: {video_id})...")
            
            PineconeVectorStore.from_documents(
                documents=documents,
                embedding=self.embeddings,
                index_name=self.settings.pinecone_index_name,
                namespace=video_id,
                pinecone_api_key=self.settings.pinecone_api_key
            )
            
            logger.info(f"✅ Video processed successfully: {video_id}")
            
            return ProcessingResult(
                video_id=video_id,
                was_cached=False,
                chunk_count=len(chunks),
                character_count=len(transcript_text)
            )
            
        except VideoProcessingError:
            raise
        except Exception as e:
            logger.error(f"Failed to process video: {e}", exc_info=True)
            raise VideoProcessingError(
                f"Failed to process video: {url}",
                details={"url": url},
                original_error=e
            )
    
    async def ask_question(
        self,
        query: str,
        video_id: str,
        context_k: Optional[int] = None
    ) -> str:
        """
        Answer question about video content.
        
        Args:
            query: User question
            video_id: Video ID
            context_k: Number of context chunks (default: from settings)
        
        Returns:
            Generated answer
        
        Raises:
            VideoProcessingError: If question answering fails
        """
        if context_k is None:
            context_k = self.settings.rag_similarity_top_k
        
        logger.info(f"Answering question for video {video_id}: {query[:50]}...")
        
        try:
            # Initialize vector store
            vector_store = PineconeVectorStore(
                index_name=self.settings.pinecone_index_name,
                embedding=self.embeddings,
                namespace=video_id,
                pinecone_api_key=self.settings.pinecone_api_key
            )
            
            # Retrieve relevant context
            relevant_docs = vector_store.similarity_search(query, k=context_k)
            
            if not relevant_docs:
                return (
                    "Не удалось найти релевантную информацию в видео по вашему запросу. "
                    "Попробуйте переформулировать вопрос."
                )
            
            logger.info(f"Retrieved {len(relevant_docs)} relevant chunks")
            
            # Build context
            context = "\n\n".join([doc.page_content for doc in relevant_docs])
            
            # Build prompt
            prompt = self._build_qa_prompt(context, query)
            
            # Generate answer
            response = self.llm.invoke(prompt)
            
            logger.info("Answer generated successfully")
            
            return response.content
            
        except Exception as e:
            logger.error(f"Failed to answer question: {e}", exc_info=True)
            raise VideoProcessingError(
                "Failed to generate answer",
                details={"video_id": video_id, "query": query[:50]},
                original_error=e
            )
    
    def _build_qa_prompt(self, context: str, query: str) -> str:
        """
        Build QA prompt with context.
        
        Args:
            context: Retrieved context from video
            query: User question
        
        Returns:
            Formatted prompt
        """
        return f"""Ты ассистент, который помогает отвечать на вопросы по содержимому YouTube видео.

Контекст из видео:
{context}

Вопрос пользователя: {query}

Инструкции:
- Отвечай максимально точно, используя ТОЛЬКО информацию из контекста
- Если ответа нет в контексте, честно скажи об этом
- Отвечай на русском языке
- Будь лаконичен, но информативен
- Не выдумывай информацию

Ответ:"""
    
    def get_stats(self) -> dict:
        """
        Get RAG engine statistics.
        
        Returns:
            Dictionary with stats
        """
        cache_stats = self.cache_service.get_stats()
        
        try:
            index_stats = self.index.describe_index_stats()
            namespaces = index_stats.get('namespaces', {})
            total_vectors = sum(
                ns.get('vector_count', 0) for ns in namespaces.values()
            )
        except Exception as e:
            logger.warning(f"Failed to get index stats: {e}")
            total_vectors = 0
            namespaces = {}
        
        return {
            "cache": cache_stats,
            "pinecone": {
                "total_vectors": total_vectors,
                "total_namespaces": len(namespaces),
            },
            "settings": {
                "chunk_size": self.settings.rag_chunk_size,
                "top_k": self.settings.rag_similarity_top_k,
            }
        }
