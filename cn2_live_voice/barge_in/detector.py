"""Barge-in detection for real-time voice interruption.

When user starts speaking during TTS playback, immediately stop playback
and capture the user's utterance (with pre-roll buffer).
"""

from __future__ import annotations

import asyncio
import logging
import threading
from collections import deque
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np

from ..vad import SileroVAD

logger = logging.getLogger(__name__)


@dataclass
class BargeInConfig:
    """Configuration for barge-in detection."""
    enabled: bool = True
    pre_roll_ms: int = 1200      # Buffer size before trigger
    vad_threshold: float = 0.5   # VAD probability threshold
    sustained_ms: int = 300      # Sustained speech frames to trigger
    endpoint_silence_ms: int = 1250  # Silence to end utterance
    max_utterance_ms: int = 30000    # Max utterance length
    sample_rate: int = 16000
    frame_ms: int = 30           # Frame size in ms


@dataclass
class BargeInEvent:
    """Event emitted when barge-in is detected."""
    audio: bytes                 # Complete utterance (pre-roll + live)
    trigger_time_ms: float       # Time from start of playback to trigger
    vad_prob: float              # VAD probability at trigger


class CircularAudioBuffer:
    """Thread-safe circular buffer for audio pre-roll."""
    
    def __init__(self, max_duration_ms: int, sample_rate: int = 16000):
        self.sample_rate = sample_rate
        self.max_samples = int(sample_rate * max_duration_ms / 1000)
        self._buffer = deque(maxlen=self.max_samples)
        self._lock = threading.Lock()
    
    def write(self, pcm16: bytes) -> None:
        """Add audio to buffer."""
        audio = np.frombuffer(pcm16, dtype=np.int16)
        with self._lock:
            self._buffer.extend(audio)
    
    def read_all(self) -> bytes:
        """Read entire buffer as bytes."""
        with self._lock:
            audio = np.array(self._buffer, dtype=np.int16)
            return audio.tobytes()
    
    def clear(self) -> None:
        """Clear buffer."""
        with self._lock:
            self._buffer.clear()
    
    @property
    def duration_ms(self) -> float:
        with self._lock:
            return len(self._buffer) / self.sample_rate * 1000


class BargeInDetector:
    """Detects user speech during TTS playback and captures interruption."""
    
    def __init__(
        self,
        config: Optional[BargeInConfig] = None,
        vad: Optional[SileroVAD] = None,
        on_barge_in: Optional[Callable[[BargeInEvent], None]] = None,
        on_utterance_end: Optional[Callable[[bytes], None]] = None,
    ):
        self.config = config or BargeInConfig()
        self.vad = vad or SileroVAD(threshold=self.config.vad_threshold)
        self.on_barge_in = on_barge_in
        self.on_utterance_end = on_utterance_end
        
        # Pre-roll buffer
        self._pre_roll = CircularAudioBuffer(
            self.config.pre_roll_ms,
            self.config.sample_rate
        )
        
        # State
        self._monitoring = False
        self._triggered = False
        self._utterance_buffer = bytearray()
        self._speech_frames = 0
        self._silence_frames = 0
        self._sustained_frames = self.config.sustained_ms // self.config.frame_ms
        self._endpoint_frames = self.config.endpoint_silence_ms // self.config.frame_ms
        self._max_frames = self.config.max_utterance_ms // self.config.frame_ms
        self._utterance_frames = 0
        
        # Frame tracking
        self._frame_count = 0
    
    def start_monitoring(self) -> None:
        """Start monitoring for barge-in (call when TTS begins)."""
        self._monitoring = True
        self._triggered = False
        self._utterance_buffer.clear()
        self._speech_frames = 0
        self._silence_frames = 0
        self._utterance_frames = 0
        self._frame_count = 0
        self._pre_roll.clear()
        self.vad.reset_states()
        logger.debug("Barge-in monitoring started")
    
    def stop_monitoring(self) -> None:
        """Stop monitoring (call when TTS ends naturally)."""
        self._monitoring = False
        self._triggered = False
        logger.debug("Barge-in monitoring stopped")
    
    def process_frame(self, pcm16: bytes) -> Optional[BargeInEvent]:
        """Process a 30ms audio frame during TTS playback.
        
        Returns:
            BargeInEvent if barge-in detected, None otherwise.
        """
        if not self._monitoring or self._triggered:
            return None
        
        # Always add to pre-roll buffer
        self._pre_roll.write(pcm16)
        
        # Run VAD
        vad_prob = self.vad.predict_int16(pcm16)
        is_speech = vad_prob >= self.config.vad_threshold
        
        self._frame_count += 1
        
        if is_speech:
            self._speech_frames += 1
            self._silence_frames = 0
            
            # Check for sustained speech (barge-in trigger)
            if self._speech_frames >= self._sustained_frames:
                self._triggered = True
                
                # Capture pre-roll + this frame as start of utterance
                utterance_audio = self._pre_roll.read_all() + pcm16
                self._utterance_buffer.extend(utterance_audio)
                self._utterance_frames = len(utterance_audio) // (self.config.sample_rate * self.config.frame_ms // 1000 * 2)
                
                event = BargeInEvent(
                    audio=bytes(self._utterance_buffer),
                    trigger_time_ms=self._frame_count * self.config.frame_ms,
                    vad_prob=vad_prob,
                )
                
                logger.info(f"Barge-in detected at {event.trigger_time_ms:.0f}ms (vad={vad_prob:.2f})")
                
                if self.on_barge_in:
                    try:
                        self.on_barge_in(event)
                    except Exception as e:
                        logger.error(f"Barge-in callback error: {e}")
                
                return event
        else:
            self._silence_frames += 1
            self._speech_frames = 0
        
        return None
    
    def process_utterance_frame(self, pcm16: bytes) -> Optional[bytes]:
        """Process frame after barge-in triggered (capture full utterance).
        
        Returns:
            Complete utterance audio when endpoint detected, None otherwise.
        """
        if not self._triggered:
            return None
        
        # Add to utterance buffer
        self._utterance_buffer.extend(pcm16)
        self._utterance_frames += 1
        
        # Run VAD for endpoint detection
        vad_prob = self.vad.predict_int16(pcm16)
        is_speech = vad_prob >= self.config.vad_threshold
        
        if is_speech:
            self._silence_frames = 0
        else:
            self._silence_frames += 1
        
        # Check for endpoint (sustained silence)
        if self._silence_frames >= self._endpoint_frames:
            logger.info("Utterance endpoint detected")
            return self._finalize_utterance()
        
        # Check max length
        if self._utterance_frames >= self._max_frames:
            logger.warning("Max utterance length reached")
            return self._finalize_utterance()
        
        return None
    
    def _finalize_utterance(self) -> bytes:
        """Finalize and return complete utterance."""
        audio = bytes(self._utterance_buffer)
        self._utterance_buffer.clear()
        self._triggered = False
        self._monitoring = False
        
        if self.on_utterance_end:
            try:
                self.on_utterance_end(audio)
            except Exception as e:
                logger.error(f"Utterance end callback error: {e}")
        
        return audio
    
    def cancel(self) -> None:
        """Cancel current detection (e.g., TTS stopped externally)."""
        self._monitoring = False
        self._triggered = False
        self._utterance_buffer.clear()
        logger.debug("Barge-in detection cancelled")
    
    @property
    def is_monitoring(self) -> bool:
        return self._monitoring
    
    @property
    def is_triggered(self) -> bool:
        return self._triggered
    
    @property
    def pre_roll_duration_ms(self) -> float:
        return self._pre_roll.duration_ms