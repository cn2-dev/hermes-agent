"""CN2 Live Voice — $0 Local-First Real-Time Voice Conversation.

Hard Default: OFFLINE_LOCAL (Silero VAD + faster-whisper CUDA + Ollama + Kokoro/Piper)
Paid/Cloud (Gemini Live) is strictly opt-in via Settings.
"""

__version__ = "0.1.0"

from .config import CN2LiveVoiceConfig, LiveVoiceMode, get_config
from .session import LiveVoiceSession, LiveVoiceSessionManager, get_session_manager

__all__ = [
    "CN2LiveVoiceConfig",
    "LiveVoiceMode",
    "get_config",
    "LiveVoiceSession",
    "LiveVoiceSessionManager",
    "get_session_manager",
]