"""Edge TTS provider — free, zero-API-key network TTS fallback.

Uses Microsoft Edge's neural voices via edge-tts library.
No API key required, works offline after voice download.
"""

from __future__ import annotations

import asyncio
import logging
import tempfile
from typing import AsyncIterator, Optional

import numpy as np

from .base import TTSProvider, TTSChunk, TTSRequest, register_tts_provider

logger = logging.getLogger(__name__)


class EdgeTTS(TTSProvider):
    """Edge TTS — free Microsoft neural voices via edge-tts.
    
    Zero API key required. Uses Microsoft's public neural TTS endpoints.
    Works as network fallback when local models unavailable.
    """
    
    # Popular Edge TTS voices
    VOICES = {
        "en-US-AriaNeural": "en-US (Female, Natural)",
        "en-US-GuyNeural": "en-US (Male, Natural)",
        "en-US-JennyNeural": "en-US (Female, Friendly)",
        "en-US-ChristopherNeural": "en-US (Male, Professional)",
        "en-GB-LibbyNeural": "en-GB (Female, Natural)",
        "en-GB-RyanNeural": "en-GB (Male, Natural)",
        "en-AU-NatashaNeural": "en-AU (Female, Natural)",
        "en-AU-WilliamNeural": "en-AU (Male, Natural)",
    }
    
    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        config = config or {}
        
        self._voice = config.get("voice", "en-US-AriaNeural")
        self._rate = config.get("rate", "+0%")
        self._volume = config.get("volume", "+0%")
        self._pitch = config.get("pitch", "+0Hz")
        
        self._sample_rate = 24000  # Edge TTS native
    
    @property
    def name(self) -> str:
        return "edge_tts"
    
    @property
    def sample_rate(self) -> int:
        return self._sample_rate
    
    @property
    def supports_streaming(self) -> bool:
        return True  # Via sentence streaming
    
    async def start(self) -> None:
        """Verify edge-tts installation."""
        try:
            import edge_tts
        except ImportError:
            raise RuntimeError("edge-tts not installed. Install with: pip install edge-tts")
        
        logger.info(f"Loaded Edge TTS: voice={self._voice}")
    
    async def stop(self) -> None:
        """Clean up."""
        pass
    
    async def synthesize(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """Synthesize text to speech using Edge TTS with sentence streaming."""
        if not request.text.strip():
            return
        
        import edge_tts
        
        text = request.text.strip()
        voice = request.voice or self._voice
        speed = request.speed if request.speed != 1.0 else 1.0
        
        # Split into sentences for streaming
        sentences = self._split_sentences(text)
        
        for i, sentence in enumerate(sentences):
            if self._stop_requested:
                break
            
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Generate audio via Edge TTS
            audio_bytes = await self._synthesize_sentence(sentence, voice)
            
            if audio_bytes:
                yield TTSChunk(
                    audio=audio_bytes,
                    sample_rate=self._sample_rate,
                    is_final=(i == len(sentences) - 1),
                    text=sentence,
                )
    
    async def _synthesize_sentence(self, text: str, voice: str) -> bytes:
        """Synthesize a single sentence via Edge TTS."""
        import edge_tts
        
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            temp_path = f.name
        
        try:
            communicate = edge_tts.Communicate(
                text,
                voice,
                rate=self._rate,
                volume=self._volume,
                pitch=self._pitch,
            )
            
            await communicate.save(temp_path)
            
            # Read generated MP3
            import soundfile as sf
            audio_np, rate = sf.read(temp_path, dtype="int16")
            
            # Convert to mono if stereo
            if audio_np.ndim > 1:
                audio_np = audio_np.mean(axis=1).astype(np.int16)
            
            # Resample to 16kHz if needed
            if rate != 16000:
                import scipy.signal
                audio_float = audio_np.astype(np.float32)
                audio_float = scipy.signal.resample_poly(audio_float, 16000, rate)
                audio_int16 = (audio_float * 32767).astype(np.int16)
                return audio_int16.tobytes()
            
            return audio_np.tobytes()
            
        finally:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
    
    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences for streaming."""
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s for s in sentences if s.strip()]


# Register provider
register_tts_provider("edge_tts", EdgeTTS)