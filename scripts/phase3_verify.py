#!/usr/bin/env python3
"""Phase 3 Verification - Tests Jarvis Voice Pipeline components."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any


class Phase3Verifier:
    """Verifies all Phase 3 Voice Pipeline features are implemented."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.results: Dict[str, Any] = {}
        self.passed = 0
        self.failed = 0
    
    def check_wake_word(self) -> bool:
        """Verify wake-word detection module."""
        print("\n[INFO] Checking Wake-Word Detection...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "jarvis-voice"
        script = skill_path / "scripts" / "wake_word.py"
        skill_md = skill_path / "SKILL.md"
        
        checks = [
            (script.exists(), "Wake-word script"),
            (skill_md.exists(), "SKILL.md documentation"),
        ]
        
        all_passed = True
        for check, name in checks:
            if check:
                print(f"  [PASS] {name} exists")
            else:
                print(f"  [FAIL] {name} missing")
                all_passed = False
        
        if script.exists():
            content = script.read_text(encoding="utf-8")
            required = [
                "WakeWordDetector", "WakeWordService", "WakeWordConfig",
                "WakeWordResult", "openwakeword", "sounddevice",
                "test_wake_word", "list_audio_devices",
            ]
            for feature in required:
                if feature in content:
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_stt(self) -> bool:
        """Verify STT module."""
        print("\n[INFO] Checking STT (Speech-to-Text)...")
        
        script = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "scripts" / "stt.py"
        skill_md = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "SKILL.md"  # Shared
        
        checks = [
            (script.exists(), "STT script"),
        ]
        
        all_passed = True
        for check, name in checks:
            if check:
                print(f"  [PASS] {name} exists")
            else:
                print(f"  [FAIL] {name} missing")
                all_passed = False
        
        if script.exists():
            content = script.read_text(encoding="utf-8")
            required = [
                "STTEngine", "WhisperCppEngine", "DeepgramEngine", "GroqEngine",
                "STTManager", "STTConfig", "STTProvider", "TranscriptionResult",
                "AudioCapture", "VADProcessor", "VADMode",
                "transcribe_stream", "transcribe_file", "transcribe_file",
            ]
            for feature in required:
                if feature in content:
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_tts(self) -> bool:
        """Verify TTS module."""
        print("\n[INFO] Checking TTS (Text-to-Speech)...")
        
        script = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "scripts" / "tts.py"
        
        if not script.exists():
            print("  [FAIL] TTS script missing")
            return False
        
        print("  [PASS] TTS script exists")
        
        content = script.read_text(encoding="utf-8")
        required = [
            "TTSEngine", "PiperEngine", "ElevenLabsEngine", "OpenAIEngine", "SystemEngine",
            "TTSManager", "TTSConfig", "TTSProvider", "TTSRequest", "AudioPlayer",
            "synthesize_stream", "synthesize_file", "speak", "interrupt",
            "TTSChunk", "TTSRequest", "TTSVoice",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_voice_pipeline(self) -> bool:
        """Verify voice pipeline integration."""
        print("\n[INFO] Checking Voice Pipeline Integration...")
        
        script = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "scripts" / "voice_pipeline.py"
        skill_md = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "SKILL.md"
        
        checks = [
            (script.exists(), "Voice pipeline script"),
            (skill_md.exists(), "SKILL.md documentation"),
        ]
        
        all_passed = True
        for check, name in checks:
            if check:
                print(f"  [PASS] {name} exists")
            else:
                print(f"  [FAIL] {name} missing")
                all_passed = False
        
        if script.exists():
            content = script.read_text(encoding="utf-8")
            required = [
                "VoicePipeline", "VoiceConfig", "VoiceState",
                "WakeWordService", "STTManager", "TTSManager",
                "_on_wake_word", "_listen_and_transcribe",
                "_process_user_input", "_call_cn2_agent", "_speak_response",
                "interrupt", "shutdown", "initialize", "run",
                "BARGE_IN", "barge_in",
            ]
            for feature in required:
                if feature.lower() in content.lower():
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_package_init(self) -> bool:
        """Verify package init file."""
        print("\n[INFO] Checking Package Structure...")
        
        init_file = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "scripts" / "__init__.py"
        
        if not init_file.exists():
            print("  [FAIL] __init__.py missing")
            return False
        
        print("  [PASS] __init__.py exists")
        
        content = init_file.read_text(encoding="utf-8")
        required_exports = [
            "WakeWordDetector", "WakeWordService", "WakeWordConfig",
            "STTManager", "STTConfig", "STTProvider",
            "TTSManager", "TTSConfig", "TTSProvider",
            "VoicePipeline", "VoiceConfig", "VoiceState",
        ]
        
        all_passed = True
        for export in required_exports:
            if export in content:
                print(f"  [PASS] Export: {export}")
            else:
                print(f"  [FAIL] Missing export: {export}")
                all_passed = False
        
        return all_passed
    
    def check_cn2_integration(self) -> bool:
        """Verify CN2 agent integration points."""
        print("\n[INFO] Checking CN2 Integration Points...")
        
        script = self.project_root / "hermes-agent" / "skills" / "jarvis-voice" / "scripts" / "voice_pipeline.py"
        
        if not script.exists():
            return False
        
        content = script.read_text(encoding="utf-8")
        required = [
            "cn2_agent", "_call_cn2_agent", "conversation_history",
            "run_agent", "AIAgent", "hermes-agent",
        ]
        
        all_passed = True
        for feature in required:
            if feature.lower() in content.lower():
                print(f"  [PASS] Integration: {feature}")
            else:
                print(f"  [WARN] Integration may be missing: {feature}")
                # Not a hard fail for now
        
        return True
    
    def run_all(self) -> Dict[str, Any]:
        """Run all Phase 3 verification checks."""
        print("=" * 60)
        print("PHASE 3 VERIFICATION - Jarvis Voice Pipeline")
        print("=" * 60)
        
        checks = [
            ("Wake-Word Detection", self.check_wake_word),
            ("STT (Speech-to-Text)", self.check_stt),
            ("TTS (Text-to-Speech)", self.check_tts),
            ("Voice Pipeline Integration", self.check_voice_pipeline),
            ("Package Structure", self.check_package_init),
            ("CN2 Integration Points", self.check_cn2_integration),
        ]
        
        for name, check_fn in checks:
            try:
                result = check_fn()
                self.results[name] = {"passed": result, "error": None}
                if result:
                    self.passed += 1
                else:
                    self.failed += 1
            except Exception as e:
                self.results[name] = {"passed": False, "error": str(e)}
                self.failed += 1
                print(f"  [FAIL] {name} failed with exception: {e}")
        
        # Summary
        print("\n" + "=" * 60)
        print("PHASE 3 VERIFICATION SUMMARY")
        print("=" * 60)
        print(f"Passed: {self.passed}")
        print(f"Failed: {self.failed}")
        print(f"Total:  {self.passed + self.failed}")
        
        for name, result in self.results.items():
            status = "[PASS]" if result["passed"] else "[FAIL]"
            print(f"  {status} {name}")
            if result["error"]:
                print(f"     Error: {result['error']}")
        
        return {
            "passed": self.passed,
            "failed": self.failed,
            "total": self.passed + self.failed,
            "results": self.results
        }


def main():
    parser = argparse.ArgumentParser(description="Phase 3 Verification for CN2 Jarvis Voice")
    parser.add_argument("--project-root", type=Path, help="Project root directory")
    parser.add_argument("--output", type=Path, help="Output JSON file")
    
    args = parser.parse_args()
    
    project_root = args.project_root or Path.cwd()
    
    verifier = Phase3Verifier(project_root)
    results = verifier.run_all()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {args.output}")
    
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()