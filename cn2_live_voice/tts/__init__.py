"""TTS (Text-to-Speech) providers for CN2 Live Voice.

All providers are $0 local-first:
- kokoro: Local ONNX (RTX 3050 CUDA)
- piper: Local ONNX via CLI
- edge_tts: Free network fallback (zero API key)
"""

from .base import TTSProvider, StreamingTTSProvider, TTSChunk, TTSRequest, register_tts_provider, get_tts_provider, list_tts_providers
from .kokoro import KokoroTTS
from .piper import PiperTTS
from .edge_tts import EdgeTTS

__all__ = [
    "TTSProvider",
    "StreamingTTSProvider", 
    "TTSChunk",
    "TTSRequest",
    "register_tts_provider",
    "get_tts_provider",
    "list_tts_providers",
    "KokoroTTS",
    "PiperTTS",
    "EdgeTTS",
]