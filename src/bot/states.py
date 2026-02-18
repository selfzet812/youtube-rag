"""FSM states for bot conversations."""

from aiogram.fsm.state import State, StatesGroup


class ChatState(StatesGroup):
    """Chat conversation states."""
    
    waiting_for_video = State()  # Waiting for YouTube URL
    video_loaded = State()       # Video processed, ready for questions
    processing = State()         # Video is being processed
