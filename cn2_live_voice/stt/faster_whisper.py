"""Offline STT using faster-whisper with CUDA acceleration (RTX 3050 optimized)."""

from __future__ import annotations

import asyncio
import logging
import tempfile
import threading
from typing import Callable, Optional

import numpy as np

from .base import STTProvider, StreamingSTTProvider, Transcript, register_stt_provider

logger = logging.getLogger(__name__)


class FasterWhisperSTT(StreamingSTTProvider):
    """Offline STT using faster-whisper with CUDA acceleration.
    
    Runs 100% locally on RTX 3050 (CUDA) with CPU fallback.
    Zero API keys, zero cloud dependency.
    """
    
    def __init__(self, config: Optional[dict] = None):
        super().__init__(config)
        config = config or {}
        
        self._model_name = config.get("model", "base")
        self._device = config.get("device", "cuda")
        self._compute_type = config.get("compute_type", "float16")
        self._language = config.get("language")
        self._vad_threshold = config.get("vad_threshold", 0.5)
        
        self._model = None
        self._streaming = False
        self._partial_callback: Optional[Callable[[str], None]] = None
        self._audio_buffer = bytearray()
        self._buffer_lock = threading.Lock()
        self._transcribe_task: Optional[asyncio.Task] = None
        self._stop_event = threading.Event()
        self._vad = None
    
    @property
    def name(self) -> str:
        return f"faster-whisper-{self._model_name}-{self._device}"
    
    @property
    def sample_rate(self) -> int:
        return 16000
    
    @property
    def frame_size(self) -> int:
        return 480  # 30ms @ 16kHz
    
    async def start(self) -> None:
        """Load the faster-whisper model with CUDA optimization."""
        if self._model is not None:
            return
        
        loop = asyncio.get_event_loop()
        self._model = await loop.run_in_executor(None, self._load_model)
        
        # Initialize Silero VAD for speech detection
        from ..vad import create_silero_vad
        self._vad = create_silero_vad({"threshold": self._vad_threshold})
        
        logger.info(f"Loaded {self.name} (CUDA={self._device=='cuda'})")
    
    def _load_model(self):
        """Load faster-whisper model (blocking, runs in executor)."""
        from faster_whisper import WhisperModel
        
        # Use local_files_only to prevent any network access
        return WhisperModel(
            self._model_name,
            device=self._device,
            compute_type=self._compute_type,
            local_files_only=True,  # Enforce local-only, no downloads
        )
    
    async def stop(self) -> None:
        """Clean up resources."""
        await self.stop_streaming()
        self._model = None
        if self._vad:
            self._vad.reset_states()
    
    async def push_audio(self, pcm16: bytes) -> None:
        """Push audio for streaming transcription."""
        if not self._streaming:
            return
        
        with self._buffer_lock:
            self._audio_buffer.extend(pcm16)
    
    async def start_streaming(self, on_partial: Callable[[str], None]) -> None:
        """Start streaming transcription with partial results."""
        if self._streaming:
            return
        
        await self.start()
        
        self._partial_callback = on_partial
        self._streaming = True
        self._stop_event.clear()
        self._audio_buffer.clear()
        
        # Start transcription loop
        self._transcribe_task = asyncio.create_task(self._transcribe_loop())
        
        logger.info("Started faster-whisper streaming transcription")
    
    async def stop_streaming(self) -> str:
        """Stop streaming and return final transcript."""
        if not self._streaming:
            return ""
        
        self._streaming = False
        self._stop_event.set()
        
        if self._transcribe_task:
            try:
                await asyncio.wait_for(self._transcribe_task, timeout=5.0)
            except asyncio.TimeoutError:
                logger.warning("Transcription loop didn't stop cleanly")
        
        # Get final transcript from buffer
        final_text = ""
        with self._buffer_lock:
            if self._audio_buffer:
                final_text = await self._transcribe_buffer(bytes(self._audio_buffer))
            self._audio_buffer.clear()
        
        self._partial_callback = None
        logger.info("Stopped faster-whisper streaming transcription")
        
        return final_text
    
    async def _transcribe_loop(self) -> None:
        """Background loop that transcribes buffered audio periodically."""
        import time
        
        last_transcribe = time.time()
        min_interval = 1.0  # Transcribe at most once per second
        
        while self._streaming and not self._stop_event.is_set():
            await asyncio.sleep(0.1)
            
            now = time.time()
            if now - last_transcribe < min_interval:
                continue
            
            with self._buffer_lock:
                if len(self._audio_buffer) < self.sample_rate * 2:  # Less than 2 seconds
                    continue
                buffer_copy = bytes(self._audio_buffer)
                self._audio_buffer.clear()
            
            try:
                text = await self._transcribe_buffer(buffer_copy)
                if text and self._partial_callback:
                    self._partial_callback(text)
                    self._emit_transcript(Transcript(
                        text=text,
                        is_final=False,
                        language=self._language or "en"
                    ))
                last_transcribe = now
            except Exception as e:
                logger.error(f"Transcription error: {e}")
    
    async def _transcribe_buffer(self, audio_bytes: bytes) -> str:
        """Transcribe audio buffer using faster-whisper."""
        if not self._model:
            return ""
        
        # Write to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            temp_path = f.name
        
        try:
            import soundfile as sf
            
            # Convert int16 bytes to float32 for soundfile
            audio_np = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
            sf.write(temp_path, audio_np, self.sample_rate)
            
            # Transcribe in thread pool
            loop = asyncio.get_event_loop()
            segments, info = await loop.run_in_executor(
                None,
                lambda: self._model.transcribe(
                    temp_path,
                    language=self._language,
                    vad_filter=True,
                    vad_parameters={"min_silence_duration_ms": 500},
                    beam_size=5,
                    condition_on_previous_text=False,
                )
            )
            
            # Combine segments
            texts = []
            for segment in segments:
                texts.append(segment.text.strip())
            
            return " ".join(texts).strip()
            
        finally:
            # Cleanup
            import os
            try:
                os.unlink(temp_path)
            except OSError:
                pass


# Register provider
register_stt_provider("faster_whisper", FasterWhisperSTT)
register_stt_provider("offline_local", FasterWhisperSTT)