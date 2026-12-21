#!/usr/bin/env python3
"""Phase 4 Verification - Tests Kimi/Antigravity Intelligence Upgrades."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any


class Phase4Verifier:
    """Verifies all Phase 4 Kimi/Antigravity Intelligence features are implemented."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.results: Dict[str, Any] = {}
        self.passed = 0
        self.failed = 0
    
    def check_swarm(self) -> bool:
        """Verify parallel subagent swarm."""
        print("\n[INFO] Checking Parallel Subagent Swarm...")
        
        script = self.project_root / "hermes-agent" / "agent" / "subagents" / "swarm.py"
        
        if not script.exists():
            print("  [FAIL] Swarm script not found")
            return False
        
        print("  [PASS] Swarm script exists")
        
        content = script.read_text(encoding="utf-8")
        required = [
            "SwarmStrategy", "SwarmTask", "SwarmResult",
            "SubagentSwarm", "ProgressCallback",
            "PARALLEL", "SEQUENTIAL", "PIPELINE", "COMPETITIVE",
            "execute_swarm", "_execute_parallel", "_execute_sequential",
            "_execute_pipeline", "_execute_competitive",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_repo_map_context(self) -> bool:
        """Verify repo-map context compression."""
        print("\n[INFO] Checking Repo-Map Context Compression...")
        
        script = self.project_root / "hermes-agent" / "agent" / "repo_map_context.py"
        
        if not script.exists():
            print("  [FAIL] Repo-map context script not found")
            return False
        
        print("  [PASS] Repo-map context script exists")
        
        content = script.read_text(encoding="utf-8")
        required = [
            "SymbolMatch", "RepoMapContext", "RepoMapContextCompressor",
            "SmartContextManager", "query_relevant_context",
            "compress_context_with_repo_map", "_rank_symbols",
            "_select_within_budget", "_build_repo_context_message",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_policy_engine(self) -> bool:
        """Verify declarative policy engine."""
        print("\n[INFO] Checking Declarative Policy Engine...")
        
        script = self.project_root / "hermes-agent" / "hermes_agent" / "security" / "policy_engine.py"
        
        if not script.exists():
            print("  [FAIL] Policy engine script not found")
            return False
        
        print("  [PASS] Policy engine script exists")
        
        content = script.read_text(encoding="utf-8")
        required = [
            "PermissionMode", "ActionTier", "ActionType",
            "PolicyRule", "PinConfig", "PolicyConfig", "PolicyEngine",
            "AUTO", "ASK", "DENY", "PIN",
            "TIER1", "TIER2", "TIER3",
            "FILE_READ", "FILE_WRITE", "FILE_DELETE", "FILE_EDIT",
            "TERMINAL_COMMAND", "GIT_COMMAND", "BROWSER_ACTION",
            "NETWORK_REQUEST", "TOOL_INSTALL", "SKILL_INSTALL",
            "MCP_SERVER_ADD", "CREDENTIAL_ACCESS", "SYSTEM_MODIFICATION",
            "FINANCIAL_TRANSACTION", "DESTRUCTIVE_COMMAND",
            "PolicyEngine", "get_policy_engine", "check_permission",
            "request_approval", "PolicyRule", "PinConfig", "PolicyConfig",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_cn2_branding_consistency(self) -> bool:
        """Verify CN2 branding consistency across locales."""
        print("\n[INFO] Checking CN2 Branding Consistency (10 locales)...")
        
        locale_dir = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "i18n"
        
        if not locale_dir.exists():
            print("  [FAIL] Locale directory not found")
            return False
        
        locale_files = list(locale_dir.glob("*_boot.ts")) + list(locale_dir.glob("en_boot.ts"))
        
        # Also check other locale files
        all_locale_files = list(locale_dir.glob("*_boot.ts"))
        if not all_locale_files:
            all_locale_files = list(locale_dir.glob("*.ts"))
        
        # Must have at least 10 locales
        boot_files = [f for f in all_locale_files if "boot" in f.name]
        if len(boot_files) < 10:
            print(f"  [WARN] Only {len(boot_files)} boot locale files found (expected 10+)")
        
        # Check for CN2 branding in key files
        key_strings = [
            "INITIALIZING CN2",
            "loadingInitializing",
            "statusLine",
            "statusDetail",
        ]
        
        all_passed = True
        for boot_file in boot_files[:10]:  # Check first 10
            try:
                content = boot_file.read_text(encoding="utf-8")
                for key_str in key_strings:
                    if key_str in content:
                        if "CN2" not in content and "INITIALIZING" in content:
                            print(f"  [FAIL] {boot_file.name}: Contains 'INITIALIZING' but not 'CN2'")
                            all_passed = False
                        else:
                            print(f"  [PASS] {boot_file.name}: CN2 branding consistent")
                            break
                    else:
                        print(f"  [WARN] {boot_file.name}: Missing expected string: {key_str}")
            except Exception as e:
                print(f"  [WARN] Could not read {boot_file.name}: {e}")
        
        # Quick check on key files
        en_boot = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "i18n" / "en_boot.ts"
        if en_boot.exists():
            content = en_boot.read_text(encoding="utf-8")
            if "INITIALIZING CN2" in content and "loadingInitializing" in content:
                print("  [PASS] en_boot.ts has CN2 branding")
            else:
                print("  [FAIL] en_boot.ts missing CN2 branding")
                all_passed = False
        
        return all_passed
    
    def check_cn2_live_voice_integration(self) -> bool:
        """Verify wake-word integration in cn2_live_voice."""
        print("\n[INFO] Checking cn2_live_voice Wake-Word Integration...")
        
        wake_word_dir = self.project_root / "hermes-agent" / "cn2_live_voice" / "wake_word"
        openwakeword_file = wake_word_dir / "openwakeword.py"
        init_file = wake_word_dir / "__init__.py"
        
        checks = [
            (openwakeword_file.exists(), "openWakeWord detector module"),
            (init_file.exists(), "Wake-word package init"),
        ]
        
        all_passed = True
        for check, name in checks:
            if check:
                print(f"  [PASS] {name} exists")
            else:
                print(f"  [FAIL] {name} missing")
                all_passed = False
        
        if openwakeword_file.exists():
            content = openwakeword_file.read_text(encoding="utf-8")
            required = [
                "OpenWakeWordDetector", "OpenWakeWordConfig",
                "create_openwakeword_detector", "hey_cn2",
                "openwakeword", "onnx",
            ]
            for feature in required:
                if feature in content:
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_session_integration(self) -> bool:
        """Verify wake-word integration in session."""
        print("\n[INFO] Checking Session Wake-Word Integration...")
        
        session_file = self.project_root / "hermes-agent" / "cn2_live_voice" / "session.py"
        
        if not session_file.exists():
            print("  [FAIL] Session file not found")
            return False
        
        content = session_file.read_text(encoding="utf-8")
        required = [
            "OpenWakeWordDetector", "create_openwakeword_detector",
            "wake_word", "on_wake_word", "_on_wake_word",
            "_on_wake_word_callback", "listen_for_wake_word",
            "stop_wake_word", "_wake_word_active",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def run_all(self) -> Dict[str, Any]:
        """Run all Phase 4 verification checks."""
        print("=" * 60)
        print("PHASE 4 VERIFICATION - Kimi/Antigravity Intelligence Upgrades")
        print("=" * 60)
        
        checks = [
            ("Parallel Subagent Swarm", self.check_swarm),
            ("Repo-Map Context Compression", self.check_repo_map_context),
            ("Declarative Policy Engine", self.check_policy_engine),
            ("CN2 Branding Consistency (10 locales)", self.check_cn2_branding_consistency),
            ("cn2_live_voice Wake-Word Integration", self.check_cn2_live_voice_integration),
            ("Session Wake-Word Integration", self.check_session_integration),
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
        print("PHASE 4 VERIFICATION SUMMARY")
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
    parser = argparse.ArgumentParser(description="Phase 4 Verification for CN2 Kimi/Antigravity Intelligence")
    parser.add_argument("--project-root", type=Path, help="Project root directory")
    parser.add_argument("--output", type=Path, help="Output JSON file")
    
    args = parser.parse_args()
    
    project_root = args.project_root or Path.cwd()
    
    verifier = Phase4Verifier(project_root)
    results = verifier.run_all()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {args.output}")
    
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()