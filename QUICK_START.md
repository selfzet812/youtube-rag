# 🚀 Quick Start Guide - YouTube RAG Assistant

Get up and running in **5 minutes**!

## Prerequisites

- ✅ Python 3.9 or higher
- ✅ Telegram bot token ([get from @BotFather](https://t.me/BotFather))
- ✅ OpenAI API key ([get here](https://platform.openai.com/api-keys))
- ✅ Pinecone account ([sign up](https://www.pinecone.io/))

---

## Step 1: Setup Environment (2 min)

### Windows
```powershell
# Clone repository
git clone <your-repo-url>
cd youtube

# Create virtual environment (optional but recommended)
python -m venv venv
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Linux/Mac
```bash
# Clone repository
git clone <your-repo-url>
cd youtube

# Create virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Step 2: Configure API Keys (2 min)

### Create .env file
```bash
# Copy example
cp .env.example .env

# Edit with your favorite editor
nano .env  # or notepad .env on Windows
```

### Add your keys
```env
# Required keys only
TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
OPENAI_API_KEY=sk-proj-...
PINECONE_API_KEY=your-pinecone-key
PINECONE_INDEX_NAME=youtube-rag
```

**Where to get keys?**
- **Telegram**: [@BotFather](https://t.me/BotFather) → `/newbot`
- **OpenAI**: [platform.openai.com](https://platform.openai.com/api-keys) → "Create new secret key"
- **Pinecone**: [app.pinecone.io](https://app.pinecone.io/) → "API Keys"

---

## Step 3: Create Pinecone Index (1 min)

1. Go to [app.pinecone.io](https://app.pinecone.io/)
2. Click "Create Index"
3. Enter these settings:
   - **Name**: `youtube-rag`
   - **Dimensions**: `1536`
   - **Metric**: `cosine`
   - **Region**: Any (closest to you)
4. Click "Create Index"

---

## Step 4: Run Bot! 🎉

### Option A: Run Optimized Version (Recommended)
```bash
python main_optimized.py
```

### Option B: Run Original Version
```bash
python main.py
```

### What you should see:
```
2026-02-17 10:00:00 - __main__ - INFO - Logging initialized
2026-02-17 10:00:00 - __main__ - INFO - Initializing YouTube RAG Brain...
2026-02-17 10:00:00 - __main__ - INFO - ✓ Pinecone connected: youtube-rag
2026-02-17 10:00:00 - __main__ - INFO - ✓ OpenAI initialized
2026-02-17 10:00:00 - __main__ - INFO - ✅ RAG Engine fully initialized
2026-02-17 10:00:00 - __main__ - INFO - ================================================================================
2026-02-17 10:00:00 - __main__ - INFO - 🚀 YouTube RAG Assistant v1.1.0
2026-02-17 10:00:00 - __main__ - INFO - ================================================================================
2026-02-17 10:00:00 - __main__ - INFO - Bot is running... Press Ctrl+C to stop
```

---

## Step 5: Test in Telegram (1 min)

1. **Open Telegram** and find your bot
2. **Send** `/start`
3. **Paste** a YouTube URL:
   ```
   https://www.youtube.com/watch?v=dQw4w9WgXcQ
   ```
4. **Wait** 40-70 seconds (first time)
5. **Ask** questions:
   ```
   О чем это видео?
   ```

**Expected flow:**
```
You: /start
Bot: 🎥 YouTube RAG Assistant
     Отправь ссылку на YouTube видео...

You: https://www.youtube.com/watch?v=...
Bot: ⏳ Обрабатываю видео...
     [40-70 seconds later]
     ✅ Видео обработано!
     📦 Чанков: 45
     Задавай вопросы! 💬

You: О чем это видео?
Bot: 🤔 Ищу ответ...
     [3-5 seconds later]
     💡 Ответ: [Generated answer]
```

---

## Troubleshooting 🔧

### Bot doesn't start

**Error**: `ValueError: TELEGRAM_BOT_TOKEN is required`

**Fix**: Check your `.env` file has `TELEGRAM_BOT_TOKEN=...`

---

**Error**: `Failed to connect to Pinecone`

**Fix**: 
1. Check `PINECONE_API_KEY` is correct
2. Check `PINECONE_INDEX_NAME` matches your index
3. Verify index exists at [app.pinecone.io](https://app.pinecone.io/)

---

**Error**: `Invalid API key` (OpenAI)

**Fix**: 
1. Check `OPENAI_API_KEY` starts with `sk-`
2. Verify key is valid at [platform.openai.com/api-keys](https://platform.openai.com/api-keys)
3. Ensure you have credits on your account

---

### Bot doesn't respond to YouTube link

**Check**:
1. Video has subtitles (auto or manual)
2. Video is public (not private/unlisted)
3. Check logs for errors

---

### "Субтитры не найдены"

**Cause**: Video doesn't have subtitles

**Fix**: Try a different video with subtitles (auto-generated or manual)

---

### Video processing is slow (>2 min)

**Normal**: First processing takes 40-70s (depends on video length)

**Too slow?**:
1. Check internet connection
2. Check OpenAI rate limits (upgrade tier if needed)
3. Try shorter video

---

### High memory usage

**Normal**: ~256MB for typical operation

**Too high?**:
1. Restart bot
2. Check for memory leaks in logs
3. Reduce `RAG_CHUNK_SIZE` in .env

---

## Next Steps 🎓

### For Users
- Read [README_V2.md](README_V2.md) for full documentation
- Try different videos and questions
- Use `/help` in bot for tips

### For Developers
- Read [ARCHITECTURE_V2.md](ARCHITECTURE_V2.md) for technical details
- Read [CONTRIBUTING_V2.md](CONTRIBUTING_V2.md) to contribute
- Run tests: `pytest tests/`

### For Production
- Read [DEPLOYMENT_V2.md](DEPLOYMENT_V2.md) for deployment guide
- Setup monitoring with LangSmith
- Deploy with Docker: `make docker-up`

---

## Useful Commands

```bash
# Development
make install-dev     # Install with dev tools
make test           # Run tests
make lint           # Check code quality
make format         # Format code
make run            # Run bot

# Production
make docker-build   # Build Docker image
make docker-up      # Start with Docker
make docker-logs    # View logs

# Cleanup
make clean          # Remove generated files
```

---

## Configuration Options

### Optional Settings (in .env)

```env
# Enable debug mode
DEBUG=true
LOG_LEVEL=DEBUG

# Use different models
OPENAI_CHAT_MODEL=gpt-4o  # More capable but expensive
OPENAI_EMBEDDING_MODEL=text-embedding-3-large  # Better quality

# Adjust chunking
RAG_CHUNK_SIZE=1500  # Larger chunks
RAG_CHUNK_OVERLAP=300  # More overlap

# Enable LangSmith monitoring
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_key
```

---

## Support & Help

- 📖 **Full Documentation**: [README_V2.md](README_V2.md)
- 🏗️ **Architecture**: [ARCHITECTURE_V2.md](ARCHITECTURE_V2.md)
- 🚀 **Deployment**: [DEPLOYMENT_V2.md](DEPLOYMENT_V2.md)
- 🤝 **Contributing**: [CONTRIBUTING_V2.md](CONTRIBUTING_V2.md)
- 🐛 **Issues**: [GitHub Issues](https://github.com/yourusername/youtube-rag-assistant/issues)

---

## That's it! 🎉

You're now running YouTube RAG Assistant!

**Happy chatting with YouTube videos!** 🎥💬
