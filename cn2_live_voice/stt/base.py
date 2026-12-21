"""Base classes for STT (Speech-to-Text) providers."""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class Transcript:
    """Transcript result from STT."""
    text: str
    is_final: bool
    language: str = "en"
    confidence: float = 1.0
    start_time: float = 0.0
    end_time: float = 0.0


class STTProvider(ABC):
    """Abstract base class for STT providers."""
    
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        self._running = False
        self._transcript_callbacks: list[Callable[[Transcript], None]] = []
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Provider name for logging/debugging."""
        pass
    
    @property
    @abstractmethod
    def sample_rate(self) -> int:
        """Expected input sample rate in Hz."""
        pass
    
    @property
    @abstractmethod
    def frame_size(self) -> int:
        """Expected frame size in samples (e.g., 480 for 30ms @ 16kHz)."""
        pass
    
    @abstractmethod
    async def start(self) -> None:
        """Start the STT provider (connect, load model, etc.)."""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Stop the STT provider (cleanup, disconnect)."""
        pass
    
    @abstractmethod
    async def push_audio(self, pcm16: bytes) -> None:
        """Push audio data (PCM16) for transcription."""
        pass
    
    def on_transcript(self, callback: Callable[[Transcript], None]) -> None:
        """Register a callback for transcript updates."""
        self._transcript_callbacks.append(callback)
    
    def _emit_transcript(self, transcript: Transcript) -> None:
        """Emit transcript to all registered callbacks."""
        for cb in self._transcript_callbacks:
            try:
                cb(transcript)
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Transcript callback error: {e}")
    
    async def __aenter__(self) -> "STTProvider":
        await self.start()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.stop()


class StreamingSTTProvider(STTProvider):
    """STT provider that supports streaming (partial transcripts)."""
    
    @abstractmethod
    async def start_streaming(self, on_partial: Callable[[str], None]) -> None:
        """Start streaming mode with partial transcript callback."""
        pass
    
    @abstractmethod
    async def stop_streaming(self) -> str:
        """Stop streaming and return final transcript."""
        pass


# Provider registry
_STT_PROVIDERS: dict[str, type] = {}


def register_stt_provider(name: str, provider_class: type) -> None:
    """Register an STT provider."""
    _STT_PROVIDERS[name.lower()] = provider_class


def get_stt_provider(name: str, config: Optional[dict] = None):
    """Get an STT provider instance by name."""
    provider_class = _STT_PROVIDERS.get(name.lower())
    if not provider_class:
        raise ValueError(f"Unknown STT provider: {name}. Available: {list(_STT_PROVIDERS.keys())}")
    return provider_class(config)


def list_stt_providers() -> list[str]:
    """List available STT providers."""
    return list(_STT_PROVIDERS.keys())