"""CN2 Live Voice Session — High-level session management for agent integration.

Manages the complete live voice conversation flow with offline-first stack.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from typing import Callable, Optional

from .config import CN2LiveVoiceConfig, LiveVoiceMode, get_config
from .stt import get_stt_provider, STTProvider, Transcript
from .tts import get_tts_provider, TTSProvider, TTSRequest
from .barge_in import BargeInDetector, BargeInConfig, BargeInEvent
from .vad import SileroVAD
from .wake_word import create_openwakeword_detector, OpenWakeWordDetector

logger = logging.getLogger(__name__)


@dataclass
class LiveVoiceSession:
    """High-level live voice session for agent use."""
    
    session_id: str
    mode: LiveVoiceMode
    stt: STTProvider
    tts: TTSProvider
    vad: SileroVAD
    barge_in: BargeInDetector
    wake_word: Optional[OpenWakeWordDetector] = None
    
    # Callbacks for agent integration
    on_transcript: Optional[Callable[[Transcript], None]] = None
    on_tool_call: Optional[Callable[[str, dict], dict]] = None
    on_error: Optional[Callable[[str], None]] = None
    on_wake_word: Optional[Callable[[str, float], None]] = None
    
    # State
    _active: bool = True
    _conversation_history: list[dict] = field(default_factory=list)
    _tts_playing: bool = False
    _wake_word_active: bool = False
    
    async def start(self) -> None:
        """Start the session (providers already started by gateway)."""
        # Register transcript callback
        self.stt.on_transcript(self._handle_transcript)
        
        # Register TTS callback
        self.tts.on_audio_chunk(self._handle_tts_chunk)
        
        # Initialize wake-word detector if not already created
        if self.wake_word is None:
            self.wake_word = create_openwakeword_detector(
                config={"on_detection": self._on_wake_word},
                on_detection=self._on_wake_word_callback
            )
        
        logger.info(f"Live voice session {self.session_id} started in {self.mode.value} mode")
    
    async def stop(self) -> None:
        """Stop the session."""
        self._active = False
        self.barge_in.cancel()
        if self.wake_word:
            self.wake_word._running = False
        logger.info(f"Live voice session {self.session_id} stopped")
    
    async def speak(self, text: str, voice: Optional[str] = None) -> None:
        """Speak text via TTS (with barge-in support)."""
        if not self._active:
            return
        
        self._tts_playing = True
        self.barge_in.start_monitoring()
        
        request = TTSRequest(text=text, voice=voice)
        await self.tts.synthesize_and_play(request)
        
        self.barge_in.stop_monitoring()
        self._tts_playing = False
    
    async def listen_for_command(self, timeout: float = 30.0) -> Optional[str]:
        """Listen for a voice command (waits for final transcript).
        
        Returns the recognized text or None if timeout.
        """
        if not self._active:
            return None
        
        # This would need a more sophisticated implementation
        # For now, return None - the agent should use on_transcript callback
        return None
    
    def _handle_transcript(self, transcript: Transcript) -> None:
        """Handle incoming transcript from STT."""
        if transcript.is_final and transcript.text.strip():
            self._conversation_history.append({
                "role": "user",
                "content": transcript.text,
                "timestamp": transcript.end_time,
            })
        
        if self.on_transcript:
            try:
                self.on_transcript(transcript)
            except Exception as e:
                logger.error(f"Transcript callback error: {e}")
    
    def _handle_tts_chunk(self, chunk) -> None:
        """Handle TTS audio chunk (for visualization)."""
        # Could emit to HUD for waveform
        pass
    
    def _on_wake_word_callback(self, model_name: str, confidence: float) -> None:
        """Internal callback from wake-word detector."""
        self._on_wake_word(model_name, confidence)
    
    def _on_wake_word(self, model_name: str, confidence: float) -> None:
        """Callback when wake-word is detected."""
        logger.info(f"Wake-word detected: {model_name} (confidence: {confidence:.2f})")
        self._wake_word_active = True
        if self.on_wake_word:
            try:
                self.on_wake_word(model_name, confidence)
            except Exception as e:
                logger.error(f"Wake-word callback error: {e}")
    
    async def listen_for_wake_word(self) -> None:
        """Start listening for wake-word (runs continuously)."""
        if not self.wake_word:
            logger.warning("Wake-word detector not initialized")
            return
        
        self._wake_word_active = True
        logger.info("Listening for wake-word 'Hey CN2'...")
        
        # This would be called by the session manager to start the wake-word loop
        # The actual audio capture loop would be in the session manager
        pass
    
    def stop_wake_word(self) -> None:
        """Stop listening for wake-word."""
        self._wake_word_active = False
        if self.wake_word:
            self.wake_word._running = False
    
    async def execute_tool(self, tool_name: str, args: dict) -> dict:
        """Execute a tool asynchronously during live conversation."""
        if not self._active:
            return {"error": "Session not active"}
        
        # This enables async tool execution while talking
        # The actual implementation would be in the gateway
        return {"error": f"Tool {tool_name} not implemented in session"}
    
    @property
    def is_active(self) -> bool:
        return self._active
    
    @property
    def is_tts_playing(self) -> bool:
        return self._tts_playing


class LiveVoiceSessionManager:
    """Manages multiple live voice sessions."""
    
    def __init__(self, config: Optional[CN2LiveVoiceConfig] = None):
        self.config = config or get_config()
        self._sessions: dict[str, LiveVoiceSession] = {}
        self._tool_handlers: dict[str, Callable] = {}
        
        # Register built-in tool handlers
        self._register_builtin_tools()
    
    def _register_builtin_tools(self) -> None:
        """Register built-in tools available during live voice."""
        # These would be wired to the actual tool implementations
        self._tool_handlers = {
            "inspect_ui_tree": self._tool_inspect_ui_tree,
            "click_element": self._tool_click_element,
            "type_text": self._tool_type_text,
            "scroll": self._tool_scroll,
            "launch_app": self._tool_launch_app,
            "hotkey": self._tool_hotkey,
            "capture_screen": self._tool_capture_screen,
            "run_build": self._tool_run_build,
        }
    
    async def _tool_inspect_ui_tree(self, args: dict) -> dict:
        return {"status": "ok", "data": "inspect_ui_tree_not_implemented"}
    
    async def _tool_click_element(self, args: dict) -> dict:
        return {"status": "ok", "data": "click_element_not_implemented"}
    
    async def _tool_type_text(self, args: dict) -> dict:
        return {"status": "ok", "data": "type_text_not_implemented"}
    
    async def _tool_scroll(self, args: dict) -> dict:
        return {"status": "ok", "data": "scroll_not_implemented"}
    
    async def _tool_launch_app(self, args: dict) -> dict:
        return {"status": "ok", "data": "launch_app_not_implemented"}
    
    async def _tool_hotkey(self, args: dict) -> dict:
        return {"status": "ok", "data": "hotkey_not_implemented"}
    
    async def _tool_capture_screen(self, args: dict) -> dict:
        return {"status": "ok", "data": "capture_screen_not_implemented"}
    
    async def _tool_run_build(self, args: dict) -> dict:
        return {"status": "ok", "data": "run_build_not_implemented"}
    
    def get_tool_handler(self, name: str):
        """Get tool handler by name."""
        return self._tool_handlers.get(name)
    
    async def create_session(
        self,
        mode: LiveVoiceMode = LiveVoiceMode.OFFLINE_LOCAL,
        on_transcript: Optional[Callable[[Transcript], None]] = None,
        on_tool_call: Optional[Callable[[str, dict], dict]] = None,
    ) -> LiveVoiceSession:
        """Create a new live voice session.
        
        Creates providers based on the configured mode.
        """
        session_id = str(uuid.uuid4())[:8]
        
        # Determine actual mode (OFFLINE_LOCAL is hard default)
        actual_mode = mode
        if mode == LiveVoiceMode.AUTO:
            # Hard default is OFFLINE_LOCAL - never auto-fallback to cloud
            actual_mode = LiveVoiceMode.OFFLINE_LOCAL
        
        # Create STT provider
        if actual_mode == LiveVoiceMode.OFFLINE_LOCAL:
            stt = get_stt_provider("faster_whisper", {
                "model": self.config.offline_stt.model,
                "device": self.config.offline_stt.device,
                "compute_type": self.config.offline_stt.compute_type,
                "language": self.config.offline_stt.language,
                "vad_threshold": self.config.offline_stt.vad_threshold,
            })
        else:
            # GEMINI_LIVE would be implemented here if user explicitly opted in
            stt = get_stt_provider("faster_whisper", {
                "model": self.config.offline_stt.model,
                "device": self.config.offline_stt.device,
                "compute_type": self.config.offline_stt.compute_type,
                "language": self.config.offline_stt.language,
                "vad_threshold": self.config.offline_stt.vad_threshold,
            })
        
        # Create TTS provider
        tts_name = self.config.offline_tts.primary
        if tts_name == "kokoro":
            tts = get_tts_provider("kokoro", {
                "model_path": self.config.offline_tts.kokoro.model_path,
                "voices_path": self.config.offline_tts.kokoro.voices_path,
                "voice": self.config.offline_tts.kokoro.voice,
                "speed": self.config.offline_tts.kokoro.speed,
                "language": self.config.offline_tts.kokoro.language,
            })
        elif tts_name == "piper":
            tts = get_tts_provider("piper", {
                "model_path": self.config.offline_tts.piper.model_path,
                "speaker_id": self.config.offline_tts.piper.speaker_id,
                "length_scale": self.config.offline_tts.piper.length_scale,
                "noise_scale": self.config.offline_tts.piper.noise_scale,
                "noise_w": self.config.offline_tts.piper.noise_w,
            })
        else:
            # Default to kokoro
            tts = get_tts_provider("kokoro", {
                "voice": self.config.offline_tts.kokoro.voice,
            })
        
        # Create VAD
        vad = SileroVAD(threshold=self.config.audio.vad_threshold)
        
        # Create barge-in detector
        barge_config = BargeInConfig(
            enabled=self.config.barge_in.enabled,
            pre_roll_ms=self.config.barge_in.pre_roll_ms,
            vad_threshold=self.config.barge_in.vad_threshold,
            sustained_ms=self.config.barge_in.sustained_ms,
            endpoint_silence_ms=self.config.barge_in.endpoint_silence_ms,
            max_utterance_ms=self.config.barge_in.max_utterance_ms,
            sample_rate=self.config.audio.sample_rate,
            frame_ms=self.config.audio.frame_ms,
        )
        
        barge_in = BargeInDetector(
            config=barge_config,
            vad=SileroVAD(threshold=self.config.audio.vad_threshold),
            on_barge_in=self._on_barge_in,
            on_utterance_end=lambda audio: self._on_utterance_end(session_id, audio),
        )
        
        # Create wake-word detector
        wake_word = create_openwakeword_detector(
            config={
                "model_path": "hey_cn2.onnx",
                "threshold": 0.5,
                "chunk_size": 1280,
                "sample_rate": 16000,
                "channels": 1,
                "debounce_seconds": 2.0,
            },
            on_detection=None  # Will be set via session callback
        )
        
        session = LiveVoiceSession(
            session_id=session_id,
            mode=actual_mode,
            stt=stt,
            tts=tts,
            vad=SileroVAD(threshold=self.config.audio.vad_threshold),
            barge_in=barge_in,
            wake_word=wake_word,
            on_transcript=on_transcript,
            on_tool_call=on_tool_call,
        )
        
        # Start providers
        await stt.start()
        await tts.start()
        
        self._sessions[session_id] = session
        return session
    
    def _on_barge_in(self, event: BargeInEvent) -> None:
        """Callback when barge-in detected."""
        # The session will handle stopping TTS
        logger.info(f"Barge-in: {event.trigger_time_ms:.0f}ms, vad={event.vad_prob:.2f}")
    
    def _on_utterance_end(self, session_id: str, audio: bytes) -> None:
        """Callback when utterance capture completes after barge-in."""
        session = self._sessions.get(session_id)
        if not session:
            return
        
        # Send captured utterance to STT
        asyncio.create_task(session.stt.push_audio(audio))
    
    async def execute_tool(self, session_id: str, tool_name: str, args: dict) -> dict:
        """Execute a tool asynchronously during live voice."""
        handler = self._tool_handlers.get(tool_name)
        if not handler:
            return {"error": f"Tool not found: {tool_name}"}
        
        try:
            result = await handler(args)
            return {"result": result}
        except Exception as e:
            return {"error": str(e)}
    
    def get_session(self, session_id: str) -> Optional[LiveVoiceSession]:
        """Get session by ID."""
        return self._sessions.get(session_id)
    
    def list_sessions(self) -> list[LiveVoiceSession]:
        """List all active sessions."""
        return list(self._sessions.values())
    
    async def close_session(self, session_id: str) -> None:
        """Close and clean up a session."""
        session = self._sessions.pop(session_id, None)
        if session:
            await session.stop()


# Global session manager
_session_manager: Optional[LiveVoiceSessionManager] = None


def get_session_manager() -> LiveVoiceSessionManager:
    """Get global session manager."""
    global _session_manager
    if _session_manager is None:
        _session_manager = LiveVoiceSessionManager()
    return _session_manager


async def start_live_voice(config: Optional[CN2LiveVoiceConfig] = None) -> LiveVoiceSessionManager:
    """Start the live voice system."""
    global _session_manager
    _session_manager = LiveVoiceSessionManager(config)
    return _session_manager


async def stop_live_voice() -> None:
    """Stop the live voice system."""
    global _session_manager
    if _session_manager:
        for session in list(_session_manager._sessions.values()):
            await session.stop()
        _session_manager = None