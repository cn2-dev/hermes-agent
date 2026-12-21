"""CN2 Live Voice Configuration — $0 Local-First Policy Locked In.

Hard Default: offline_local (Silero VAD + faster-whisper CUDA + Ollama + Kokoro/Piper)
Paid/Cloud (Gemini Live) is strictly opt-in via Settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from hermes_constants import get_hermes_home


class LiveVoiceMode(str, Enum):
    """Live voice operation mode."""
    OFFLINE_LOCAL = "offline_local"      # Hard default — 100% local, $0
    GEMINI_LIVE = "gemini_live"          # Opt-in only — requires user-provided API key
    AUTO = "auto"                        # Try offline_local first, never auto-fallback to cloud


@dataclass
class OfflineSTTConfig:
    """Offline STT (faster-whisper) configuration."""
    model: str = "base"              # tiny, base, small, medium, large-v3
    device: str = "cuda"             # cuda, cpu (RTX 3050 CUDA preferred)
    compute_type: str = "float16"    # float16, int8, int8_float16
    vad_threshold: float = 0.5
    language: Optional[str] = None   # None = auto-detect
    initial_prompt: Optional[str] = None


@dataclass
class OfflineLLMConfig:
    """Offline LLM (Ollama) configuration."""
    provider: str = "ollama"
    model: str = "qwen2.5:7b"        # Default local model
    base_url: str = "http://127.0.0.1:11434"
    temperature: float = 0.7
    max_tokens: int = 4096


@dataclass
class KokoroTTSConfig:
    """Kokoro TTS configuration (local ONNX)."""
    model_path: str = ""
    voices_path: str = ""
    voice: str = "af_heart"
    speed: float = 1.0
    language: str = "en-us"


@dataclass
class PiperTTSConfig:
    """Piper TTS configuration (local ONNX)."""
    model_path: str = ""
    speaker_id: int = 0
    length_scale: float = 1.0
    noise_scale: float = 0.667
    noise_w: float = 0.8


@dataclass
class OfflineTTSConfig:
    """Offline TTS configuration."""
    primary: str = "kokoro"          # kokoro, piper, edge (edge = free zero-key network fallback)
    kokoro: KokoroTTSConfig = field(default_factory=KokoroTTSConfig)
    piper: PiperTTSConfig = field(default_factory=PiperTTSConfig)


@dataclass
class AudioCaptureConfig:
    """Audio capture configuration."""
    sample_rate: int = 16000
    channels: int = 1
    frame_ms: int = 30
    echo_cancellation: bool = True
    noise_suppression: bool = True
    auto_gain_control: bool = True
    vad_threshold: float = 0.5


@dataclass
class BargeInConfig:
    """Barge-in interruption configuration."""
    enabled: bool = True
    pre_roll_ms: int = 1200
    vad_threshold: float = 0.5
    sustained_ms: int = 300
    endpoint_silence_ms: int = 1250
    max_utterance_ms: int = 30000


@dataclass
class OrbitalHUDConfig:
    """Orbital HUD overlay configuration."""
    enabled: bool = True
    position: str = "bottom-center"
    auto_hide_ms: int = 3000
    theme: str = "cn2_infinity"
    show_waveform: bool = True
    show_transcript: bool = True
    show_controls: bool = True


@dataclass
class CN2LiveVoiceConfig:
    """Main configuration for CN2 Live Voice system.
    
    HARD DEFAULTS LOCKED IN:
    - primary_mode = OFFLINE_LOCAL (100% local, $0)
    - No paid API keys required for any functionality
    - Cloud providers (Gemini Live) are strictly opt-in via Settings UI
    """
    
    # Hard default: 100% local, $0, no API keys needed
    primary_mode: LiveVoiceMode = LiveVoiceMode.OFFLINE_LOCAL
    
    # Offline stack configuration
    offline_stt: OfflineSTTConfig = field(default_factory=OfflineSTTConfig)
    offline_llm: OfflineLLMConfig = field(default_factory=OfflineLLMConfig)
    offline_tts: OfflineTTSConfig = field(default_factory=OfflineTTSConfig)
    
    # Audio & processing
    audio: AudioCaptureConfig = field(default_factory=AudioCaptureConfig)
    barge_in: BargeInConfig = field(default_factory=BargeInConfig)
    orbital_hud: OrbitalHUDConfig = field(default_factory=OrbitalHUDConfig)
    
    # Runtime paths (resolved at startup)
    _models_dir: Path = field(default_factory=lambda: get_hermes_home() / "models", init=False, repr=False)
    _cache_dir: Path = field(default_factory=lambda: get_hermes_home() / "cache" / "live_voice", init=False, repr=False)
    
    def __post_init__(self):
        # Expand model paths
        if self.offline_tts.kokoro.model_path:
            self.offline_tts.kokoro.model_path = str(self._resolve_path(self.offline_tts.kokoro.model_path))
        if self.offline_tts.kokoro.voices_path:
            self.offline_tts.kokoro.voices_path = str(self._resolve_path(self.offline_tts.kokoro.voices_path))
        if self.offline_tts.piper.model_path:
            self.offline_tts.piper.model_path = str(self._resolve_path(self.offline_tts.piper.model_path))
        
        # Ensure cache dir exists
        self._cache_dir.mkdir(parents=True, exist_ok=True)
    
    def _resolve_path(self, path: str) -> Path:
        path = os.path.expanduser(path)
        path = os.path.expandvars(path)
        p = Path(path)
        if not p.is_absolute():
            p = self._models_dir / p
        return p
    
    @property
    def models_dir(self) -> Path:
        return self._models_dir
    
    @property
    def cache_dir(self) -> Path:
        return self._cache_dir
    
    def get_gemini_api_key(self) -> Optional[str]:
        """Get Gemini API key from environment (opt-in only)."""
        return os.getenv("GEMINI_API_KEY")
    
    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for Electron bridge."""
        return {
            "primary_mode": self.primary_mode.value,
            "offline_stt": {
                "model": self.offline_stt.model,
                "device": self.offline_stt.device,
                "compute_type": self.offline_stt.compute_type,
                "vad_threshold": self.offline_stt.vad_threshold,
            },
            "offline_llm": {
                "provider": self.offline_llm.provider,
                "model": self.offline_llm.model,
                "base_url": self.offline_llm.base_url,
            },
            "offline_tts": {
                "primary": self.offline_tts.primary,
                "kokoro": {
                    "voice": self.offline_tts.kokoro.voice,
                    "speed": self.offline_tts.kokoro.speed,
                },
            },
            "audio": {
                "sample_rate": self.audio.sample_rate,
                "frame_ms": self.audio.frame_ms,
                "echo_cancellation": self.audio.echo_cancellation,
                "noise_suppression": self.audio.noise_suppression,
                "auto_gain_control": self.audio.auto_gain_control,
            },
            "barge_in": {
                "enabled": self.barge_in.enabled,
                "pre_roll_ms": self.barge_in.pre_roll_ms,
                "vad_threshold": self.barge_in.vad_threshold,
                "sustained_ms": self.barge_in.sustained_ms,
            },
            "orbital_hud": {
                "enabled": self.orbital_hud.enabled,
                "position": self.orbital_hud.position,
                "theme": self.orbital_hud.theme,
            },
        }


