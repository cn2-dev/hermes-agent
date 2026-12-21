"""STT (Speech-to-Text) providers for CN2 Live Voice."""

from .base import STTProvider, StreamingSTTProvider, Transcript, register_stt_provider, get_stt_provider, list_stt_providers
from .faster_whisper import FasterWhisperSTT

__all__ = [
    "STTProvider",
    "StreamingSTTProvider",
    "Transcript",
    "register_stt_provider",
    "get_stt_provider",
    "list_stt_providers",
    "FasterWhisperSTT",
]