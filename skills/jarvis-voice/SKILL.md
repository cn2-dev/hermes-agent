# Jarvis Voice Skill

**Name:** Jarvis Voice  
**Description:** Hands-free voice control with "Hey CN2" wake-word, streaming STT/TTS, duplex barge-in interruption, and cross-platform support.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows, android, ios]  
**Category:** voice  
**Tags:** [voice, wake-word, stt, tts, duplex, barge-in, hands-free]

## When to Use

- Hands-free voice activation with "Hey CN2" wake-word
- Streaming speech-to-text with real-time partial results
- Streaming text-to-speech with barge-in interruption
- Voice commands across desktop, mobile, and web
- Duplex conversation (speak while CN2 is speaking)

## Prerequisites

- **Wake-word**: `openWakeWord` + `hey_cn2.onnx` model
- **STT**: `whisper.cpp` (local) or `Deepgram`/`Groq` (cloud)
- **TTS**: `piper` (local) or `elevenlabs`/`openai` (cloud)
- **Audio**: `sounddevice` / `pyaudio` for mic capture
- **Mobile**: Android Foreground Service + iOS background audio

## How to Run

```bash
# Start voice mode
cn2 voice start

# Test wake-word
cn2 voice test-wake

# List audio devices
cn2 voice devices

# Configure voice settings
cn2 voice config --stt whisper --tts piper --wake-word hey_cn2
```

## Procedure

### 1. Wake-Word Engine

- **Desktop**: `openWakeWord` with `hey_cn2.onnx` runs continuously
- **Android**: Foreground Service with Doze-aware modes:
  - Always-on when charging / on home Wi-Fi
  - Quick-Tile / Lockscreen Widget / Power-Button Hold on mobile data
- **iOS**: Background audio session with `AVAudioEngine`

### 2. Streaming STT Pipeline

```
Microphone → VAD → whisper.cpp (streaming) → Partial results → Final transcript → CN2
```

- Voice Activity Detection (silero-vad) to segment speech
- Streaming decode for real-time partial results
- Configurable: local (whisper.cpp) vs cloud (Deepgram, Groq)

### 3. Streaming TTS with Barge-In

```
CN2 response → piper/elevanlabs (streaming) → Audio buffer → Speaker
                                    ↑
                            Interrupt signal (user speech detected)
```

- Chunked audio streaming for low latency
- Duplex: CN2 stops speaking immediately when user interrupts
- Barge-in: User can speak over CN2's response

### 4. Voice Command Router

Maps voice intents → CN2 actions:
- `@general` / `@explore` mentions via voice
- Slash commands: "Hey CN2, /model claude"
- Tool confirmations via voice (Tier 2/3)

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 voice start` | Start voice mode |
| `cn2 voice stop` | Stop voice mode |
| `cn2 voice test-wake` | Test wake-word detection |
| `cn2 voice devices` | List audio devices |
| `cn2 voice config` | Configure STT/TTS/wake-word |

## Verification

1. Say "Hey CN2" → wake-word triggers
2. Speak command → STT transcribes in real-time
3. CN2 responds → TTS streams audio
4. Interrupt CN2 mid-sentence → barge-in works
4. Mobile: Quick-Tile activates voice mode

## Pitfalls

- Wake-word false positives/negatives need tuning
- Audio device permissions vary by OS
- Battery drain on mobile (use Doze-aware modes)
- Network latency for cloud STT/TTS
- Cross-talk: mic picking up speaker output (AEC needed)

## References

- [openWakeWord](https://github.com/dscripka/openWakeWord)
- [whisper.cpp](https://github.com/ggerganov/whisper.cpp)
- [piper](https://github.com/rhasspy/piper)
- [silero-vad](https://github.com/snakers4/silero-vad)
- [Deepgram API](https://developers.deepgram.com/)
- [ElevenLabs API](https://elevenlabs.io/docs/api-reference)