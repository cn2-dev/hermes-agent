#!/usr/bin/env python3
"""Streaming Text-to-Speech (TTS) for CN2 Jarvis Voice.

Supports:
- Local: piper (fast, lightweight)
- Cloud: ElevenLabs, OpenAI TTS
- Streaming with barge-in interruption
"""

from __future__ import annotations

import argparse
import asyncio
import io
import os
import subprocess
import sys
import tempfile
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
    import piper
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False


class TTSProvider(Enum):
    PIPER = "piper"
    ELEVENLABS = "elevenlabs"
    OPENAI = "openai"
    SYSTEM = "system"  # macOS say, Windows SAPI, Linux espeak


class TTSVoice(Enum):
    # Piper voices
    PIPER_RYAN = "en_US-ryan-high"
    PIPER_AMY = "en_US-amy-low"
    PIPER_KATHLEEN = "en_US-kathleen-low"
    # ElevenLabs voices
    ELEVEN_RACHEL = "21m00Tcm4TlvDq8ikWAM"
    ELEVEN_ADAM = "pNInz6obpgDQGcFmaJgB"
    ELEVEN_BELLA = "EXAVITQu4vr4xnSDxMaL"


@dataclass
class TTSConfig:
    """Configuration for TTS."""
    provider: TTSProvider = TTSProvider.PIPER
    voice: str = TTSVoice.PIPER_RYAN.value
    sample_rate: int = 22050  # Piper default
    chunk_duration_ms: int = 100  # 100ms chunks for streaming
    # Piper settings
    piper_path: str = "piper"
    piper_model_dir: Optional[str] = None
    piper_length_scale: float = 1.0
    piper_noise_scale: float = 0.667
    piper_noise_w: float = 0.8
    # ElevenLabs settings
    api_key: Optional[str] = None
    eleven_model: str = "eleven_multilingual_v2"
    eleven_stability: float = 0.5
    eleven_similarity_boost: float = 0.75
    # OpenAI settings
    openai_api_key: Optional[str] = None
    openai_model: str = "tts-1-hd"
    openai_voice: str = "nova"  # alloy, echo, fable, onyx, nova, shimmer
    # Output
    stream_chunk_size: int = 1024  # bytes per chunk
    buffer_chunks: int = 4  # buffer ahead


@dataclass
class TTSRequest:
    """A TTS synthesis request."""
    text: str
    request_id: str
    priority: int = 0  # Higher = more urgent
    interrupt_current: bool = False  # Barge-in
    stream: bool = True


@dataclass
class TTSChunk:
    """A chunk of synthesized audio."""
    audio_data: bytes
    is_final: bool
    request_id: str
    sample_rate: int
    chunk_index: int


class TTSEngine(ABC):
    """Abstract base class for TTS engines."""
    
    def __init__(self, config: TTSConfig):
        self.config = config
    
    @abstractmethod
    async def synthesize_stream(self, request: TTSRequest) -> AsyncGenerator[TTSChunk, None]:
        """Synthesize text to streaming audio chunks."""
        pass
    
    @abstractmethod
    async def synthesize_file(self, text: str, output_path: Path) -> bool:
        """Synthesize text to a complete audio file."""
        pass
    
    @abstractmethod
    async def close(self):
        """Clean up resources."""
        pass


