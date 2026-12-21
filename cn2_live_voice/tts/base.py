"""Base classes for TTS (Text-to-Speech) providers."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import AsyncIterator, Callable, Optional


@dataclass
class TTSChunk:
    """A chunk of audio data from TTS."""
    audio: bytes  # PCM16 or Opus
    sample_rate: int
    is_final: bool = False
    text: str = ""  # The text this chunk corresponds to


@dataclass
class TTSRequest:
    """Request for TTS synthesis."""
    text: str
    voice: Optional[str] = None
    speed: float = 1.0
    language: Optional[str] = None
    stream: bool = True  # Stream chunks as they're generated


class TTSProvider(ABC):
    """Abstract base class for TTS providers."""
    
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self._playback_callbacks: list[Callable[[TTSChunk], None]] = []
        self._stop_requested = False
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for logging/debugging."""
        pass
    
    @property
    @abstractmethod
    def sample_rate(self) -> int:
        """Output sample rate in Hz."""
        pass
    
    @property
    @abstractmethod
    def supports_streaming(self) -> bool:
        """Whether provider supports streaming (chunked) output."""
        pass
    
    @abstractmethod
    async def synthesize(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """Synthesize speech and yield audio chunks."""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Stop any ongoing synthesis."""
        self._stop_requested = True
    
    def on_audio_chunk(self, callback: Callable[[TTSChunk], None]) -> None:
        """Register a callback for audio chunks during synthesis."""
        self._playback_callbacks.append(callback)
    
    def _emit_chunk(self, chunk: TTSChunk) -> None:
        """Emit chunk to all registered callbacks."""
        for cb in self._playback_callbacks:
            try:
                cb(chunk)
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"TTS chunk callback error: {e}")
    
    async def synthesize_and_play(self, request: TTSRequest) -> None:
        """Synthesize and emit chunks to callbacks (convenience method)."""
        self._stop_requested = False
        async for chunk in self.synthesize(request):
            if self._stop_requested:
                break
            self._emit_chunk(chunk)
        # Emit final silence chunk
        self._emit_chunk(TTSChunk(
            audio=b"",
            sample_rate=self.sample_rate,
            is_final=True,
            text=request.text
        ))


class StreamingTTSProvider(TTSProvider):
    """TTS provider optimized for streaming (sentence-by-sentence)."""
    
    @abstractmethod
    async def synthesize_streaming(
        self, 
        text_iterator: AsyncIterator[str],
        voice: Optional[str] = None,
        speed: float = 1.0
    ) -> AsyncIterator[TTSChunk]:
        """Synthesize from a stream of text (e.g., LLM tokens)."""
        pass


# Provider registry
_TTS_PROVIDERS: dict[str, type] = {}


def register_tts_provider(name: str, provider_class: type) -> None:
    """Register a TTS provider."""
    _TTS_PROVIDERS[name.lower()] = provider_class


def get_tts_provider(name: str, config: Optional[dict] = None):
    """Get a TTS provider instance by name."""
    provider_class = _TTS_PROVIDERS.get(name.lower())
    if not provider_class:
        raise ValueError(f"Unknown TTS provider: {name}. Available: {list(_TTS_PROVIDERS.keys())}")
    return provider_class(config)


def list_tts_providers() -> list[str]:
    """List available TTS providers."""
    return list(_TTS_PROVIDERS.keys())