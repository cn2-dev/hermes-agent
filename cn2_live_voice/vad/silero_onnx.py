"""Silero VAD (Voice Activity Detection) via ONNX Runtime.

$0 local VAD — runs on CPU/GPU via ONNX Runtime.
Zero cloud dependency.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# Silero VAD constants
SAMPLE_RATE = 16000
FRAME_SIZE = 512  # 32ms frames (Silero expects 512 samples @ 16kHz)


class SileroVAD:
    """Silero VAD wrapper using ONNX Runtime.
    
    Runs 100% locally via ONNX Runtime (CPU/GPU).
    Zero cloud dependency.
    """
    
    def __init__(
        self,
        model_path: Optional[str] = None,
        threshold: float = 0.5,
        min_speech_duration_ms: int = 250,
        min_silence_duration_ms: int = 100,
        speech_pad_ms: int = 30,
    ):
        self.threshold = threshold
        self.min_speech_frames = min_speech_duration_ms // 32  # 32ms frames
        self.min_silence_frames = min_silence_duration_ms // 32
        self.speech_pad_frames = speech_pad_ms // 32
        
        self._session = None
        self._input_name = None
        self._output_name = None
        self._h = None
        self._c = None
        self._sr = None
        
        # State for streaming
        self._speech_frames = 0
        self._silence_frames = 0
        self._triggered = False
        self._buffer = []
        
        # Load model
        self._load_model(model_path)
    
    def _load_model(self, model_path: Optional[str] = None) -> None:
        """Load Silero VAD ONNX model."""
        try:
            import onnxruntime as ort
        except ImportError:
            raise RuntimeError(
                "onnxruntime not installed. Install with: pip install onnxruntime-gpu"
            )
        
        # Default model path
        if model_path is None:
            from ..config import get_config
            cn2_config = get_config()
            model_path = cn2_config.models_dir / "silero_vad.onnx"
        
        model_path = Path(model_path)
        if not model_path.exists():
            # Try to download
            model_path = self._download_model(model_path)
        
        if not model_path.exists():
            raise FileNotFoundError(f"Silero VAD model not found at {model_path}")
        
        # Create ONNX Runtime session
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        self._session = ort.InferenceSession(str(model_path), providers=providers)
        
        self._input_name = self._session.get_inputs()[0].name
        self._output_name = self._session.get_outputs()[0].name
        
        # Initialize hidden states
        self.reset_states()
        
        logger.info(f"Loaded Silero VAD from {model_path} on {self._session.get_providers()[0]}")
    
    def _download_model(self, target_path: Path) -> Path:
        """Download Silero VAD model from GitHub."""
        import urllib.request
        
        target_path.parent.mkdir(parents=True, exist_ok=True)
        
        url = "https://github.com/snakers4/silero-vad/raw/master/files/silero_vad.onnx"
        logger.info(f"Downloading Silero VAD model from {url}")
        
        try:
            urllib.request.urlretrieve(url, target_path)
            logger.info(f"Downloaded Silero VAD to {target_path}")
        except Exception as e:
            logger.error(f"Failed to download Silero VAD: {e}")
            raise
        
        return target_path
    
    def reset_states(self) -> None:
        """Reset internal RNN states."""
        self._h = np.zeros((2, 1, 128), dtype=np.float32)
        self._c = np.zeros((2, 1, 128), dtype=np.float32)
        self._sr = np.array([SAMPLE_RATE], dtype=np.int64)
        
        # Reset streaming state
        self._speech_frames = 0
        self._silence_frames = 0
        self._triggered = False
        self._buffer = []
    
    def predict(self, audio: np.ndarray) -> float:
        """Predict speech probability for a single frame.
        
        Args:
            audio: Float32 audio, shape (512,) or (1, 512), range [-1, 1]
            
        Returns:
            Speech probability [0, 1]
        """
        # Ensure correct shape
        if audio.ndim == 1:
            audio = audio.reshape(1, -1)
        
        # Silero expects exactly 512 samples
        if audio.shape[1] != FRAME_SIZE:
            raise ValueError(f"Expected {FRAME_SIZE} samples, got {audio.shape[1]}")
        
        # Run inference
        ort_inputs = {
            self._input_name: audio,
            "h": self._h,
            "c": self._c,
            "sr": self._sr,
        }
        
        ort_outs = self._session.run([self._output_name], ort_inputs)
        
        # Update states
        self._h = ort_outs[1]
        self._c = ort_outs[2]
        
        # Return speech probability
        return float(ort_outs[0][0, 0])
    
    def predict_int16(self, pcm16: bytes) -> float:
        """Predict from int16 PCM bytes (30ms = 480 samples @ 16kHz).
        
        We buffer to accumulate 512 samples for Silero.
        """
        # Convert to float32
        audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Buffer management for 30ms -> 32ms conversion
        self._buffer.extend(audio)
        
        probs = []
        # Process 512-sample chunks
        while len(self._buffer) >= FRAME_SIZE:
            frame = np.array(self._buffer[:FRAME_SIZE], dtype=np.float32)
            self._buffer = self._buffer[FRAME_SIZE:]
            prob = self.predict(frame)
            probs.append(prob)
        
        # Return average of processed frames, or last known prob
        if probs:
            return sum(probs) / len(probs)
        return 0.0
    
    def process_frame_vad(self, pcm16: bytes) -> tuple[float, bool]:
        """Process a 30ms frame and return (prob, is_speech_started).
        
        Implements the Silero VAD state machine for speech segment detection.
        """
        prob = self.predict_int16(pcm16)
        is_speech = prob >= self.threshold
        
        if is_speech:
            self._speech_frames += 1
            self._silence_frames = 0
            
            # Speech started
            if not self._triggered and self._speech_frames >= self.min_speech_frames:
                self._triggered = True
                return prob, True
        else:
            self._silence_frames += 1
            
            # Speech ended
            if self._triggered and self._silence_frames >= self.min_silence_frames:
                self._triggered = False
                self._speech_frames = 0
                return prob, False  # False indicates speech ended
        
        return prob, self._triggered
    
    def is_speech_active(self) -> bool:
        """Check if currently in a speech segment."""
        return self._triggered


class SileroVADStreaming:
    """Streaming wrapper for Silero VAD with 30ms frame handling."""
    
    def __init__(self, vad: SileroVAD, frame_ms: int = 30):
        self.vad = vad
        self.frame_ms = frame_ms
        self.sample_rate = SAMPLE_RATE
        self.frame_size = int(SAMPLE_RATE * frame_ms / 1000)  # 480 for 30ms
        self._buffer = np.array([], dtype=np.float32)
    
    def process(self, pcm16: bytes) -> float:
        """Process 30ms PCM16 frame, return speech probability."""
        # Convert to float32
        audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Accumulate buffer
        self._buffer = np.concatenate([self._buffer, audio])
        
        probs = []
        # Process 512-sample chunks
        while len(self._buffer) >= FRAME_SIZE:
            frame = self._buffer[:FRAME_SIZE]
            self._buffer = self._buffer[FRAME_SIZE:]
            prob = self.vad.predict(frame)
            probs.append(prob)
        
        return probs[-1] if probs else 0.0


def create_silero_vad(config: Optional[dict] = None) -> SileroVAD:
    """Factory function to create Silero VAD from config."""
    config = config or {}
    return SileroVAD(
        model_path=config.get("model_path"),
        threshold=config.get("threshold", 0.5),
        min_speech_duration_ms=config.get("min_speech_duration_ms", 250),
        min_silence_duration_ms=config.get("min_silence_duration_ms", 100),
        speech_pad_ms=config.get("speech_pad_ms", 30),
    )