class PiperEngine(TTSEngine):
    """Streaming TTS using Piper."""
    
    def __init__(self, config: TTSConfig):
        super().__init__(config)
        self.model_path = self._resolve_model_path()
        self.process = None
    
    def _resolve_model_path(self) -> Optional[Path]:
        if self.config.piper_model_dir:
            model_dir = Path(self.config.piper_model_dir)
        else:
            cn2_home = Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
            model_dir = cn2_home / "models" / "piper"
        
        voice = self.config.voice
        if not voice.endswith(".onnx"):
            voice += ".onnx"
        
        search_paths = [
            model_dir / voice,
            Path(self.config.piper_path) / "voices" / voice,
            Path("/usr/local/share/piper/voices") / voice,
        ]
        
        for p in search_paths:
            if p.exists():
                return p
        
        return None
    
    async def synthesize_stream(self, request: TTSRequest) -> AsyncGenerator[TTSChunk, None]:
        """Stream synthesis using Piper's streaming mode."""
        if not self.model_path or not self.model_path.exists():
            raise RuntimeError(f"Piper model not found: {self.model_path}")
        
        # Piper streaming: echo text | piper --model model.onnx --output_raw
        cmd = [
            self.config.piper_path,
            "--model", str(self.model_path),
            "--output_raw",
            "--length_scale", str(self.config.piper_length_scale),
            "--noise_scale", str(self.config.piper_noise_scale),
            "--noise_w", str(self.config.piper_noise_w),
            "--sentence_silence", "0.2",
        ]
        
        self.process = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        # Send text
        if self.process.stdin:
            self.process.stdin.write(request.text.encode() + b"\n")
            await self.process.stdin.drain()
            self.process.stdin.close()
        
        # Read streaming audio
        chunk_size = self.config.stream_chunk_size
        chunk_index = 0
        
        while True:
            chunk = await self.process.stdout.read(self.config.stream_chunk_size)
            if not chunk:
                break
            
            yield TTSChunk(
                audio_data=chunk,
                is_final=False,
                request_id=request.request_id,
                sample_rate=self.config.sample_rate,
                chunk_index=chunk_index,
            )
            chunk_index += 1
        
        # Final chunk
        yield TTSChunk(
            audio_data=b"",
            is_final=True,
            request_id=request.request_id,
            sample_rate=self.config.sample_rate,
            chunk_index=chunk_index,
        )
    
    async def synthesize_file(self, text: str, output_path: Path) -> bool:
        """Synthesize to a complete WAV file."""
        if not self.model_path or not self.model_path.exists():
            return False
        
        cmd = [
            self.config.piper_path,
            "--model", str(self.model_path),
            "--output_file", str(output_path),
            "--length_scale", str(self.config.piper_length_scale),
            "--noise_scale", str(self.config.piper_noise_scale),
            "--noise_w", str(self.config.piper_noise_w),
        ]
        
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        
        stdout, stderr = await proc.communicate(input=text.encode())
        
        return proc.returncode == 0
    
    async def close(self):
        if self.process:
            self.process.terminate()
            await self.process.wait()


