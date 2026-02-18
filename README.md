# 🎥 YouTube RAG Assistant

<div align="center">

[![Python Version](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/charliermarsh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![CI](https://github.com/yourusername/youtube-rag-assistant/workflows/CI/badge.svg)](https://github.com/yourusername/youtube-rag-assistant/actions)

**A production-ready Telegram bot for intelligent YouTube video Q&A using RAG (Retrieval-Augmented Generation)**

[Features](#-features) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [Documentation](#-documentation) • [Contributing](#-contributing)

</div>

---

## 🌟 Features

### Core Capabilities
- 🤖 **Intelligent Q&A** - Ask questions about YouTube videos in natural language
- 📝 **Automatic Transcripts** - Fetches and processes video subtitles (Russian, English)
- 🧠 **RAG Architecture** - Uses advanced retrieval-augmented generation
- 💾 **Smart Caching** - Instant responses for previously processed videos
- 🌐 **Multi-language** - Supports Russian and English content

### Technical Excellence
- ✨ **Production-Ready** - Professional architecture with proper error handling
- 🚀 **High Performance** - Optimized with caching and async operations
- 🔒 **Secure** - Input validation, rate limiting, and security best practices
- 📊 **Observable** - Comprehensive logging and LangSmith integration
- 🧪 **Well-Tested** - Unit and integration tests with high coverage
- 🐳 **Docker Support** - Easy deployment with Docker and Docker Compose

---

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- Telegram Bot Token ([get from @BotFather](https://t.me/BotFather))
- OpenAI API Key ([get from OpenAI](https://platform.openai.com/api-keys))
- Pinecone Account ([sign up](https://www.pinecone.io/))

### Installation

#### Option 1: pip install (Recommended)

```bash
# Clone repository
git clone https://github.com/yourusername/youtube-rag-assistant.git
cd youtube-rag-assistant

# Install with pip
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

#### Option 2: Manual setup

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

1. **Copy environment template:**
```bash
cp .env.example .env
```

2. **Edit `.env` with your credentials:**
```env
# Telegram
TELEGRAM_BOT_TOKEN=your_telegram_bot_token

# OpenAI
OPENAI_API_KEY=your_openai_api_key

# Pinecone
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_INDEX_NAME=youtube-rag

# Optional: LangSmith for monitoring
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key
```

3. **Create Pinecone index:**
   - Go to [Pinecone Console](https://app.pinecone.io/)
   - Create new index:
     - Name: `youtube-rag`
     - Dimensions: `1536`
     - Metric: `cosine`

### Running the Bot

#### Standard mode:
```bash
python main_v2.py
```

#### Development mode:
```bash
DEBUG=true python main_v2.py
```

#### Docker:
```bash
docker-compose up -d
```

---

## 📖 Usage

1. **Start conversation** - Send `/start` to the bot
2. **Submit video** - Send a YouTube URL
3. **Ask questions** - Type your questions about the video content
4. **New video** - Use `/new` to analyze another video

### Example Session

```
You: https://www.youtube.com/watch?v=dQw4w9WgXcQ

Bot: ✅ Видео успешно обработано!
     🎬 Video ID: dQw4w9WgXcQ
     Теперь можешь задавать вопросы!

You: О чем это видео?

Bot: 💡 Это видео рассказывает о...
```

---

## 🏗 Architecture

### System Design

```
┌─────────────────────────────────────────────────────────────┐
│                      Telegram Bot (aiogram)                  │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Application Layer                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Handlers   │  │ Middlewares  │  │    States    │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└────────────────────────┬────────────────────────────────────┘
                         │
┌────────────────────────▼────────────────────────────────────┐
│                    Services Layer                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │  RAG Engine  │  │   YouTube    │  │    Cache     │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└──────┬──────────────────┬──────────────────┬───────────────┘
       │                  │                  │
       ▼                  ▼                  ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│   Pinecone   │  │   YouTube    │  │    OpenAI    │
│  Vector DB   │  │ Transcript   │  │  Embeddings  │
└──────────────┘  └──────────────┘  └──────────────┘
```

### Project Structure

```
youtube-rag-assistant/
├── src/
│   ├── bot/               # Telegram bot layer
│   │   ├── handlers/      # Message and command handlers
│   │   ├── middlewares/   # Request processing middleware
│   │   └── states.py      # FSM states
│   ├── core/              # Core application components
│   │   ├── config.py      # Configuration with Pydantic
│   │   ├── exceptions.py  # Custom exceptions
│   │   └── logging.py     # Logging setup
│   ├── services/          # Business logic
│   │   ├── rag_engine.py  # RAG implementation
│   │   ├── youtube.py     # YouTube API client
│   │   └── cache.py       # Caching service
│   └── utils/             # Utilities
│       ├── validators.py  # Input validation
│       └── formatters.py  # Text formatting
├── tests/                 # Test suite
│   ├── unit/             # Unit tests
│   └── integration/      # Integration tests
├── .github/
│   └── workflows/        # CI/CD pipelines
├── pyproject.toml        # Project configuration
├── main_v2.py           # Application entry point
└── README.md            # This file
```

### Key Technologies

- **Bot Framework**: [aiogram 3.x](https://docs.aiogram.dev/)
- **LLM Framework**: [LangChain](https://python.langchain.com/)
- **Vector Database**: [Pinecone](https://www.pinecone.io/)
- **Embeddings**: OpenAI text-embedding-3-small
- **LLM**: OpenAI GPT-4o-mini
- **Config**: [Pydantic Settings](https://docs.pydantic.dev/)

---

## 🧪 Development

### Setup Development Environment

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/unit/test_validators.py
```

### Code Quality

```bash
# Format code
black .

# Lint code
ruff check . --fix

# Type check
mypy src/
```

### Pre-commit Hooks

Pre-commit hooks automatically run before each commit:
- Code formatting (Black)
- Linting (Ruff)
- Type checking (MyPy)
- Security scan (Bandit)

---

## 📊 Performance

### Benchmarks

| Operation | First Time | Cached | Improvement |
|-----------|------------|--------|-------------|
| Video Processing | 40-70s | 2s | 20-35x faster |
| Question Answering | 3-5s | 3-5s | - |
| Total First Query | 45-75s | 5-7s | 9-15x faster |

### Optimization Features

- ✅ **Smart Caching** - Videos cached in Pinecone permanently
- ✅ **Batch Processing** - Efficient embedding generation
- ✅ **Async Operations** - Non-blocking I/O throughout
- ✅ **Connection Pooling** - Reused HTTP connections

---

## 🔒 Security

### Security Features

- ✅ **Input Validation** - All user inputs sanitized
- ✅ **Rate Limiting** - Per-user request limits
- ✅ **API Key Management** - Secure credential storage
- ✅ **Error Sanitization** - No sensitive data in errors
- ✅ **Dependency Scanning** - Automated security audits

### Best Practices

- Never commit `.env` files
- Rotate API keys regularly
- Use environment-specific configs
- Monitor for suspicious activity

---

## 📈 Monitoring

### LangSmith Integration

Enable LangSmith for advanced monitoring:

```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key
LANGCHAIN_PROJECT=youtube-rag-assistant
```

Features:
- Request tracing
- Performance metrics
- Token usage tracking
- Error monitoring

### Logging

Logs are written to:
- **Console**: Colored, real-time output
- **File**: `logs/youtube_rag.log` (rotated, 10MB max)
- **Errors**: `logs/errors.log` (errors only)

---

## 🤝 Contributing

Contributions are welcome! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for details.

### Steps to Contribute

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [aiogram](https://github.com/aiogram/aiogram) - Modern Telegram Bot framework
- [LangChain](https://github.com/langchain-ai/langchain) - Building applications with LLMs
- [Pinecone](https://www.pinecone.io/) - Vector database for AI
- [OpenAI](https://openai.com/) - LLM and embeddings

---

## 📞 Support

- 📧 Email: support@example.com
- 💬 Telegram: [@YouTubeRAGBot](https://t.me/YouTubeRAGBot)
- 🐛 Issues: [GitHub Issues](https://github.com/yourusername/youtube-rag-assistant/issues)
- 📖 Wiki: [Documentation](https://github.com/yourusername/youtube-rag-assistant/wiki)

---

<div align="center">

**[⬆ Back to Top](#-youtube-rag-assistant)**

Made with ❤️ by the YouTube RAG Assistant Team

</div>
