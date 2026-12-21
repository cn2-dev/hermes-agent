"""Wake-word detection for CN2 Live Voice.

Supports:
- openWakeWord (hey_cn2.onnx) - primary
- Porcupine (optional, if API key available)
"""

from __future__ import annotations

from .openwakeword import OpenWakeWordDetector, OpenWakeWordConfig, create_openwakeword_detector

__all__ = [
    "OpenWakeWordDetector",
    "OpenWakeWordConfig",
    "create_openwakeword_detector",
]