#!/usr/bin/env python3
"""Wake Word Detection - 'Hey CN2' using openWakeWord."""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
import time
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Callable, List
from collections import deque

import numpy as np

try:
    import openwakeword
    from openwakeword.model import Model
    OPENWAKEWORD_AVAILABLE = True
except ImportError:
    OPENWAKEWORD_AVAILABLE = False
    print("Warning: openwakeword not installed. Install with: pip install openwakeword", file=sys.stderr)

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False
    print("Warning: sounddevice not installed. Install with: pip install sounddevice", file=sys.stderr)


@dataclass
class WakeWordConfig:
    """Configuration for wake-word detection."""
    model_path: str = "hey_cn2.onnx"
    threshold: float = 0.5
    chunk_size: int = 1280  # 80ms at 16kHz
    sample_rate: int = 16000
    channels: int = 1
    debounce_seconds: float = 2.0  # Prevent rapid re-triggers
    vad_threshold: float = 0.5  # Voice activity detection


@dataclass
class WakeWordResult:
    """Result of wake-word detection."""
    detected: bool
    confidence: float
    timestamp: float
    model_name: str


class WakeWordDetector:
    """Wake-word detector using openWakeWord."""
    
    def __init__(self, config: WakeWordConfig, callback: Optional[Callable[[WakeWordResult], None]] = None):
        self.config = config
        self.callback = callback
        self.model = None
        self._running = False
        self._last_detection = 0
        self._audio_buffer = deque(maxlen=16000)  # 1 second buffer
        
    def load_model(self) -> bool:
        """Load the wake-word model."""
        if not OPENWAKEWORD_AVAILABLE:
            print("Error: openwakeword not available")
            return False
        
        model_path = Path(self.config.model_path)
        if not model_path.exists():
            # Try to find in common locations
            search_paths = [
                Path.home() / ".cn2" / "models" / self.config.model_path,
                Path("/usr/local/share/cn2/models") / self.config.model_path,
                Path("/opt/cn2/models") / self.config.model_path,
            ]
            for p in search_paths:
                if p.exists():
                    model_path = p
                    break
            else:
                print(f"Model not found: {self.config.model_path}")
                print("Download from: https://github.com/dscripka/openWakeWord/releases")
                return False
        
        try:
            self.model = Model(
                wakeword_models=[str(model_path)],
                inference_framework="onnx",
                channels=self.config.channels,
                sample_rate=self.config.sample_rate,
                chunk_size=self.config.chunk_size,
            )
            print(f"Loaded wake-word model: {model_path}")
            return True
        except Exception as e:
            print(f"Failed to load model: {e}")
            return False
    
    def predict(self, audio_chunk: np.ndarray) -> List[WakeWordResult]:
        """Run wake-word prediction on audio chunk."""
        if self.model is None:
            return []
        
        results = []
        try:
            prediction = self.model.predict(audio_chunk)
            for model_name, score in prediction.items():
                detected = score >= self.config.threshold
                now = time.time()
                
                # Debounce
                if detected and (now - self._last_detection) < self.config.debounce_seconds:
                    detected = False
                
                if detected:
                    self._last_detection = now
                
                results.append(WakeWordResult(
                    detected=detected,
                    confidence=float(score),
                    timestamp=now,
                    model_name=model_name
                ))
        except Exception as e:
            print(f"Prediction error: {e}")
        
        return results
    
    def process_audio_stream(self, audio_data: bytes) -> List[WakeWordResult]:
        """Process raw audio bytes."""
        # Convert to float32 numpy array
        audio_chunk = np.frombuffer(audio_data, dtype=np.int16).astype(np.float32) / 32768.0
        
        # Ensure correct chunk size
        if len(audio_chunk) != self.config.chunk_size:
            # Pad or truncate
            if len(audio_chunk) < self.config.chunk_size:
                audio_chunk = np.pad(audio_chunk, (0, self.config.chunk_size - len(audio_chunk)))
            else:
                audio_chunk = audio_chunk[:self.config.chunk_size]
        
        return self.predict(audio_chunk)


