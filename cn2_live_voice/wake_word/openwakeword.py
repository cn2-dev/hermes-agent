"""Wake-word detection using openWakeWord (hey_cn2.onnx).

$0 local wake-word detection — runs on CPU/GPU via ONNX Runtime.
Zero cloud dependency.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional, Callable, List
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger(__name__)

try:
    import openwakeword
    from openwakeword.model import Model
    OPENWAKEWORD_AVAILABLE = True
except ImportError:
    OPENWAKEWORD_AVAILABLE = False
    logger.warning("openwakeword not installed. Install with: pip install openwakeword")


@dataclass
class OpenWakeWordConfig:
    """Configuration for openWakeWord detector."""
    model_path: str = "hey_cn2.onnx"
    threshold: float = 0.5
    chunk_size: int = 1280  # 80ms at 16kHz (1280 samples)
    sample_rate: int = 16000
    channels: int = 1
    debounce_seconds: float = 2.0  # Prevent rapid re-triggers
    inference_framework: str = "onnx"
    

class OpenWakeWordDetector:
    """Wake-word detector using openWakeWord (hey_cn2.onnx).
    
    Runs 100% locally via ONNX Runtime (CPU/GPU).
    Zero cloud dependency.
    """
    
    def __init__(
        self,
        config: Optional[dict] = None,
        on_detection: Optional[Callable[[str, float], None]] = None,
    ):
        self.config = config or {}
        self.on_detection = config.get("on_detection") if isinstance(config, dict) else None
        if on_detection:
            self.on_detection = on_detection
            
        self.model_path = config.get("model_path", "hey_cn2.onnx") if isinstance(config, dict) else "hey_cn2.onnx"
        self.threshold = config.get("threshold", 0.5) if isinstance(config, dict) else 0.5
        self.chunk_size = config.get("chunk_size", 1280) if isinstance(config, dict) else 1280
        self.sample_rate = config.get("sample_rate", 16000) if isinstance(config, dict) else 16000
        self.channels = config.get("channels", 1) if isinstance(config, dict) else 1
        self.debounce_seconds = config.get("debounce_seconds", 2.0) if isinstance(config, dict) else 2.0
        self.inference_framework = config.get("inference_framework", "onnx") if isinstance(config, dict) else "onnx"
        
        self.model = None
        self._running = False
        self._last_detection = 0
        self._audio_buffer = []
        
    def load_model(self) -> bool:
        """Load the wake-word model."""
        if not OPENWAKEWORD_AVAILABLE:
            logger.error("openwakeword not available. Install with: pip install openwakeword")
            return False
        
        # Resolve model path
        model_path = self._resolve_model_path()
        if not model_path:
            logger.error(f"Wake-word model not found: {self.model_path}")
            return False
        
        try:
            self.model = Model(
                wakeword_models=[str(model_path)],
                inference_framework=self.inference_framework,
                channels=1,
                sample_rate=16000,
                chunk_size=1280,
            )
            logger.info(f"Loaded wake-word model: {model_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to load wake-word model: {e}")
            return False
    
    def _resolve_model_path(self) -> Optional[Path]:
        """Resolve model path from various possible locations."""
        from ..config import get_config
        
        cn2_config = get_config()
        
        # Try explicit path first
        model_path = Path(self.model_path)
        if model_path.is_absolute() and model_path.exists():
            return model_path
        
        # Search in common locations
        search_paths = [
            cn2_config.models_dir / self.model_path,
            Path.home() / ".cn2" / "models" / self.model_path,
            Path("/usr/local/share/cn2/models") / self.model_path,
            Path("/opt/cn2/models") / self.model_path,
        ]
        
        for p in search_paths:
            if p.exists():
                return p
        
        return None
    
    def predict(self, audio_chunk: np.ndarray) -> dict:
        """Run wake-word prediction on audio chunk.
        
        Args:
            audio_chunk: Float32 audio, shape (chunk_size,) or (1, chunk_size), range [-1, 1]
            
        Returns:
            Dict of model_name -> confidence score
        """
        if self.model is None:
            return {}
        
        try:
            # Ensure correct shape
            if audio_chunk.ndim == 1:
                audio_chunk = audio_chunk.reshape(1, -1)
            
            # openWakeWord expects exactly chunk_size samples
            if audio_chunk.shape[1] != self.chunk_size:
                logger.warning(f"Expected chunk size {self.chunk_size}, got {audio_chunk.shape[1]}")
                return {}
            
            # Run inference
            prediction = self.model.predict(audio_chunk)
            return prediction
        except Exception as e:
            logger.error(f"Wake-word prediction error: {e}")
            return {}
    
    def predict_int16(self, pcm16: bytes) -> dict:
        """Predict from int16 PCM bytes (80ms = 1280 samples @ 16kHz)."""
        # Convert to float32
        audio = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
        return self.predict(audio)
    
    def check_detection(self, prediction: dict) -> tuple[bool, str, float]:
        """Check if any wake-word was detected.
        
        Returns:
            (detected, model_name, confidence)
        """
        now = time.time()
        
        for model_name, score in prediction.items():
            if score >= 0.5:  # Default threshold
                # Debounce
                if now - self._last_detection < 2.0:
                    continue
                self._last_detection = now
                return True, model_name, score
        
        return False, "", 0.0


import time
from typing import Optional, Callable
from pathlib import Path
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


def create_openwakeword_detector(config: Optional[dict] = None, on_detection: Optional[Callable[[str, float], None]] = None) -> Optional["OpenWakeWordDetector"]:
    """Factory function to create openWakeWord detector."""
    if not OPENWAKEWORD_AVAILABLE:
        logger.warning("openwakeword not available. Install with: pip install openwakeword")
        return None
    
    detector = OpenWakeWordDetector(config, on_detection)
    if detector.load_model():
        return detector
    return None