# Global config instance
_config: Optional[CN2LiveVoiceConfig] = None


def get_config() -> CN2LiveVoiceConfig:
    """Get global config instance (lazy initialization)."""
    global _config
    if _config is None:
        _config = CN2LiveVoiceConfig()
    return _config


def set_config(config: CN2LiveVoiceConfig) -> None:
    """Set global config instance."""
    global _config
    _config = config


def load_config_from_yaml(yaml_path: Path) -> CN2LiveVoiceConfig:
    """Load config from YAML file (merges with hard defaults)."""
    import yaml
    
    if not yaml_path.exists():
        return CN2LiveVoiceConfig()
    
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    
    cn2_data = data.get("cn2_live_voice", {})
    
    # Build config from YAML — but NEVER override primary_mode default
    config = CN2LiveVoiceConfig()
    
    # Only allow explicit opt-in to change primary_mode
    if "primary_mode" in cn2_data:
        requested = LiveVoiceMode(cn2_data["primary_mode"])
        if requested == LiveVoiceMode.GEMINI_LIVE:
            # User explicitly opted in to Gemini Live
            config.primary_mode = requested
        # Otherwise keep OFFLINE_LOCAL hard default
    
    # Update other fields from YAML
    if "offline_stt" in cn2_data:
        stt = cn2_data["offline_stt"]
        config.offline_stt.model = stt.get("model", config.offline_stt.model)
        config.offline_stt.device = stt.get("device", config.offline_stt.device)
        config.offline_stt.compute_type = stt.get("compute_type", config.offline_stt.compute_type)
        config.offline_stt.vad_threshold = stt.get("vad_threshold", config.offline_stt.vad_threshold)
        config.offline_stt.language = stt.get("language", config.offline_stt.language)
    
    if "offline_llm" in cn2_data:
        llm = cn2_data["offline_llm"]
        config.offline_llm.provider = llm.get("provider", config.offline_llm.provider)
        config.offline_llm.model = llm.get("model", config.offline_llm.model)
        config.offline_llm.base_url = llm.get("base_url", config.offline_llm.base_url)
    
    if "offline_tts" in cn2_data:
        tts = cn2_data["offline_tts"]
        config.offline_tts.primary = tts.get("primary", config.offline_tts.primary)
        if "kokoro" in tts:
            kokoro = tts["kokoro"]
            config.offline_tts.kokoro.voice = kokoro.get("voice", config.offline_tts.kokoro.voice)
            config.offline_tts.kokoro.speed = kokoro.get("speed", config.offline_tts.kokoro.speed)
            config.offline_tts.kokoro.model_path = kokoro.get("model_path", config.offline_tts.kokoro.model_path)
            config.offline_tts.kokoro.voices_path = kokoro.get("voices_path", config.offline_tts.kokoro.voices_path)
        if "piper" in tts:
            piper = tts["piper"]
            config.offline_tts.piper.model_path = piper.get("model_path", config.offline_tts.piper.model_path)
            config.offline_tts.piper.speaker_id = piper.get("speaker_id", config.offline_tts.piper.speaker_id)
    
    if "audio" in cn2_data:
        audio = cn2_data["audio"]
        config.audio.sample_rate = audio.get("sample_rate", config.audio.sample_rate)
        config.audio.frame_ms = audio.get("frame_ms", config.audio.frame_ms)
        config.audio.echo_cancellation = audio.get("echo_cancellation", config.audio.echo_cancellation)
        config.audio.noise_suppression = audio.get("noise_suppression", config.audio.noise_suppression)
        config.audio.auto_gain_control = audio.get("auto_gain_control", config.audio.auto_gain_control)
    
    if "barge_in" in cn2_data:
        bi = cn2_data["barge_in"]
        config.barge_in.enabled = bi.get("enabled", config.barge_in.enabled)
        config.barge_in.pre_roll_ms = bi.get("pre_roll_ms", config.barge_in.pre_roll_ms)
        config.barge_in.vad_threshold = bi.get("vad_threshold", config.barge_in.vad_threshold)
        config.barge_in.sustained_ms = bi.get("sustained_ms", config.barge_in.sustained_ms)
    
    if "orbital_hud" in cn2_data:
        hud = cn2_data["orbital_hud"]
        config.orbital_hud.enabled = hud.get("enabled", config.orbital_hud.enabled)
        config.orbital_hud.position = hud.get("position", config.orbital_hud.position)
        config.orbital_hud.theme = hud.get("theme", config.orbital_hud.theme)
    
    return config