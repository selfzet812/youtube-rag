"""
Production-Ready YouTube RAG Engine

Optimized implementation with:
- Full type hints
- Comprehensive error handling
- Performance optimization
- Caching layer
- Detailed logging
"""

import logging
import os
import sys
from typing import Optional, NamedTuple

# Fix Windows UTF-8 encoding for emojis in console
if os.name == 'nt' and hasattr(sys.stdout, 'buffer'):
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

from langchain_core.documents import Document
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pinecone import Pinecone
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound

logger = logging.getLogger(__name__)


class ProcessingResult(NamedTuple):
    """Video processing result."""
    video_id: str
    was_cached: bool
    chunks: int
    chars: int


class YouTubeBrain:
    """
    Production-ready RAG engine for YouTube video Q&A.
    
    Features:
    - Smart caching (checks Pinecone before reprocessing)
    - Comprehensive error handling
    - Detailed progress logging
    - Type-safe operations
    """
    
    def __init__(
        self,
        pinecone_api_key: str,
        pinecone_index_name: str,
        openai_api_key: str,
        embedding_model: str = "text-embedding-3-small",
        chat_model: str = "gpt-4o-mini",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        temperature: float = 0.0
    ):
        """
        Initialize RAG engine with validation.
        
        Args:
            pinecone_api_key: Pinecone API key
            pinecone_index_name: Pinecone index name
            openai_api_key: OpenAI API key
            embedding_model: OpenAI embedding model
            chat_model: OpenAI chat model
            chunk_size: Text chunk size
            chunk_overlap: Chunk overlap size
            temperature: LLM temperature
        
        Raises:
            ValueError: If configuration is invalid
        """
        # Validate inputs
        if not pinecone_api_key or pinecone_api_key.startswith("your_"):
            raise ValueError("Invalid Pinecone API key")
        if not pinecone_index_name:
            raise ValueError("Pinecone index name is required")
        if not openai_api_key or openai_api_key.startswith("sk-proj-your"):
            raise ValueError("Invalid OpenAI API key")
        if chunk_overlap >= chunk_size:
            raise ValueError("Chunk overlap must be less than chunk size")
        
        self.pinecone_api_key = pinecone_api_key
        self.index_name = pinecone_index_name
        
        logger.info("Initializing YouTube RAG Brain...")
        
        # Initialize Pinecone
        try:
            self.pc = Pinecone(api_key=pinecone_api_key)
            self.index = self.pc.Index(pinecone_index_name)
            logger.info(f"✓ Pinecone connected: {pinecone_index_name}")
        except Exception as e:
            logger.error(f"Failed to connect to Pinecone: {e}")
            raise
        
        # Initialize OpenAI components
        try:
            self.embeddings = OpenAIEmbeddings(
                model=embedding_model,
                openai_api_key=openai_api_key
            )
            self.llm = ChatOpenAI(
                model=chat_model,
                temperature=temperature,
                openai_api_key=openai_api_key
            )
            logger.info(f"✓ OpenAI initialized: {embedding_model}, {chat_model}")
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI: {e}")
            raise
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        logger.info(f"✓ Text splitter ready: chunk_size={chunk_size}, overlap={chunk_overlap}")
        
        # Initialize YouTube API
        self.youtube_api = YouTubeTranscriptApi()
        logger.info("✓ YouTube API initialized")
        
        logger.info("✅ RAG Engine fully initialized")
    
    def extract_video_id(self, url: str) -> Optional[str]:
        """
        Extract video ID from YouTube URL.
        
        Args:
            url: YouTube URL
        
        Returns:
            Video ID or None
        """
        import re
        patterns = [
            r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def check_cache(self, video_id: str) -> tuple[bool, int]:
        """
        Check if video exists in Pinecone cache.
        
        Args:
            video_id: Video ID
        
        Returns:
            (exists, vector_count)
        """
        try:
            stats = self.index.describe_index_stats()
            namespaces = stats.get('namespaces', {})
            
            if video_id in namespaces:
                count = namespaces[video_id].get('vector_count', 0)
                return count > 0, count
            
            return False, 0
        except Exception as e:
            logger.warning(f"Cache check failed: {e}")
            return False, 0
    
    def fetch_transcript(self, video_id: str) -> str:
        """
        Fetch transcript with multi-language support.
        
        Args:
            video_id: YouTube video ID
        
        Returns:
            Full transcript text
        
        Raises:
            ValueError: If transcript cannot be fetched
        """
        try:
            # Try Russian first
            try:
                logger.debug("Attempting Russian transcript...")
                data = self.youtube_api.fetch(video_id, languages=['ru'])
                logger.info("✓ Found Russian transcript")
                return " ".join([entry.text for entry in data])
            except:
                pass
            
            # Try English
            try:
                logger.debug("Attempting English transcript...")
                data = self.youtube_api.fetch(video_id, languages=['en'])
                logger.info("✓ Found English transcript")
                return " ".join([entry.text for entry in data])
            except:
                pass
            
            # Try any available
            logger.debug("Attempting any available transcript...")
            data = self.youtube_api.fetch(video_id)
            logger.info("✓ Found transcript (auto-detected)")
            return " ".join([entry.text for entry in data])
            
        except TranscriptsDisabled:
            raise ValueError("Субтитры отключены для этого видео")
        except NoTranscriptFound:
            raise ValueError("Субтитры не найдены для этого видео")
        except Exception as e:
            raise ValueError(f"Ошибка получения субтитров: {str(e)}")
    
    def process_video(
        self,
        url: str,
        skip_cache: bool = False
    ) -> ProcessingResult:
        """
        Process YouTube video with smart caching.
        
        Args:
            url: YouTube URL
            skip_cache: Skip cache check and force reprocess
        
        Returns:
            ProcessingResult with metadata
        
        Raises:
            ValueError: If processing fails
        """
        logger.info(f"📹 Processing: {url}")
        
        # Step 1: Extract video ID
        logger.info("[1/6] Extracting video ID...")
        video_id = self.extract_video_id(url)
        if not video_id:
            raise ValueError("Invalid YouTube URL - cannot extract video ID")
        logger.info(f"[1/6] ✓ Video ID: {video_id}")
        
        # Step 2: Check cache
        if not skip_cache:
            logger.info("[2/6] Checking Pinecone cache...")
            exists, vector_count = self.check_cache(video_id)
            if exists:
                logger.info(f"[2/6] ✅ Video cached ({vector_count} vectors) - skip processing")
                return ProcessingResult(
                    video_id=video_id,
                    was_cached=True,
                    chunks=vector_count,
                    chars=0
                )
        else:
            logger.info("[2/6] Skipping cache check (forced reprocess)")
        
        # Step 3: Fetch transcript
        logger.info(f"[3/6] Fetching transcript...")
        transcript = self.fetch_transcript(video_id)
        if len(transcript) < 50:
            raise ValueError(f"Transcript too short ({len(transcript)} chars)")
        logger.info(f"[3/6] ✓ Transcript: {len(transcript)} chars")
        
        # Step 4: Chunk text
        logger.info(f"[4/6] Chunking text...")
        chunks = self.text_splitter.split_text(transcript)
        logger.info(f"[4/6] ✓ Created {len(chunks)} chunks")
        
        # Step 5: Create documents
        logger.info(f"[5/6] Creating documents...")
        documents = [
            Document(
                page_content=chunk,
                metadata={
                    "source": url,
                    "video_id": video_id,
                    "chunk_index": i,
                }
            )
            for i, chunk in enumerate(chunks)
        ]
        logger.info(f"[5/6] ✓ Documents: {len(documents)}")
        
        # Step 6: Upload to Pinecone
        logger.info(f"[6/6] Uploading to Pinecone (namespace: {video_id})...")
        try:
            PineconeVectorStore.from_documents(
                documents=documents,
                embedding=self.embeddings,
                index_name=self.index_name,
                namespace=video_id,
                pinecone_api_key=self.pinecone_api_key
            )
            logger.info(f"[6/6] ✓ Uploaded {len(documents)} vectors")
        except Exception as e:
            logger.error(f"Pinecone upload failed: {e}")
            raise ValueError(f"Failed to upload to Pinecone: {str(e)}")
        
        logger.info(f"✅ Video {video_id} processed successfully!")
        
        return ProcessingResult(
            video_id=video_id,
            was_cached=False,
            chunks=len(chunks),
            chars=len(transcript)
        )
    
    def ask_question(self, query: str, video_id: str, top_k: int = 4) -> str:
        """
        Answer question using RAG.
        
        Args:
            query: User question
            video_id: Video ID
            top_k: Number of context chunks
        
        Returns:
            Generated answer
        
        Raises:
            ValueError: If answering fails
        """
        logger.info(f"💬 Question: {query[:50]}... (video: {video_id})")
        
        try:
            # Initialize vector store
            vector_store = PineconeVectorStore(
                index_name=self.index_name,
                embedding=self.embeddings,
                namespace=video_id,
                pinecone_api_key=self.pinecone_api_key
            )
            
            # Retrieve context
            docs = vector_store.similarity_search(query, k=top_k)
            
            if not docs:
                return "Не найдена релевантная информация. Попробуйте переформулировать вопрос."
            
            logger.info(f"Retrieved {len(docs)} relevant chunks")
            
            # Build prompt
            context = "\n\n".join([doc.page_content for doc in docs])
            prompt = f"""Ты ассистент по YouTube видео. Ответь на вопрос используя ТОЛЬКО контекст из видео.

Контекст:
{context}

Вопрос: {query}

Правила:
- Используй только информацию из контекста
- Если ответа нет, скажи об этом
- Отвечай кратко и по делу
- Используй русский язык

Ответ:"""
            
            # Generate answer
            response = self.llm.invoke(prompt)
            logger.info("✓ Answer generated")
            
            return response.content
            
        except Exception as e:
            logger.error(f"Question answering failed: {e}")
            raise ValueError(f"Failed to answer question: {str(e)}")
