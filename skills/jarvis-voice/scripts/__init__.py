"""Jarvis Voice - CN2 Voice Pipeline Package (thin wrapper for cn2_live_voice).

This package delegates to cn2_live_voice for all voice functionality.
For backward compatibility, it re-exports the cn2_live_voice components.
"""

try:
    # New unified voice engine (cn2_live_voice)
    from cn2_live_voice import (
        CN2LiveVoiceConfig,
        LiveVoiceMode,
        LiveVoiceSession,
        LiveVoiceSessionManager,
        get_session_manager,
        start_live_voice,
        stop_live_voice,
        # Wake-word
        OpenWakeWordDetector,
        OpenWakeWordConfig,
        create_openwakeword_detector,
        SileroVAD,
        # STT
        STTManager,
        STTConfig,
        STTProvider,
        TranscriptionResult,
        AudioCapture,
        # TTS
        TTSManager,
        TTSConfig,
        TTSProvider,
        TTSRequest,
        AudioPlayer,
        # Barge-in
        BargeInDetector,
        BargeInConfig,
        BargeInEvent,
    )
    CN2_LIVE_VOICE_AVAILABLE = True
except ImportError:
    CN2_LIVE_VOICE_AVAILABLE = False
    CN2LiveVoiceConfig = None
    LiveVoiceMode = None
    LiveVoiceSession = None
    LiveVoiceSessionManager = None
    get_session_manager = None
    start_live_voice = None
    stop_live_voice = None
    OpenWakeWordDetector = None
    OpenWakeWordConfig = None
    create_openwakeword_detector = None
    SileroVAD = None
    STTManager = None
    STTConfig = None
    STTProvider = None
    TranscriptionResult = None
    AudioCapture = None
    TTSManager = None
    TTSConfig = None
    TTSProvider = None
    TTSRequest = None
    AudioPlayer = None

# For backward compatibility, also export the old jarvis-voice components
# (they now delegate to cn2_live_voice internally)
try:
    from .voice_pipeline import VoicePipeline, VoiceConfig, VoiceState
except ImportError:
    VoicePipeline = None
    VoiceConfig = None
    VoiceState = None

# Legacy exports (for code that imports from skills.jarvis-voice.scripts)
try:
    from .wake_word import WakeWordDetector, WakeWordService, WakeWordConfig, WakeWordResult
    from .stt import STTManager as LegacySTTManager, STTConfig as LegacySTTConfig, STTProvider as LegacySTTProvider, TranscriptionResult as LegacyTranscriptionResult, AudioCapture as LegacyAudioCapture
    from .tts import TTSManager as LegacyTTSManager, TTSConfig as LegacyTTSConfig, TTSProvider as LegacyTTSProvider, TTSRequest as LegacyTTSRequest, AudioPlayer as LegacyAudioPlayer
except ImportError:
    WakeWordDetector = None
    WakeWordService = None
    WakeWordConfig = None
    WakeWordResult = None
    LegacySTTManager = None
    LegacySTTConfig = None
    LegacySTTProvider = None
    LegacyTranscriptionResult = None
    LegacyAudioCapture = None
    LegacyTTSManager = None
    LegacyTTSConfig = None
    LegacyTTSProvider = None
    LegacyTTSRequest = None
    LegacyAudioPlayer = None

__all__ = [
    # New unified API (cn2_live_voice)
    "CN2LiveVoiceConfig",
    "LiveVoiceMode",
    "LiveVoiceSession",
    "LiveVoiceSessionManager",
    "get_session_manager",
    "start_live_voice",
    "stop_live_voice",
    "OpenWakeWordDetector",
    "OpenWakeWordConfig",
    "create_openwakeword_detector",
    "SileroVAD",
    "STTManager",
    "STTConfig",
    "STTProvider",
    "TranscriptionResult",
    "AudioCapture",
    "TTSManager",
    "TTSConfig",
    "TTSProvider",
    "TTSRequest",
    "AudioPlayer",
    "BargeInDetector",
    "BargeInConfig",
    "BargeInEvent",
    # Backward compatibility (jarvis-voice)
    "VoicePipeline",
    "VoiceConfig",
    "VoiceState",
    # Legacy exports
    "WakeWordDetector",
    "WakeWordService",
    "WakeWordConfig",
    "WakeWordResult",
    "LegacySTTManager",
    "LegacySTTConfig",
    "LegacySTTProvider",
    "LegacyTranscriptionResult",
    "LegacyAudioCapture",
    "LegacyTTSManager",
    "LegacyTTSConfig",
    "LegacyTTSProvider",
    "LegacyTTSRequest",
    "LegacyAudioPlayer",
]