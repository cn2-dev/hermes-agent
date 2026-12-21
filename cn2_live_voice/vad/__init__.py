"""VAD (Voice Activity Detection) module for CN2 Live Voice."""

from .silero_onnx import SileroVAD, SileroVADStreaming, create_silero_vad

__all__ = [
    "SileroVAD",
    "SileroVADStreaming",
    "create_silero_vad",
]