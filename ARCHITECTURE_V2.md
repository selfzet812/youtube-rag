# YouTube RAG Assistant - Architecture Documentation

## Table of Contents

1. [Overview](#overview)
2. [System Architecture](#system-architecture)
3. [Component Details](#component-details)
4. [Data Flow](#data-flow)
5. [Technology Stack](#technology-stack)
6. [Design Patterns](#design-patterns)
7. [Performance](#performance)
8. [Security](#security)
9. [Scalability](#scalability)

---

## Overview

YouTube RAG Assistant is a production-ready Telegram bot that enables conversational Q&A about YouTube video content using Retrieval-Augmented Generation (RAG).

### Core Features

- **Video Processing**: Automatic transcript extraction and chunking
- **Smart Caching**: Persistent vector storage with deduplication
- **Contextual Q&A**: RAG-based question answering
- **Multi-language**: Russian and English subtitle support

---

## System Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        User Layer                            │
│                     (Telegram Clients)                       │
└───────────────────────────┬─────────────────────────────────┘
                            │
                ┌───────────▼──────────┐
                │   Telegram API       │
                └───────────┬──────────┘
                            │
┌───────────────────────────▼─────────────────────────────────┐
│                   Bot Application Layer                      │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐       │
│  │  Dispatcher │  │  Middlewares │  │     FSM     │       │
│  │  (aiogram)  │  │              │  │   Storage   │       │
│  └──────┬──────┘  └──────┬───────┘  └──────┬──────┘       │
│         │                 │                  │              │
│  ┌──────▼─────────────────▼──────────────────▼──────┐      │
│  │              Message Handlers                     │      │
│  │  /start /help /new /stats  URL  Question         │      │
│  └──────┬────────────────────────────────────────────┘      │
└─────────┼───────────────────────────────────────────────────┘
          │
┌─────────▼───────────────────────────────────────────────────┐
│                   Service Layer                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  RAG Engine  │  │   YouTube    │  │    Cache     │     │
│  │              │  │   Service    │  │   Service    │     │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘     │
└─────────┼──────────────────┼──────────────────┼─────────────┘
          │                  │                  │
┌─────────▼──────────┬───────▼──────────┬───────▼─────────────┐
│    Pinecone        │    YouTube       │      OpenAI         │
│   Vector Store     │  Transcript API  │   Embeddings + LLM  │
└────────────────────┴──────────────────┴─────────────────────┘
```

### Component Architecture

```
src/
├── bot/                    # Telegram bot layer
│   ├── handlers/          # Message and command handlers
│   │   ├── commands.py    # /start, /help, /new, /stats
│   │   ├── messages.py    # URL and question handlers
│   │   └── errors.py      # Error handlers
│   ├── middlewares/       # Request processing
│   │   ├── throttling.py  # Rate limiting
│   │   └── logging.py     # Request logging
│   ├── states.py          # FSM state definitions
│   └── app.py            # Bot application factory
│
├── services/              # Business logic
│   ├── rag_engine.py     # RAG implementation
│   ├── youtube.py        # YouTube transcript fetching
│   └── cache.py          # In-memory cache with TTL
│
├── core/                  # Core components
│   ├── config.py         # Configuration (Pydantic)
│   ├── exceptions.py     # Custom exceptions
│   └── logging.py        # Logging configuration
│
└── utils/                 # Utilities
    ├── validators.py     # Input validation
    └── formatters.py     # Text formatting
```

---

## Component Details

### 1. Bot Application Layer

**Responsibility**: Handle Telegram interactions

**Components**:

#### Message Dispatcher
- Routes incoming messages to appropriate handlers
- Manages FSM state transitions
- Handles errors gracefully

#### Handlers
- **Command Handlers**: `/start`, `/help`, `/new`, `/stats`
- **URL Handler**: Detects and processes YouTube URLs
- **Question Handler**: Processes user questions

#### Middlewares
- **Rate Limiting**: Prevents abuse (10 req/min per user)
- **Logging**: Structured request/response logging

#### FSM (Finite State Machine)
- States: `waiting_for_video`, `video_loaded`, `processing`
- Persists current video context per user

### 2. Service Layer

#### RAG Engine

**Responsibility**: Core RAG functionality

**Key Methods**:

```python
class RAGEngine:
    async def process_video(url: str) -> ProcessingResult:
        """
        1. Extract video ID
        2. Check Pinecone cache
        3. Fetch transcript (YouTube API)
        4. Chunk text (RecursiveTextSplitter)
        5. Generate embeddings (OpenAI)
        6. Store vectors (Pinecone)
        """
    
    async def ask_question(query: str, video_id: str) -> str:
        """
        1. Initialize vector store (namespace=video_id)
        2. Similarity search (retrieve top-k chunks)
        3. Build prompt with context
        4. Generate answer (OpenAI LLM)
        """
```

**Optimizations**:
- Batch embedding generation
- Connection pooling
- Async operations throughout

#### YouTube Service

**Responsibility**: Fetch video transcripts

**Features**:
- Multi-language support (Russian, English, auto-detect)
- Comprehensive error handling
- Retry logic for transient failures

#### Cache Service

**Responsibility**: In-memory caching with TTL

**Features**:
- Thread-safe operations
- Automatic expiration
- Cache statistics (hit rate, size)

### 3. Core Components

#### Configuration (Pydantic)

```python
class Settings(BaseSettings):
    # Validation on initialization
    # Type conversion
    # Environment variable loading
    # Nested models support
```

**Benefits**:
- Type safety
- Validation at startup
- Clear error messages
- Environment-specific configs

#### Exception Hierarchy

```
YouTubeRAGException (base)
├── ConfigurationError
├── VideoProcessingError
├── TranscriptError
├── VectorStoreError
├── RateLimitError
└── ValidationError
```

#### Logging System

**Features**:
- Colored console output (development)
- File rotation (10MB max, 5 backups)
- Separate error log
- Structured format

---

## Data Flow

### Video Processing Flow

```
1. User sends YouTube URL
   ↓
2. Validate URL & extract video_id
   ↓
3. Check Pinecone cache (namespace=video_id)
   ├── Found → Return cached result (2s)
   └── Not found → Continue processing
   ↓
4. Fetch transcript from YouTube
   ↓
5. Chunk text (1000 chars, 200 overlap)
   ↓
6. Generate embeddings (batch)
   ↓
7. Store in Pinecone (namespace=video_id)
   ↓
8. Update FSM state → video_loaded
   ↓
9. Notify user
```

### Question Answering Flow

```
1. User asks question
   ↓
2. Check FSM state (ensure video loaded)
   ↓
3. Initialize vector store (namespace=video_id)
   ↓
4. Similarity search (cosine, top-k=4)
   ↓
5. Retrieve relevant chunks
   ↓
6. Build prompt:
   - System: "You are a helpful assistant..."
   - Context: [Retrieved chunks]
   - Question: [User query]
   ↓
7. Generate answer (OpenAI LLM)
   ↓
8. Return formatted response
```

---

## Technology Stack

### Backend
- **Python 3.9+**: Modern Python with type hints
- **asyncio**: Async/await for non-blocking I/O

### Frameworks & Libraries
- **aiogram 3.x**: Modern Telegram Bot framework
- **LangChain**: LLM application framework
- **Pydantic**: Data validation and settings

### AI/ML
- **OpenAI API**:
  - `text-embedding-3-small`: 1536-dim embeddings
  - `gpt-4o-mini`: Efficient LLM
- **Pinecone**: Managed vector database

### DevOps
- **Docker**: Containerization
- **GitHub Actions**: CI/CD
- **pre-commit**: Git hooks
- **pytest**: Testing framework

### Code Quality
- **Black**: Code formatting
- **Ruff**: Fast linting
- **MyPy**: Static type checking
- **Bandit**: Security scanning

---

## Design Patterns

### 1. Repository Pattern
- `RAGEngine` abstracts vector storage operations
- Easy to swap Pinecone for alternatives (Weaviate, Qdrant)

### 2. Factory Pattern
- `create_bot_application()` creates configured bot instance
- Dependency injection for services

### 3. Strategy Pattern
- Different text splitting strategies
- Pluggable embedding models

### 4. Observer Pattern
- FSM state changes trigger actions
- Logging middleware observes all messages

### 5. Singleton Pattern
- `Settings` instance (cached via `@lru_cache`)
- Single Pinecone connection

---

## Performance

### Optimization Techniques

#### 1. Smart Caching
```python
# Check Pinecone before processing
if video_exists_in_pinecone(video_id):
    return cached_result  # 20-35x faster
```

#### 2. Batch Operations
```python
# Generate embeddings in batch
embeddings = await embedding_model.aembed_documents(chunks)
```

#### 3. Connection Pooling
- Reuse HTTP connections (httpx, aiohttp)
- Pinecone gRPC connection pooling

#### 4. Async Everywhere
```python
async def process_video(...):
    transcript = await fetch_transcript_async(...)
    embeddings = await generate_embeddings_async(...)
```

### Performance Metrics

| Metric | Value | Notes |
|--------|-------|-------|
| Video Processing (first) | 40-70s | Depends on video length |
| Video Processing (cached) | 2s | 20-35x faster |
| Question Answering | 3-5s | Consistent |
| Memory Usage | <256MB | Typical operation |
| Concurrent Users | 100+ | With rate limiting |

---

## Security

### Best Practices

#### 1. Input Validation
```python
# Validate all user inputs
video_id = extract_video_id(url)  # Raises ValidationError
validate_text_length(query, max_length=1000)
```

#### 2. API Key Management
```python
# Never hardcode keys
api_key = os.getenv("OPENAI_API_KEY")

# Validate at startup
if not api_key or api_key.startswith("your_"):
    raise ConfigurationError("Invalid API key")
```

#### 3. Rate Limiting
```python
# Per-user rate limit
@rate_limit(max_requests=10, window=60)
async def handle_message(...):
    ...
```

#### 4. Error Sanitization
```python
# Never expose sensitive data in errors
except Exception as e:
    logger.error(f"Error: {e}", exc_info=True)
    await message.answer("An error occurred")  # Generic message
```

#### 5. Dependency Scanning
```bash
# Automated security audits
bandit -r src/
pip-audit
```

---

## Scalability

### Horizontal Scaling

#### Current Design (Single Instance)
```
User → Telegram API → Single Bot Instance → Services
```

#### Scaled Design (Multiple Instances)
```
                    ┌─→ Bot Instance 1 ┐
Users → Telegram API ─→ Bot Instance 2 ─→ Shared Services
                    └─→ Bot Instance 3 ┘
                    
Shared Services:
- Pinecone (serverless, auto-scales)
- OpenAI API (rate limits per account)
- Redis (for distributed FSM storage)
```

### Scaling Strategies

#### 1. Stateless Bot Instances
```python
# Replace MemoryStorage with Redis
from aiogram.fsm.storage.redis import RedisStorage

storage = RedisStorage(redis_url="redis://...")
dp = Dispatcher(storage=storage)
```

#### 2. Load Balancing
```yaml
# Kubernetes deployment
apiVersion: apps/v1
kind: Deployment
metadata:
  name: youtube-rag-bot
spec:
  replicas: 3  # Multiple instances
```

#### 3. Database Sharding
- Pinecone namespaces = natural sharding by video_id
- Each video isolated in its own namespace

#### 4. Caching Layer
```python
# Add Redis for query result caching
cache_key = f"answer:{video_id}:{hash(query)}"
if cached := redis.get(cache_key):
    return cached
```

### Cost Optimization

#### 1. Embedding Caching
- Cache embeddings for common queries
- Reduce OpenAI API costs

#### 2. Smart Chunking
- Optimal chunk size (1000 chars) balances:
  - Retrieval quality
  - Number of embeddings (cost)

#### 3. Model Selection
- `text-embedding-3-small`: Cost-effective
- `gpt-4o-mini`: 60x cheaper than GPT-4

---

## Future Improvements

### Short Term
- [ ] Redis-based FSM storage (multi-instance support)
- [ ] Prometheus metrics
- [ ] Grafana dashboards
- [ ] Playlist support

### Medium Term
- [ ] Multi-modal (video frame analysis)
- [ ] Answer streaming
- [ ] Custom fine-tuned models
- [ ] Advanced caching (query similarity)

### Long Term
- [ ] Multi-bot support (different languages)
- [ ] Web interface
- [ ] Public API
- [ ] SaaS offering

---

## Monitoring & Observability

### LangSmith Integration

```python
# Enable tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key
```

**Metrics Tracked**:
- Request latency
- Token usage (cost tracking)
- Error rates
- Chain performance

### Custom Metrics

```python
# In-app metrics
@metrics.timer("video_processing")
async def process_video(...):
    ...

# Expose /metrics endpoint
@dp.message(Command("stats"))
async def get_stats(...):
    # Cache hit rate
    # Vector count
    # User count
```

---

## Deployment

### Development
```bash
python main_optimized.py
```

### Production (Docker)
```bash
docker-compose -f docker-compose.production.yml up -d
```

### Kubernetes
```bash
kubectl apply -f k8s/
```

---

## Troubleshooting

### Common Issues

#### 1. Slow video processing
- **Cause**: Large transcript
- **Solution**: Optimize chunk size, batch embeddings

#### 2. High memory usage
- **Cause**: Too many cached connections
- **Solution**: Configure connection pool limits

#### 3. Rate limit errors
- **Cause**: Too many OpenAI requests
- **Solution**: Implement request queuing, increase rate limits

---

## References

- [aiogram Documentation](https://docs.aiogram.dev/)
- [LangChain Documentation](https://python.langchain.com/)
- [Pinecone Documentation](https://docs.pinecone.io/)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

---

**Last Updated**: 2026-02-17
**Version**: 1.1.0