class ElevenLabsEngine(TTSEngine):
    """Streaming TTS using ElevenLabs API."""
    
    def __init__(self, config: TTSConfig):
        super().__init__(config)
        self.api_key = config.api_key or os.environ.get("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError("ElevenLabs API key required")
    
    async def synthesize_stream(self, request: TTSRequest) -> AsyncGenerator[TTSChunk, None]:
        import aiohttp
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.config.voice}/stream"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        }
        
        payload = {
            "text": request.text,
            "model_id": self.config.eleven_model,
            "voice_settings": {
                "stability": self.config.eleven_stability,
                "similarity_boost": self.config.eleven_similarity_boost,
            },
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    raise RuntimeError(f"ElevenLabs error: {error}")
                
                # Stream MP3 chunks (would need MP3 decoder for raw audio)
                # For simplicity, yield as-is; in production, decode MP3
                chunk_index = 0
                async for chunk in resp.content.iter_chunked(self.config.stream_chunk_size):
                    if chunk:
                        yield TTSChunk(
                            audio_data=chunk,
                            is_final=False,
                            request_id=request.request_id,
                            sample_rate=22050,  # ElevenLabs default
                            chunk_index=chunk_index,
                        )
                        chunk_index += 1
                
                yield TTSChunk(
                    audio_data=b"",
                    is_final=True,
                    request_id=request.request_id,
                    sample_rate=22050,
                    chunk_index=chunk_index,
                )
    
    async def synthesize_file(self, text: str, output_path: Path) -> bool:
        import aiohttp
        
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{self.config.voice}"
        headers = {
            "xi-api-key": self.api_key,
            "Content-Type": "application/json",
        }
        
        payload = {
            "text": text,
            "model_id": self.config.eleven_model,
            "voice_settings": {
                "stability": self.config.eleven_stability,
                "similarity_boost": self.config.eleven_similarity_boost,
            },
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status != 200:
                    return False
                with open(output_path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(8192):
                        f.write(chunk)
        return True
    
    async def close(self):
        pass


class OpenAIEngine(TTSEngine):
    """Streaming TTS using OpenAI API."""
    
    def __init__(self, config: TTSConfig):
        super().__init__(config)
        self.api_key = config.openai_api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OpenAI API key required")
    
    async def synthesize_stream(self, request: TTSRequest) -> AsyncGenerator[TTSChunk, None]:
        import aiohttp
        
        url = "https://api.openai.com/v1/audio/speech"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.config.openai_model,
            "voice": self.config.openai_voice,
            "input": request.text,
            "response_format": "mp3",  # OpenAI streaming only supports mp3
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status != 200:
                    error = await resp.text()
                    raise RuntimeError(f"OpenAI TTS error: {error}")
                
                chunk_index = 0
                async for chunk in resp.content.iter_chunked(self.config.stream_chunk_size):
                    if chunk:
                        yield TTSChunk(
                            audio_data=chunk,
                            is_final=False,
                            request_id=request.request_id,
                            sample_rate=24000,  # OpenAI default
                            chunk_index=chunk_index,
                        )
                        chunk_index += 1
                
                yield TTSChunk(
                    audio_data=b"",
                    is_final=True,
                    request_id=request.request_id,
                    sample_rate=24000,
                    chunk_index=chunk_index,
                )
    
    async def synthesize_file(self, text: str, output_path: Path) -> bool:
        import aiohttp
        
        url = "https://api.openai.com/v1/audio/speech"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.config.openai_model,
            "voice": self.config.openai_voice,
            "input": text,
            "response_format": "wav",
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload) as resp:
                if resp.status != 200:
                    return False
                with open(output_path, "wb") as f:
                    async for chunk in resp.content.iter_chunked(8192):
                        f.write(chunk)
        return True
    
    async def close(self):
        pass


class SystemEngine(TTSEngine):
    """TTS using system commands (say, espeak, SAPI)."""
    
    def __init__(self, config: TTSConfig):
        super().__init__(config)
        self.cmd = self._detect_command()
    
    def _detect_command(self) -> List[str]:
        import platform
        system = platform.system()
        
        if system == "Darwin":
            return ["say", "-v", "Samantha"]  # macOS
        elif system == "Windows":
            # Use PowerShell with SAPI
            return ["powershell", "-Command", "Add-Type -AssemblyName System.Speech; $speak = New-Object System.Speech.Synthesis.SpeechSynthesizer; $speak.Speak($args[0])"]
        else:
            # Linux - try espeak-ng first, then espeak
            for cmd in ["espeak-ng", "espeak"]:
                if subprocess.run(["which", cmd], capture_output=True).returncode == 0:
                    return [cmd, "-v", "en+f3", "-s", "150"]
            return ["espeak", "-v", "en+f3", "-s", "150"]
    
    async def synthesize_stream(self, request: TTSRequest) -> AsyncGenerator[TTSChunk, None]:
        # System TTS doesn't stream well; synthesize to temp file then stream
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)
        
        try:
            success = await self.synthesize_file(request.text, tmp_path)
            if not success:
                return
            
            # Stream the file in chunks
            with open(tmp_path, "rb") as f:
                chunk_index = 0
                while True:
                    chunk = f.read(self.config.stream_chunk_size)
                    if not chunk:
                        break
                    yield TTSChunk(
                        audio_data=chunk,
                        is_final=False,
                        request_id=request.request_id,
                        sample_rate=22050,
                        chunk_index=chunk_index,
                    )
                    chunk_index += 1
            
            yield TTSChunk(
                audio_data=b"",
                is_final=True,
                request_id=request.request_id,
                sample_rate=22050,
                chunk_index=chunk_index,
            )
        finally:
            tmp_path.unlink(missing_ok=True)
    
    async def synthesize_file(self, text: str, output_path: Path) -> bool:
        try:
            cmd = self.cmd + [text, "-w", str(output_path)] if "espeak" in self.cmd[0] else self.cmd + [text]
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            await proc.communicate()
            return proc.returncode == 0
        except Exception:
            return False
    
    async def close(self):
        pass


class AudioPlayer:
    """Plays streaming audio with barge-in support."""
    
    def __init__(self, config: TTSConfig):
        self.config = config
        self.stream = None
        self._playing = False
        self._interrupted = False
        self._current_request_id = None
        self._audio_buffer = deque(maxlen=config.buffer_chunks)
        self._playback_task = None
    
    def start(self) -> bool:
        if not SOUNDDEVICE_AVAILABLE:
            return False
        
        try:
            self.stream = sd.OutputStream(
                samplerate=self.config.sample_rate,
                channels=1,
                dtype='int16',
                blocksize=self.config.stream_chunk_size // 2,  # int16 = 2 bytes
                callback=self._callback,
            )
            self.stream.start()
            self._playing = True
            return True
        except Exception as e:
            print(f"Audio player failed: {e}")
            return False
    
    def stop(self):
        self._playing = False
        self._interrupted = True
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self._audio_buffer.clear()
    
    def interrupt(self):
        """Barge-in: immediately stop current playback."""
        self._interrupted = True
        self._audio_buffer.clear()
    
    def enqueue(self, chunk: TTSChunk):
        """Add audio chunk to playback buffer."""
        if chunk.request_id != self._current_request_id:
            # New request, clear buffer
            self._audio_buffer.clear()
            self._current_request_id = chunk.request_id
            self._interrupted = False
        
        if not self._interrupted:
            # Convert bytes to int16 numpy array
            audio_array = np.frombuffer(chunk.audio_data, dtype=np.int16)
            self._audio_buffer.append(audio_array)
    
    def _callback(self, outdata, frames, time_info, status):
        if status:
            print(f"Audio status: {status}")
        
        if self._interrupted or not self._audio_buffer:
            outdata.fill(0)
            return
        
        if self._audio_buffer:
            chunk = self._audio_buffer.popleft()
            # Ensure correct size
            if len(chunk) >= frames:
                outdata[:frames, 0] = chunk[:frames]
                # Put remainder back
                if len(chunk) > frames:
                    self._audio_buffer.appendleft(chunk[frames:])
            else:
                outdata[:len(chunk), 0] = chunk
                outdata[len(chunk):, 0] = 0
        else:
            outdata.fill(0)


class TTSManager:
    """High-level TTS manager with queue and barge-in."""
    
    ENGINES = {
        TTSProvider.PIPER: PiperEngine,
        TTSProvider.ELEVENLABS: ElevenLabsEngine,
        TTSProvider.OPENAI: OpenAIEngine,
        TTSProvider.SYSTEM: SystemEngine,
    }
    
    def __init__(self, config: TTSConfig):
        self.config = config
        self.engine = None
        self.player = None
        self._request_queue = asyncio.Queue()
        self._processing = False
    
    async def start(self) -> bool:
        engine_class = self.ENGINES.get(self.config.provider)
        if not engine_class:
            print(f"Unknown provider: {self.config.provider}")
            return False
        
        self.engine = engine_class(self.config)
        self.player = AudioPlayer(self.config)
        
        if not self.player.start():
            return False
        
        self._processing = True
        asyncio.create_task(self._process_queue())
        return True
    
    async def speak(self, text: str, interrupt: bool = False, request_id: Optional[str] = None) -> str:
        """Queue text for synthesis."""
        if request_id is None:
            request_id = f"req_{int(time.time() * 1000)}"
        
        request = TTSRequest(
            text=text,
            request_id=request_id,
            interrupt_current=interrupt,
        )
        
        if interrupt:
            self.player.interrupt()
            # Clear queue for urgent messages
            while not self._request_queue.empty():
                try:
                    self._request_queue.get_nowait()
                except asyncio.QueueEmpty:
                    break
        
        await self._request_queue.put(request)
        return request_id
    
    async def _process_queue(self):
        while self._processing:
            try:
                request = await asyncio.wait_for(self._request_queue.get(), timeout=0.1)
            except asyncio.TimeoutError:
                continue
            
            try:
                async for chunk in self.engine.synthesize_stream(request):
                    if self.player._interrupted and not chunk.is_final:
                        break  # Barge-in: stop synthesis
                    self.player.enqueue(chunk)
            except Exception as e:
                print(f"Synthesis error: {e}")
    
    async def stop(self):
        self._processing = False
        if self.player:
            self.player.stop()
        if self.engine:
            await self.engine.close()


def main():
    parser = argparse.ArgumentParser(description="CN2 Streaming TTS")
    parser.add_argument("--provider", choices=["piper", "elevenlabs", "openai", "system"], default="piper")
    parser.add_argument("--voice", default="en_US-ryan-high")
    parser.add_argument("--text", help="Text to speak (if not provided, reads from stdin)")
    parser.add_argument("--file", type=Path, help="Output to file instead of playing")
    parser.add_argument("--api-key", help="API key for cloud providers")
    parser.add_argument("--interrupt", action="store_true", help="Interrupt current playback")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    args = parser.parse_args()
    
    config = TTSConfig(
        provider=TTSProvider(args.provider),
        voice=args.voice,
        api_key=args.api_key,
    )
    
    text = args.text or sys.stdin.read().strip()
    if not text:
        print("No text provided", file=sys.stderr)
        sys.exit(1)
    
    manager = TTSManager(config)
    
    async def run():
        if not await manager.start():
            print("Failed to start TTS", file=sys.stderr)
            sys.exit(1)
        
        if args.file:
            print(f"Synthesizing to {args.file}...")
            success = await manager.engine.synthesize_file(text, args.file)
            if success:
                print("Done")
            else:
                print("Failed", file=sys.stderr)
                sys.exit(1)
        else:
            print("Speaking...")
            await manager.speak(text, interrupt=args.interrupt)
            # Wait for playback to finish
            await asyncio.sleep(2)
        
        await manager.stop()
    
    asyncio.run(run())


if __name__ == "__main__":
    main()