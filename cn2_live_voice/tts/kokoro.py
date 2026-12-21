"""Kokoro TTS provider for offline streaming speech synthesis (local ONNX).

$0 local TTS — runs on RTX 3050 via ONNX Runtime.
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
from typing import AsyncIterator, Optional

import numpy as np

from .base import TTSProvider, TTSChunk, TTSRequest, register_tts_provider

logger = logging.getLogger(__name__)


class KokoroTTS(TTSProvider):
    """Kokoro TTS via ONNX Runtime with sentence-level streaming.
    
    Runs 100% locally on RTX 3050 (ONNX Runtime CUDA).
    Zero API keys, zero cloud dependency.
    """
    
    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        config = config or {}
        
        self._model_path = config.get("model_path", "")
        self._voices_path = config.get("voices_path", "")
        self._voice = config.get("voice", "af_heart")
        self._speed = config.get("speed", 1.0)
        self._language = config.get("language", "en-us")
        
        self._kokoro = None
        self._sample_rate = 24000  # Kokoro native sample rate
    
    @property
    def name(self) -> str:
        return "kokoro"
    
    @property
    def sample_rate(self) -> int:
        return self._sample_rate
    
    @property
    def supports_streaming(self) -> bool:
        return True
    
    async def start(self) -> None:
        """Load Kokoro model."""
        if self._kokoro is not None:
            return
        
        # Resolve model paths
        from ..config import get_config
        cn2_config = get_config()
        
        model_path = self._model_path or str(cn2_config.models_dir / "kokoro-v1.0.onnx")
        voices_path = self._voices_path or str(cn2_config.models_dir / "voices-v1.0.bin")
        
        if not Path(model_path).exists() or not Path(voices_path).exists():
            await self._download_model(model_path, voices_path)
        
        # Load in thread pool
        loop = asyncio.get_event_loop()
        self._kokoro = await loop.run_in_executor(
            None, self._load_kokoro, model_path, voices_path
        )
        
        logger.info(f"Loaded Kokoro TTS: voice={self._voice}")
    
    def _load_kokoro(self, model_path: str, voices_path: str):
        """Load Kokoro model (blocking)."""
        from kokoro_onnx import Kokoro
        return Kokoro(model_path, voices_path)
    
    async def _download_model(self, model_path: str, voices_path: str) -> None:
        """Download Kokoro model files."""
        import urllib.request
        
        Path(model_path).parent.mkdir(parents=True, exist_ok=True)
        
        urls = {
            model_path: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/kokoro-v1.0.onnx",
            voices_path: "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/voices-v1.0.bin",
        }
        
        for path, url in urls.items():
            if not Path(path).exists():
                logger.info(f"Downloading {url} to {path}")
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: urllib.request.urlretrieve(url, path)
                )
    
    async def stop(self) -> None:
        """Clean up."""
        self._kokoro = None
    
    async def synthesize(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """Synthesize text to speech with sentence-level streaming."""
        if not self._kokoro:
            await self.start()
        
        text = request.text.strip()
        if not text:
            return
        
        voice = request.voice or self._voice
        speed = request.speed if request.speed != 1.0 else self._speed
        
        # Split into sentences for streaming
        sentences = self._split_sentences(text)
        
        for i, sentence in enumerate(sentences):
            if self._stop_requested:
                break
            
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Generate audio for this sentence
            loop = asyncio.get_event_loop()
            audio_np, rate = await loop.run_in_executor(
                None,
                lambda: self._kokoro.create(
                    sentence,
                    voice=voice,
                    speed=speed,
                    lang=self._language,
                )
            )
            
            # Convert to int16 PCM
            audio_int16 = (audio_np * 32767).astype(np.int16)
            audio_bytes = audio_int16.tobytes()
            
            # Resample to 16kHz if needed (for consistency with STT)
            if rate != 16000:
                import scipy.signal
                audio_float = audio_np.astype(np.float32)
                audio_float = scipy.signal.resample_poly(audio_float, 16000, rate)
                audio_int16 = (audio_float * 32767).astype(np.int16)
                audio_bytes = audio_int16.tobytes()
            
            yield TTSChunk(
                audio=audio_bytes,
                sample_rate=16000,
                is_final=(i == len(sentences) - 1),
                text=sentence,
            )
    
    def _split_sentences(self, text: str) -> list[str]:
        """Split text into sentences for streaming."""
        import re
        # Simple sentence splitting - can be improved
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s for s in sentences if s.strip()]


# Register provider
register_tts_provider("kokoro", KokoroTTS)