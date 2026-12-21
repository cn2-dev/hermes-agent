#!/usr/bin/env python3
"""Streaming Speech-to-Text (STT) for CN2 Jarvis Voice.

Supports:
- Local: whisper.cpp (streaming)
- Cloud: Deepgram, Groq Whisper API
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
import wave
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import AsyncGenerator, Dict, List, Optional, Callable, Any
from enum import Enum
from collections import deque

import numpy as np

try:
    import sounddevice as sd
    SOUNDDEVICE_AVAILABLE = True
except ImportError:
    SOUNDDEVICE_AVAILABLE = False

try:
    import webrtcvad
    VAD_AVAILABLE = True
except ImportError:
    VAD_AVAILABLE = False


class STTProvider(Enum):
    WHISPER_CPP = "whisper_cpp"
    DEEPGRAM = "deepgram"
    GROQ = "groq"
    OPENAI = "openai"


class VADMode(Enum):
    NONE = "none"
    SILERO = "silero"
    WEBRTC = "webrtc"


@dataclass
class STTConfig:
    """Configuration for STT."""
    provider: STTProvider = STTProvider.WHISPER_CPP
    model: str = "base.en"  # tiny.en, base.en, small.en, medium.en, large-v3
    language: str = "en"
    sample_rate: int = 16000
    chunk_duration_ms: int = 100  # 100ms chunks for streaming
    vad_mode: VADMode = VADMode.WEBRTC
    vad_aggressiveness: int = 2  # 0-3
    min_speech_duration_ms: int = 250
    max_silence_duration_ms: int = 1000
    # Cloud API settings
    api_key: Optional[str] = None
    api_url: Optional[str] = None
    # whisper.cpp settings
    whisper_cpp_path: str = "whisper-cpp"
    whisper_model_path: Optional[str] = None
    # Output
    stream_partial: bool = True  # Emit partial results


@dataclass
class TranscriptionResult:
    """Result of speech transcription."""
    text: str
    is_final: bool
    confidence: float
    language: str
    start_time: float
    end_time: float
    segments: List[Dict[str, Any]] = field(default_factory=list)


class VADProcessor:
    """Voice Activity Detection processor."""
    
    def __init__(self, config: STTConfig):
        self.config = config
        self.vad = None
        self._init_vad()
    
    def _init_vad(self):
        if self.config.vad_mode == VADMode.WEBRTC and VAD_AVAILABLE:
            self.vad = webrtcvad.Vad(self.config.vad_aggressiveness)
        # Silero VAD would be initialized here if available
    
    def is_speech(self, audio_chunk: bytes) -> bool:
        """Check if audio chunk contains speech."""
        if self.vad is None:
            return True  # No VAD, assume speech
        
        try:
            # webrtcvad expects 10, 20, or 30ms frames at 8/16/32/48kHz
            return self.vad.is_speech(audio_chunk, self.config.sample_rate)
        except Exception:
            return True


class STTEngine(ABC):
    """Abstract base class for STT engines."""
    
    def __init__(self, config: STTConfig):
        self.config = config
        self.vad = VADProcessor(config)
    
    @abstractmethod
    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[TranscriptionResult, None]:
        """Transcribe streaming audio."""
        pass
    
    @abstractmethod
    async def transcribe_file(self, file_path: Path) -> TranscriptionResult:
        """Transcribe a complete audio file."""
        pass
    
    @abstractmethod
    async def close(self):
        """Clean up resources."""
        pass


class WhisperCppEngine(STTEngine):
    """Streaming STT using whisper.cpp."""
    
    def __init__(self, config: STTConfig):
        super().__init__(config)
        self.process = None
        self._model_path = self._resolve_model_path()
    
    def _resolve_model_path(self) -> Optional[Path]:
        if self.config.whisper_model_path:
            return Path(self.config.whisper_model_path)
        
        # Default locations
        cn2_home = Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
        search_paths = [
            cn2_home / "models" / f"ggml-{self.config.model}.bin",
            Path("/usr/local/share/cn2/models") / f"ggml-{self.config.model}.bin",
            Path(self.config.whisper_cpp_path) / "models" / f"ggml-{self.config.model}.bin",
        ]
        for p in search_paths:
            if p.exists():
                return p
        return None
    
    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[TranscriptionResult, None]:
        """Stream audio to whisper.cpp for real-time transcription."""
        if not self._model_path or not self._model_path.exists():
            raise RuntimeError(f"Whisper model not found: {self._model_path}")
        
        # Build whisper.cpp command for streaming
        cmd = [
            str(Path(self.config.whisper_cpp_path) / "stream"),
            "-m", str(self._model_path),
            "-l", self.config.language,
            "--step", "0",  # Streaming mode
            "--length", "5000",  # 5 second windows
            "--keep", "200",  # Keep 200ms context
            "-c", "0",  # No color
            "-f", "-",  # Read from stdin
        ]
        
        self.process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        # Feed audio and read results
        async def feed_audio():
            async for chunk in audio_stream:
                if self.process and self.process.stdin:
                    self.process.stdin.write(chunk)
                    await self.process.stdin.drain()
        
        async def read_results():
            if not self.process or not self.process.stdout:
                return
            
            buffer = b""
            while True:
                line = await self.process.stdout.readline()
                if not line:
                    break
                line = line.decode().strip()
                if line:
                    # Parse whisper.cpp output
                    result = self._parse_output(line)
                    if result:
                        yield result
        
        # Run both concurrently
        feed_task = asyncio.create_task(feed_audio())
        async for result in read_results():
            yield result
        await feed_task
    
    def _parse_output(self, line: str) -> Optional[TranscriptionResult]:
        """Parse whisper.cpp streaming output."""
        # whisper.cpp streaming output format varies
        # Typical: "[0.00 --> 5.00] Hello world"
        import re
        match = re.match(r'\[(\d+\.\d+)\s*-->\s*(\d+\.\d+)\]\s*(.+)', line)
        if match:
            start = float(match.group(1))
            end = float(match.group(2))
            text = match.group(3).strip()
            return TranscriptionResult(
                text=text,
                is_final=True,
                confidence=0.9,
                language=self.config.language,
                start_time=start,
                end_time=end,
            )
        # Partial results might not have timestamps
        elif line and not line.startswith("["):
            return TranscriptionResult(
                text=line,
                is_final=False,
                confidence=0.5,
                language=self.config.language,
                start_time=0,
                end_time=0,
            )
        return None
    
    async def transcribe_file(self, file_path: Path) -> TranscriptionResult:
        """Transcribe a complete audio file."""
        cmd = [
            str(Path(self.config.whisper_cpp_path) / "main"),
            "-m", str(self._model_path),
            "-l", self.config.language,
            "-f", str(file_path),
            "-oj",  # JSON output
        ]
        
        result = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await result.communicate()
        
        if result.returncode != 0:
            raise RuntimeError(f"whisper.cpp failed: {stderr.decode()}")
        
        # Parse JSON output
        data = json.loads(stdout.decode())
        text = data.get("text", "").strip()
        segments = data.get("segments", [])
        
        return TranscriptionResult(
            text=text,
            is_final=True,
            confidence=0.9,
            language=self.config.language,
            start_time=0,
            end_time=segments[-1].get("end", 0) if segments else 0,
            segments=segments,
        )
    
    async def close(self):
        if self.process:
            self.process.terminate()
            await self.process.wait()


class DeepgramEngine(STTEngine):
    """Streaming STT using Deepgram API."""
    
    def __init__(self, config: STTConfig):
        super().__init__(config)
        self.api_key = config.api_key or os.environ.get("DEEPGRAM_API_KEY")
        self.ws = None
        if not self.api_key:
            raise ValueError("Deepgram API key required")
    
    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[TranscriptionResult, None]:
        import websockets
        
        url = f"wss://api.deepgram.com/v1/listen?encoding=linear16&sample_rate={self.config.sample_rate}&interim_results=true&punctuate=true&language={self.config.language}"
        
        headers = {"Authorization": f"Token {self.api_key}"}
        
        async with websockets.connect(url, extra_headers=headers) as ws:
            self.ws = ws
            
            # Send audio
            async def send_audio():
                async for chunk in audio_stream:
                    await ws.send(chunk)
                # Send close
                await ws.send(json.dumps({"type": "CloseStream"}))
            
            # Receive results
            async def receive_results():
                async for msg in ws:
                    data = json.loads(msg)
                    if data.get("type") == "Results":
                        channel = data.get("channel", {})
                        alternatives = channel.get("alternatives", [])
                        if alternatives:
                            alt = alternatives[0]
                            is_final = data.get("is_final", False)
                            yield TranscriptionResult(
                                text=alt.get("transcript", ""),
                                is_final=is_final,
                                confidence=alt.get("confidence", 0),
                                language=self.config.language,
                                start_time=data.get("start", 0),
                                end_time=data.get("end", 0),
                            )
            
            send_task = asyncio.create_task(send_audio())
            async for result in receive_results():
                yield result
            await send_task
    
    async def transcribe_file(self, file_path: Path) -> TranscriptionResult:
        import aiohttp
        
        url = f"https://api.deepgram.com/v1/listen?language={self.config.language}&punctuate=true"
        headers = {"Authorization": f"Token {self.api_key}"}
        
        with open(file_path, "rb") as f:
            data = f.read()
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=data) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"Deepgram error: {await resp.text()}")
                data = await resp.json()
                
                channel = data.get("results", {}).get("channels", [{}])[0]
                alternatives = channel.get("alternatives", [{}])
                alt = alternatives[0]
                
                return TranscriptionResult(
                    text=alt.get("transcript", ""),
                    is_final=True,
                    confidence=alt.get("confidence", 0),
                    language=self.config.language,
                    start_time=0,
                    end_time=channel.get("duration", 0),
                )
    
    async def close(self):
        if self.ws:
            await self.ws.close()


class GroqEngine(STTEngine):
    """STT using Groq Whisper API."""
    
    def __init__(self, config: STTConfig):
        super().__init__(config)
        self.api_key = config.api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("Groq API key required")
    
    async def transcribe_stream(self, audio_stream: AsyncGenerator[bytes, None]) -> AsyncGenerator[TranscriptionResult, None]:
        # Groq doesn't support true streaming, so we buffer and send chunks
        buffer = bytearray()
        chunk_size = self.config.sample_rate * 2 * 5  # 5 seconds
        
        async for chunk in audio_stream:
            buffer.extend(chunk)
            if len(buffer) >= chunk_size:
                result = await self._transcribe_chunk(bytes(buffer))
                if result:
                    yield result
                buffer.clear()
        
        # Final chunk
        if buffer:
            result = await self._transcribe_chunk(bytes(buffer))
            if result:
                yield result
    
    async def _transcribe_chunk(self, audio_data: bytes) -> Optional[TranscriptionResult]:
        import aiohttp
        import io
        
        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        data = aiohttp.FormData()
        data.add_field("file", io.BytesIO(audio_data), filename="audio.wav", content_type="audio/wav")
        data.add_field("model", "whisper-large-v3")
        data.add_field("language", self.config.language)
        data.add_field("response_format", "verbose_json")
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, data=data) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                
                return TranscriptionResult(
                    text=data.get("text", ""),
                    is_final=True,
                    confidence=1.0,  # Groq doesn't return confidence
                    language=data.get("language", self.config.language),
                    start_time=0,
                    end_time=data.get("duration", 0),
                    segments=data.get("segments", []),
                )
    
    async def transcribe_file(self, file_path: Path) -> TranscriptionResult:
        with open(file_path, "rb") as f:
            audio_data = f.read()
        return await self._transcribe_chunk(audio_data)
    
    async def close(self):
        pass


class AudioCapture:
    """Capture audio from microphone with VAD."""
    
    def __init__(self, config: STTConfig):
        self.config = config
        self.vad = VADProcessor(config)
        self.stream = None
        self._running = False
        self._audio_buffer = deque(maxlen=16000)
        self._speech_buffer = bytearray()
        self._silence_start = 0
        self._in_speech = False
    
    def start(self, device: Optional[int] = None) -> bool:
        if not SOUNDDEVICE_AVAILABLE:
            return False
        
        try:
            self.stream = sd.InputStream(
                samplerate=self.config.sample_rate,
                channels=1,
                dtype='int16',
                blocksize=int(self.config.sample_rate * self.config.chunk_duration_ms / 1000),
                device=device,
                callback=self._callback,
            )
            self.stream.start()
            self._running = True
            return True
        except Exception as e:
            print(f"Audio capture failed: {e}")
            return False
    
    def stop(self):
        self._running = False
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
    
    def _callback(self, indata, frames, time_info, status):
        if not self._running:
            return
        
        audio_bytes = indata.tobytes()
        is_speech = self.vad.is_speech(audio_bytes)
        
        if is_speech:
            if not self._in_speech:
                self._in_speech = True
                self._speech_buffer.clear()
            self._speech_buffer.extend(audio_bytes)
            self._silence_start = 0
        else:
            if self._in_speech:
                self._silence_start += len(audio_bytes) / self.config.sample_rate * 1000
                if self._silence_start >= self.config.max_silence_duration_ms:
                    # End of speech
                    self._in_speech = False
                    if len(self._speech_buffer) >= self.config.min_speech_duration_ms * self.config.sample_rate * 2 / 1000:
                        self._audio_buffer.append(bytes(self._speech_buffer))
                    self._speech_buffer.clear()
            self._speech_buffer.extend(audio_bytes)
    
    async def get_audio_chunks(self) -> AsyncGenerator[bytes, None]:
        while self._running:
            if self._audio_buffer:
                yield self._audio_buffer.popleft()
            else:
                await asyncio.sleep(0.01)


class STTManager:
    """High-level STT manager."""
    
    ENGINES = {
        STTProvider.WHISPER_CPP: WhisperCppEngine,
        STTProvider.DEEPGRAM: DeepgramEngine,
        STTProvider.GROQ: GroqEngine,
    }
    
    def __init__(self, config: STTConfig):
        self.config = config
        self.engine = None
        self.capture = None
    
    async def start(self) -> bool:
        engine_class = self.ENGINES.get(self.config.provider)
        if not engine_class:
            print(f"Unknown provider: {self.config.provider}")
            return False
        
        self.engine = engine_class(self.config)
        self.capture = AudioCapture(self.config)
        
        if not self.capture.start():
            return False
        
        return True
    
    async def transcribe_stream(self, callback: Callable[[TranscriptionResult], None]) -> None:
        """Start streaming transcription."""
        if not self.engine or not self.capture:
            return
        
        async def audio_stream():
            async for chunk in self.capture.get_audio_chunks():
                yield chunk
        
        async for result in self.engine.transcribe_stream(audio_stream()):
            callback(result)
    
    async def transcribe_file(self, file_path: Path) -> TranscriptionResult:
        if not self.engine:
            raise RuntimeError("Engine not initialized")
        return await self.engine.transcribe_file(file_path)
    
    async def stop(self):
        if self.capture:
            self.capture.stop()
        if self.engine:
            await self.engine.close()


def main():
    parser = argparse.ArgumentParser(description="CN2 Streaming STT")
    parser.add_argument("--provider", choices=["whisper_cpp", "deepgram", "groq"], default="whisper_cpp")
    parser.add_argument("--model", default="base.en")
    parser.add_argument("--language", default="en")
    parser.add_argument("--file", type=Path, help="Transcribe file instead of streaming")
    parser.add_argument("--api-key", help="API key for cloud providers")
    parser.add_argument("--duration", type=int, default=30, help="Streaming duration (seconds)")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    args = parser.parse_args()
    
    config = STTConfig(
        provider=STTProvider(args.provider),
        model=args.model,
        language=args.language,
        api_key=args.api_key,
    )
    
    manager = STTManager(config)
    
    async def run():
        if not await manager.start():
            print("Failed to start STT")
            return
        
        if args.file:
            print(f"Transcribing {args.file}...")
            result = await manager.transcribe_file(args.file)
            print(f"Text: {result.text}")
            print(f"Confidence: {result.confidence}")
        else:
            print(f"Starting streaming transcription for {args.duration}s...")
            print("Speak into microphone...")
            
            def on_result(result: TranscriptionResult):
                prefix = "FINAL" if result.is_final else "PARTIAL"
                print(f"[{prefix}] {result.text}")
            
            await manager.transcribe_stream(on_result)
            
            # Run for duration
            await asyncio.sleep(args.duration)
        
        await manager.stop()
    
    asyncio.run(run())


if __name__ == "__main__":
    main()