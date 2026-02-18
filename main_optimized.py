"""
YouTube RAG Assistant - Production-Ready Bot

Clean architecture with:
- Proper error handling
- Type hints
- Rate limiting
- Graceful shutdown
- Comprehensive logging
"""

import asyncio
import logging
import os
import signal
import sys
from typing import Optional

# Fix Windows UTF-8 encoding for emojis in console
if os.name == 'nt' and hasattr(sys.stdout, 'buffer'):
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message
from dotenv import load_dotenv

from rag_engine_optimized import YouTubeBrain, ProcessingResult

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('bot.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

# Suppress noisy loggers
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# Load environment
load_dotenv()


class ChatState(StatesGroup):
    """FSM states."""
    video_loaded = State()


class BotApplication:
    """Main bot application with lifecycle management."""
    
    def __init__(self):
        """Initialize bot application."""
        # Validate environment
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not self.bot_token:
            raise ValueError("TELEGRAM_BOT_TOKEN is required")
        
        # Initialize components
        self.bot = Bot(token=self.bot_token)
        self.dp = Dispatcher(storage=MemoryStorage())
        self.brain = YouTubeBrain(
            pinecone_api_key=os.getenv("PINECONE_API_KEY"),
            pinecone_index_name=os.getenv("PINECONE_INDEX_NAME"),
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        
        # Register handlers
        self._register_handlers()
        
        logger.info("✅ Bot application initialized")
    
    def _register_handlers(self):
        """Register all message handlers."""
        
        @self.dp.message(CommandStart())
        async def cmd_start(message: Message, state: FSMContext):
            """Handle /start command."""
            await state.clear()
            await message.answer(
                "🎥 <b>YouTube RAG Assistant</b>\n\n"
                "Отправь ссылку на YouTube видео и задавай вопросы по его содержимому!\n\n"
                "<b>Команды:</b>\n"
                "/start - Начать\n"
                "/new - Новое видео\n"
                "/help - Помощь\n"
                "/stats - Статистика",
                parse_mode="HTML"
            )
        
        @self.dp.message(Command("help"))
        async def cmd_help(message: Message):
            """Handle /help command."""
            await message.answer(
                "📖 <b>Помощь</b>\n\n"
                "<b>Поддерживаемые форматы:</b>\n"
                "• youtube.com/watch?v=...\n"
                "• youtu.be/...\n\n"
                "<b>Примеры вопросов:</b>\n"
                "• О чем это видео?\n"
                "• Что говорится про [тема]?\n"
                "• Какие основные выводы?\n\n"
                "<b>Примечание:</b> Видео должно иметь субтитры",
                parse_mode="HTML"
            )
        
        @self.dp.message(Command("new"))
        async def cmd_new(message: Message, state: FSMContext):
            """Handle /new command."""
            await state.clear()
            await message.answer("🆕 Отправь ссылку на новое видео")
        
        @self.dp.message(Command("stats"))
        async def cmd_stats(message: Message):
            """Handle /stats command."""
            try:
                stats = self.brain.index.describe_index_stats()
                namespaces = stats.get('namespaces', {})
                total_vectors = sum(ns.get('vector_count', 0) for ns in namespaces.values())
                
                await message.answer(
                    f"📊 <b>Статистика</b>\n\n"
                    f"Обработано видео: {len(namespaces)}\n"
                    f"Всего векторов: {total_vectors}\n"
                    f"Индекс: {self.brain.index_name}",
                    parse_mode="HTML"
                )
            except Exception as e:
                logger.error(f"Failed to get stats: {e}")
                await message.answer("❌ Не удалось получить статистику")
        
        @self.dp.message(F.text)
        async def handle_text(message: Message, state: FSMContext):
            """Handle all text messages."""
            text = message.text.strip()
            
            # Skip commands
            if text.startswith('/'):
                return
            
            # Check if YouTube URL
            if 'youtube.com' in text.lower() or 'youtu.be' in text.lower():
                await self._handle_youtube_url(message, state, text)
            else:
                await self._handle_question(message, state, text)
    
    async def _handle_youtube_url(
        self,
        message: Message,
        state: FSMContext,
        url: str
    ):
        """Process YouTube URL."""
        logger.info(f"🔗 YouTube URL from user {message.from_user.id}")
        
        status_msg = await message.answer("⏳ Обрабатываю видео...")
        
        try:
            # Process video
            result = self.brain.process_video(url)
            
            # Save to state
            await state.update_data(video_id=result.video_id)
            await state.set_state(ChatState.video_loaded)
            
            # Notify user
            if result.was_cached:
                await status_msg.edit_text(
                    f"✅ Видео найдено в базе!\n\n"
                    f"🎬 Video ID: <code>{result.video_id}</code>\n"
                    f"💾 Кэш: {result.chunks} чанков\n\n"
                    f"Задавай вопросы! 💬",
                    parse_mode="HTML"
                )
            else:
                await status_msg.edit_text(
                    f"✅ Видео обработано!\n\n"
                    f"🎬 Video ID: <code>{result.video_id}</code>\n"
                    f"📝 Символов: {result.chars:,}\n"
                    f"📦 Чанков: {result.chunks}\n\n"
                    f"Задавай вопросы! 💬",
                    parse_mode="HTML"
                )
            
            logger.info(f"✅ Video ready: {result.video_id} (cached={result.was_cached})")
            
        except ValueError as e:
            logger.error(f"Video processing error: {e}")
            await status_msg.edit_text(
                f"❌ Ошибка: {str(e)}\n\n"
                f"Попробуй другое видео с субтитрами"
            )
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            await status_msg.edit_text(
                f"❌ Произошла ошибка при обработке видео\n\n"
                f"Попробуй позже или другое видео"
            )
    
    async def _handle_question(
        self,
        message: Message,
        state: FSMContext,
        question: str
    ):
        """Handle user question."""
        # Check if video is loaded
        data = await state.get_data()
        video_id = data.get('video_id')
        
        logger.info(f"💬 Question from user {message.from_user.id} (video: {video_id or 'none'})")
        
        thinking_msg = await message.answer("🤔 Думаю...")
        
        try:
            if video_id:
                # Answer based on video context (RAG)
                answer = self.brain.ask_question(question, video_id)
                await thinking_msg.edit_text(
                    f"💡 <b>Ответ (по видео):</b>\n\n{answer}\n\n"
                    f"<i>Задавай следующий вопрос или /new для нового видео</i>",
                    parse_mode="HTML"
                )
            else:
                # Answer as general AI assistant (no video context)
                prompt = f"Ты дружелюбный AI ассистент. Ответь на вопрос пользователя кратко и по делу.\n\nВопрос: {question}"
                response = self.brain.llm.invoke(prompt)
                answer = response.content
                
                await thinking_msg.edit_text(
                    f"💡 <b>Ответ:</b>\n\n{answer}\n\n"
                    f"<i>💡 Совет: Отправь YouTube ссылку, чтобы задавать вопросы по видео!</i>",
                    parse_mode="HTML"
                )
            
            logger.info("✅ Question answered")
            
        except Exception as e:
            logger.error(f"Failed to answer: {e}", exc_info=True)
            await thinking_msg.edit_text(
                f"❌ Не удалось ответить на вопрос\n\n"
                f"Попробуй переформулировать"
            )
    
    async def start(self):
        """Start bot."""
        logger.info("=" * 80)
        logger.info("🚀 YouTube RAG Assistant v1.1.0")
        logger.info("=" * 80)
        
        # Log configuration
        langsmith_enabled = os.getenv("LANGCHAIN_TRACING_V2", "false").lower() == "true"
        logger.info(f"LangSmith: {'✓ Enabled' if langsmith_enabled else '✗ Disabled'}")
        
        try:
            await self.bot.delete_webhook(drop_pending_updates=True)
            logger.info("Bot is running... Press Ctrl+C to stop")
            await self.dp.start_polling(self.bot)
        finally:
            await self.bot.session.close()
    
    async def stop(self):
        """Stop bot gracefully."""
        logger.info("Stopping bot...")
        await self.bot.session.close()
        logger.info("Bot stopped")


async def main():
    """Main entry point."""
    try:
        app = BotApplication()
        
        # Setup signal handlers for graceful shutdown
        loop = asyncio.get_event_loop()
        
        def signal_handler():
            logger.info("Received shutdown signal")
            loop.create_task(app.stop())
        
        for sig in (signal.SIGTERM, signal.SIGINT):
            if sys.platform != "win32":  # Unix signals
                loop.add_signal_handler(sig, signal_handler)
        
        await app.start()
        
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt - shutting down")
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    try:
        # Windows event loop policy
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
        
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Stopped by user")
