#!/usr/bin/env python3
"""Voice Pipeline - Thin wrapper around cn2_live_voice for CN2.

This is now a thin wrapper that delegates to cn2_live_voice for all
voice functionality. The actual implementation lives in cn2_live_voice.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import signal
import sys
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, AsyncGenerator
from enum import Enum

# Import from cn2_live_voice (the single source of truth)
try:
    from cn2_live_voice import (
        CN2LiveVoiceConfig,
        LiveVoiceMode,
        LiveVoiceSession,
        LiveVoiceSessionManager,
        get_session_manager,
        start_live_voice,
        stop_live_voice,
        # Re-export components for backward compatibility
        OpenWakeWordDetector as WakeWordDetector,
        OpenWakeWordDetector as WakeWordService,  # Alias for backward compat
        OpenWakeWordConfig as WakeWordConfig,
        WakeWordResult,
        SileroVAD,
        create_openwakeword_detector,
        STTManager,
        STTConfig,
        STTProvider,
        TranscriptionResult,
        AudioCapture,
        TTSManager,
        TTSConfig,
        TTSProvider,
        TTSRequest,
        TTSChunk,
        AudioPlayer,
        BargeInDetector,
        BargeInConfig,
        BargeInEvent,
    )
    CN2_LIVE_VOICE_AVAILABLE = True
except ImportError:
    CN2_LIVE_VOICE_AVAILABLE = False
    print("Warning: cn2_live_voice not available. Install from hermes-agent.", file=sys.stderr)
    
    # Define stub classes for type checking when cn2_live_voice is not available
    class WakeWordDetector: pass
    class WakeWordService: pass
    class WakeWordConfig: pass
    class WakeWordResult: pass
    class SileroVAD: pass
    class STTManager: pass
    class STTConfig: pass
    class STTProvider: pass
    class TranscriptionResult: pass
    class AudioCapture: pass
    class TTSManager: pass
    class TTSConfig: pass
    class TTSProvider: pass
    class TTSRequest: pass
    class TTSChunk: pass
    class AudioPlayer: pass
    class BargeInDetector: pass
    class BargeInConfig: pass
    class BargeInEvent: pass


class VoiceState(Enum):
    SLEEPING = "sleeping"          # Waiting for wake-word
    LISTENING = "listening"        # Wake-word detected, STT active
    PROCESSING = "processing"      # CN2 thinking
    SPEAKING = "speaking"          # TTS playing
    INTERRUPTED = "interrupted"    # User barged in


@dataclass
class VoiceConfig:
    """Voice pipeline configuration (maps to cn2_live_voice config)."""
    # Wake-word
    wake_word_model: str = "hey_cn2.onnx"
    wake_word_threshold: float = 0.5
    # STT
    stt_provider: str = "faster_whisper"
    stt_model: str = "base"
    stt_language: str = "en"
    stt_api_key: Optional[str] = None
    # TTS
    tts_provider: str = "kokoro"
    tts_voice: str = "af_heart"
    tts_api_key: Optional[str] = None
    # CN2
    cn2_session: Optional[str] = None
    cn2_home: Optional[Path] = None
    # Audio
    sample_rate: int = 16000
    # Behavior
    auto_start: bool = True
    barge_in_enabled: bool = True
    max_conversation_turns: int = 100


class VoicePipeline:
    """Thin wrapper around cn2_live_voice for backward compatibility.
    
    This class provides the same interface as the old VoicePipeline but
    delegates all functionality to cn2_live_voice.
    """
    
    def __init__(self, config: VoiceConfig):
        if not CN2_LIVE_VOICE_AVAILABLE:
            raise RuntimeError("cn2_live_voice not available. Please install from hermes-agent.")
        
        self.config = config
        self.state = VoiceState.SLEEPING
        self.conversation_history: List[Dict[str, Any]] = []
        self.turn_count = 0
        
        # cn2_live_voice components
        self.session_manager: Optional[LiveVoiceSessionManager] = None
        self.session: Optional[Any] = None
        
        # CN2 agent
        self.cn2_agent = None
        
        # State
        self._running = False
        self._interrupt_event = asyncio.Event()
    
    async def initialize(self) -> bool:
        """Initialize cn2_live_voice."""
        print("🔧 Initializing CN2 Voice Pipeline (via cn2_live_voice)...")
        
        # Convert VoiceConfig to cn2_live_voice config
        cn2_config = CN2LiveVoiceConfig()
        cn2_config.primary_mode = LiveVoiceMode.OFFLINE_LOCAL
        
        # Apply voice config to cn2 config
        if self.config.wake_word_model:
            # Wake-word model path will be resolved by cn2_live_voice
            pass
        
        # Start cn2_live_voice
        self.session_manager = await start_live_voice(cn2_config)
        
        # Create a session
        self.session = await self.session_manager.create_session(
            mode=LiveVoiceMode.OFFLINE_LOCAL,
            on_transcript=self._on_transcript,
            on_tool_call=self._on_tool_call,
        )
        
        # Set up wake-word callback
        if self.session and self.session.wake_word:
            self.session.on_wake_word = self._on_wake_word
        
        print("✅ CN2 Voice Pipeline initialized via cn2_live_voice")
        return True
    
    def _on_wake_word(self, model_name: str, confidence: float) -> None:
        """Callback when wake-word is detected."""
        print(f"\n🎯 Wake-word detected: {model_name} (confidence: {confidence:.2f})")
        self._transition_to(VoiceState.LISTENING)
        asyncio.create_task(self._listen_and_transcribe())
    
    def _transition_to(self, new_state: VoiceState):
        old_state = self.state
        self.state = new_state
        print(f"   State: {old_state.value} → {new_state.value}")
    
    async def _on_transcript(self, transcript) -> None:
        """Handle incoming transcript from cn2_live_voice."""
        if transcript.is_final and transcript.text.strip():
            print(f"\n📝 You: {transcript.text}")
            await self._process_user_input(transcript.text)
    
    def _on_tool_call(self, tool_name: str, args: dict) -> dict:
        """Handle tool calls from CN2 agent."""
        # This would be implemented based on needs
        return {"result": "tool_not_implemented"}
    
    async def _listen_and_transcribe(self):
        """Listen for speech and transcribe using cn2_live_voice STT."""
        # The cn2_live_voice session handles STT automatically
        # We just wait for the transcript callback
        pass
    
    async def _process_user_input(self, text: str):
        """Process user input through CN2 agent."""
        print(f"\n💬 You: {text}")
        self._transition_to(VoiceState.PROCESSING)
        
        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": text,
            "timestamp": time.time(),
        })
        
        # Call CN2 agent (placeholder)
        response = await self._call_cn2_agent(text)
        
        if response:
            await self._speak_response(response)
        else:
            self._transition_to(VoiceState.SLEEPING)
    
    async def _call_cn2_agent(self, user_input: str) -> Optional[str]:
        """Call CN2 agent with user input."""
        # Placeholder: In real implementation, this would call the CN2 agent
        # For now, return a simulated response
        await asyncio.sleep(0.5)  # Simulate thinking
        
        # Simple echo for testing
        responses = {
            "hello": "Hello! How can I help you today?",
            "what time is it": f"It's {time.strftime('%I:%M %p')}.",
            "goodbye": "Goodbye! Say 'Hey CN2' if you need me again.",
        }
        
        for key, response in responses.items():
            if key in user_input.lower():
                return response
        
        return f"I heard: '{text}'. This is a placeholder response from CN2."
    
    async def _speak_response(self, text: str):
        """Speak response via cn2_live_voice TTS."""
        self._transition_to(VoiceState.SPEAKING)
        print(f"🤖 CN2: {text}")
        
        self.conversation_history.append({
            "role": "assistant",
            "content": text,
            "timestamp": time.time(),
        })
        
        try:
            if self.session:
                await self.session.speak(text)
        except Exception as e:
            print(f"TTS error: {e}")
        finally:
            if self._running:
                self._transition_to(VoiceState.SLEEPING)
    
    def interrupt(self):
        """Handle user interruption (barge-in)."""
        if self.state == VoiceState.SPEAKING:
            print("\n⚡ Interrupted by user")
            self._interrupt_event.set()
            if self.session:
                self.session.barge_in.interrupt()
            self._transition_to(VoiceState.LISTENING)
            asyncio.create_task(self._listen_and_transcribe())
    
    async def run(self):
        """Main voice pipeline loop."""
        self._running = True
        print("\n🎙️  CN2 Voice Pipeline Ready (via cn2_live_voice)")
        print("   Say 'Hey CN2' to activate")
        print("   Press Ctrl+C to exit\n")
        
        # Handle signals
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, lambda: asyncio.create_task(self.shutdown()))
        
        try:
            # Start listening for wake-word (handled by cn2_live_voice session)
            if self.session and self.session.wake_word:
                self.session.wake_word._running = True
            
            while self._running:
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            pass
    
    async def shutdown(self):
        """Graceful shutdown."""
        print("\n🛑 Shutting down...")
        self._running = False
        
        if self.session:
            await self.session.stop()
        if self.session_manager:
            await self.session_manager.close_session(self.session.session_id)
        
        await stop_live_voice()
        print("✅ Shutdown complete")


async def run_cli(config: VoiceConfig):
    """Run the voice pipeline CLI."""
    if not CN2_LIVE_VOICE_AVAILABLE:
        print("Error: cn2_live_voice not available", file=sys.stderr)
        sys.exit(1)
    
    pipeline = VoicePipeline(config)
    
    if not await pipeline.initialize():
        sys.exit(1)
    
    try:
        await pipeline.run()
    except KeyboardInterrupt:
        pass
    finally:
        await pipeline.shutdown()


def main():
    parser = argparse.ArgumentParser(description="CN2 Voice Pipeline (via cn2_live_voice)")
    parser.add_argument("--wake-model", default="hey_cn2.onnx", help="Wake-word model")
    parser.add_argument("--wake-threshold", type=float, default=0.5, help="Wake-word threshold")
    parser.add_argument("--stt-provider", choices=["faster_whisper"], default="faster_whisper")
    parser.add_argument("--stt-model", default="base")
    parser.add_argument("--stt-language", default="en")
    parser.add_argument("--tts-provider", choices=["kokoro", "piper"], default="kokoro")
    parser.add_argument("--tts-voice", default="af_heart")
    parser.add_argument("--stt-api-key", help="STT API key (not used in offline mode)")
    parser.add_argument("--tts-api-key", help="TTS API key (not used in offline mode)")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--no-barge-in", action="store_true", help="Disable barge-in")
    
    args = parser.parse_args()
    
    config = VoiceConfig(
        wake_word_model=args.wake_model,
        wake_word_threshold=args.wake_threshold,
        stt_provider=args.stt_provider,
        stt_model=args.stt_model,
        stt_language=args.stt_language,
        stt_api_key=args.stt_api_key,
        tts_provider=args.tts_provider,
        tts_voice=args.tts_voice,
        tts_api_key=args.tts_api_key,
        cn2_home=args.cn2_home,
        sample_rate=args.sample_rate,
        barge_in_enabled=not args.no_barge_in,
    )
    
    asyncio.run(run_cli(config))


if __name__ == "__main__":
    main()