class WakeWordService:
    """High-level wake-word service with audio I/O."""
    
    def __init__(self, config: WakeWordConfig):
        self.config = config
        self.detector = WakeWordDetector(config)
        self._stream = None
        self._running = False
        self._callbacks: List[Callable[[WakeWordResult], None]] = []
    
    def add_callback(self, callback: Callable[[WakeWordResult], None]):
        """Add a callback for wake-word detections."""
        self._callbacks.append(callback)
    
    def start(self) -> bool:
        """Start the wake-word service."""
        if not self.detector.load_model():
            return False
        
        if not SOUNDDEVICE_AVAILABLE:
            print("Error: sounddevice not available")
            return False
        
        try:
            self._stream = sd.InputStream(
                samplerate=self.config.sample_rate,
                channels=self.config.channels,
                dtype='int16',
                blocksize=self.config.chunk_size,
                callback=self._audio_callback,
            )
            self._stream.start()
            self._running = True
            print(f"Wake-word service started (threshold: {self.config.threshold})")
            return True
        except Exception as e:
            print(f"Failed to start audio stream: {e}")
            return False
    
    def stop(self):
        """Stop the wake-word service."""
        self._running = False
        if self._stream:
            self._stream.stop()
            self._stream.close()
            self._stream = None
        print("Wake-word service stopped")
    
    def _audio_callback(self, indata, frames, time_info, status):
        """Sounddevice audio callback."""
        if not self._running:
            return
        
        if status:
            print(f"Audio status: {status}")
        
        # Convert to bytes
        audio_bytes = indata.tobytes()
        results = self.detector.process_audio_stream(audio_bytes)
        
        for result in results:
            if result.detected:
                print(f"\n🎤 Wake-word detected! Confidence: {result.confidence:.2f}")
                for cb in self._callbacks:
                    try:
                        cb(result)
                    except Exception as e:
                        print(f"Callback error: {e}")


def test_wake_word(config: WakeWordConfig, duration: int = 10) -> bool:
    """Test wake-word detection for a duration."""
    print(f"Testing wake-word for {duration} seconds...")
    print("Say 'Hey CN2' to test detection")
    
    service = WakeWordService(config)
    
    def on_detected(result: WakeWordResult):
        print(f"✅ Detected! Confidence: {result.confidence:.3f}")
    
    service.add_callback(on_detected)
    
    if not service.start():
        return False
    
    try:
        time.sleep(duration)
    except KeyboardInterrupt:
        pass
    finally:
        service.stop()
    
    return True


def list_audio_devices():
    """List available audio input devices."""
    if not SOUNDDEVICE_AVAILABLE:
        print("sounddevice not available")
        return
    
    print("\nAvailable audio input devices:")
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if dev['max_input_channels'] > 0:
            default = " (DEFAULT)" if i == sd.default.device[0] else ""
            print(f"  [{i}] {dev['name']}{default} - {dev['max_input_channels']} ch @ {dev['default_samplerate']}Hz")


def main():
    parser = argparse.ArgumentParser(description="CN2 Wake Word Detection")
    parser.add_argument("--model", default="hey_cn2.onnx", help="Wake-word model path")
    parser.add_argument("--threshold", type=float, default=0.5, help="Detection threshold")
    parser.add_argument("--device", type=int, help="Audio device index")
    parser.add_argument("--test", type=int, default=10, help="Test duration in seconds")
    parser.add_argument("--list-devices", action="store_true", help="List audio devices")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    args = parser.parse_args()
    
    if args.list_devices:
        list_audio_devices()
        return
    
    config = WakeWordConfig(
        model_path=args.model,
        threshold=args.threshold,
    )
    
    if args.test > 0:
        success = test_wake_word(config, args.test)
        sys.exit(0 if success else 1)
    else:
        # Run continuously
        config = WakeWordConfig(model_path=args.model, threshold=args.threshold)
        service = WakeWordService(config)
        
        def on_detected(result):
            print(f"🎯 Wake-word detected! ({result.confidence:.2f})")
            # In real implementation, this would trigger CN2 voice mode
        
        service.add_callback(on_detected)
        
        if service.start():
            print("Wake-word service running. Press Ctrl+C to stop.")
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
            finally:
                service.stop()


if __name__ == "__main__":
    main()