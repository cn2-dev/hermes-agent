"""Piper TTS provider for offline streaming speech synthesis (local ONNX).

$0 local TTS — runs via piper-tts CLI with ONNX models.
"""

from __future__ import annotations

import asyncio
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import AsyncIterator, Optional

import numpy as np

from .base import TTSProvider, TTSChunk, TTSRequest, register_tts_provider

logger = logging.getLogger(__name__)


class PiperTTS(TTSProvider):
    """Piper TTS via command-line (piper-tts) with streaming support.
    
    Runs 100% locally via piper-tts CLI with ONNX models.
    Zero API keys, zero cloud dependency.
    """
    
    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        config = config or {}
        
        self._model_path = config.get("model_path", "")
        self._speaker_id = config.get("speaker_id", 0)
        self._length_scale = config.get("length_scale", 1.0)
        self._noise_scale = config.get("noise_scale", 0.667)
        self._noise_w = config.get("noise_w", 0.8)
        
        self._piper_bin = "piper"
        self._sample_rate = 22050  # Piper default
        self._model_info = {}
    
    @property
    def name(self) -> str:
        return "piper"
    
    @property
    def sample_rate(self) -> int:
        return self._sample_rate
    
    @property
    def supports_streaming(self) -> bool:
        return True  # Via sentence splitting
    
    async def start(self) -> None:
        """Verify Piper installation and load model info."""
        # Check if piper is available
        try:
            result = await asyncio.get_event_loop().run_in_executor(
                None, lambda: subprocess.run(
                    [self._piper_bin, "--help"],
                    capture_output=True, timeout=5
                )
            )
            if result.returncode != 0:
                raise RuntimeError("Piper not found in PATH")
        except FileNotFoundError:
            raise RuntimeError("Piper not installed. Install with: pip install piper-tts")
        
        # Resolve model path
        if not self._model_path:
            from ..config import get_config
            cn2_config = get_config()
            # Default to en_US-lessac-medium
            self._model_path = str(cn2_config.models_dir / "piper" / "en_US-lessac-medium.onnx")
        
        if not Path(self._model_path).exists():
            await self._download_model()
        
        # Load model info (sample rate, etc.)
        await self._load_model_info()
        
        logger.info(f"Loaded Piper TTS: {self._model_path} @ {self._sample_rate}Hz")
    
    async def _load_model_info(self) -> None:
        """Load model metadata (sample rate, etc.)."""
        # Piper stores config in .json alongside .onnx
        config_path = Path(self._model_path).with_suffix(".json")
        if config_path.exists():
            import json
            with open(config_path) as f:
                self._model_info = json.load(f)
                self._sample_rate = self._model_info.get("audio", {}).get("sample_rate", 22050)
    
    async def _download_model(self) -> None:
        """Download Piper model."""
        import urllib.request
        
        Path(self._model_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Default model URLs
        model_urls = {
            "en_US-lessac-medium.onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
            "en_US-lessac-medium.onnx.json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
        }
        
        for filename, url in model_urls.items():
            path = Path(self._model_path).parent / filename
            if not path.exists():
                logger.info(f"Downloading {url} to {path}")
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: urllib.request.urlretrieve(url, path)
                )
    
    async def stop(self) -> None:
        """Clean up."""
        pass
    
    async def synthesize(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """Synthesize text to speech using Piper CLI with sentence streaming."""
        if not Path(self._model_path).exists():
            await self.start()
        
        text = request.text.strip()
        if not text:
            return
        
        # Split into sentences
        sentences = self._split_sentences(text)
        
        for i, sentence in enumerate(sentences):
            if self._stop_requested:
                break
            
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Generate audio via Piper CLI
            audio_bytes = await self._synthesize_sentence(sentence)
            
            if audio_bytes:
                yield TTSChunk(
                    audio=audio_bytes,
                    sample_rate=self._sample_rate,
                    is_final=(i == len(sentences) - 1),
                    text=sentence,
                )
    
    async def _synthesize_sentence(self, text: str) -> bytes:
        """Synthesize a single sentence via Piper CLI."""
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
        
        try:
            cmd = [
                self._piper_bin,
                "--model", self._model_path,
                "--output_file", temp_path,
                "--speaker", str(self._speaker_id),
                "--length_scale", str(self._length_scale),
                "--noise_scale", str(self._noise_scale),
                "--noise_w", str(self._noise_w),
                "--sentence_silence", "0.2",
            ]
            
            # Run Piper
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.PIPE,
            )
            
            stdout, stderr = await proc.communicate(input=text.encode())
            
            if proc.returncode != 0:
                logger.error(f"Piper error: {stderr.decode()}")
                return b""
            
            # Read generated WAV
            import soundfile as sf
            audio_np, rate = sf.read(temp_path, dtype="int16")
            
            # Convert to mono if stereo
            if audio_np.ndim > 1:
                audio_np = audio_np.mean(axis=1).astype(np.int16)
            
            return audio_np.tobytes()
            
        finally:
            # Cleanup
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
register_tts_provider("piper", PiperTTS)