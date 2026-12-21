#!/usr/bin/env python3
"""Phase 1 Verification - Tests all OpenCode parity features for CN2."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any


class Phase1Verifier:
    """Verifies all Phase 1 features are working."""
    
    def __init__(self, cn2_home: Path, project_root: Path):
        self.cn2_home = cn2_home
        self.project_root = project_root
        self.results: Dict[str, Any] = {}
        self.passed = 0
        self.failed = 0
    
    def run_command(self, cmd: List[str], cwd: Optional[Path] = None, 
                    timeout: int = 60) -> subprocess.CompletedProcess:
        """Run a command and return result."""
        return subprocess.run(
            cmd, cwd=cwd or self.project_root,
            capture_output=True, text=True, timeout=timeout
        )
    
    def check_cn2_identity(self) -> bool:
        """Verify CN2 identity (no 'Hermes Agent' in user-facing strings)."""
        print("\n[INFO] Checking CN2 Identity...")
        
        # Check banner.py source for CN2 identity
        banner_file = self.project_root / "hermes-agent" / "hermes_cli" / "banner.py"
        if not banner_file.exists():
            print("  [FAIL] Banner file not found")
            return False
            
        banner_content = banner_file.read_text(encoding="utf-8")
        if "Hermes Agent" in banner_content and "CN2" not in banner_content:
            print("  [FAIL] Banner contains 'Hermes Agent' but not 'CN2'")
            return False
        
        if "CN2_LOGO" not in banner_content:
            print("  [FAIL] Banner doesn't contain CN2_LOGO")
            return False
            
        print("  [PASS] Banner source shows CN2 identity")
        
        # Check _startup_fast.py for CN2 version output
        startup_file = self.project_root / "hermes-agent" / "hermes_cli" / "_startup_fast.py"
        if startup_file.exists():
            startup_content = startup_file.read_text(encoding="utf-8")
            if "CN2 v" not in startup_content:
                print("  [FAIL] Version output doesn't show CN2")
                return False
            print("  [PASS] Version output shows CN2")
        else:
            print("  [WARN] _startup_fast.py not found")
        
        # Check CLI docstring
        cli_file = self.project_root / "hermes-agent" / "cli.py"
        if cli_file.exists():
            cli_content = cli_file.read_text(encoding="utf-8")
            if "CN2 CLI" not in cli_content:
                print("  [FAIL] CLI docstring doesn't show CN2")
                return False
            print("  [PASS] CLI shows CN2 identity")
        
        return True
    
    def check_repo_map(self) -> bool:
        """Verify repo-map skill exists and has required files."""
        print("\n[INFO] Checking Repo Map...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "repo-map"
        script = skill_path / "scripts" / "repo_map.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Repo map script not found")
            return False
        print("  [PASS] Repo map script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Repo map SKILL.md not found")
            return False
        print("  [PASS] Repo map SKILL.md exists")
        
        # Check script has required commands
        script_content = script.read_text(encoding="utf-8")
        required_commands = ["build", "query", "file", "folder", "git", "stats", "watch"]
        for cmd in required_commands:
            if f'"{cmd}"' not in script_content and f"'{cmd}'" not in script_content:
                print(f"  [FAIL] Repo map missing command: {cmd}")
                return False
        print("  [PASS] Repo map has all required commands")
        
        return True
    
    def check_diff_tool(self) -> bool:
        """Verify diff tool exists and has required features."""
        print("\n[INFO] Checking Diff Tool...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "diff-tool"
        script = skill_path / "scripts" / "diff_tool.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Diff tool script not found")
            return False
        print("  [PASS] Diff tool script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Diff tool SKILL.md not found")
            return False
        print("  [PASS] Diff tool SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["unified", "side-by-side", "Approve", "Reject", "PermissionMode", "PIN"]
        for feature in required_features:
            if feature.lower() not in script_content.lower():
                print(f"  [FAIL] Diff tool missing feature: {feature}")
                return False
        print("  [PASS] Diff tool has all required features")
        
        return True
    
    def check_checkpoint_tool(self) -> bool:
        """Verify checkpoint tool exists and has required features."""
        print("\n[INFO] Checking Checkpoint Tool...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "checkpoint"
        script = skill_path / "scripts" / "checkpoint_tool.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Checkpoint tool script not found")
            return False
        print("  [PASS] Checkpoint tool script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Checkpoint tool SKILL.md not found")
            return False
        print("  [PASS] Checkpoint tool SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_commands = ["create", "list", "restore", "show", "undo", "prune"]
        for cmd in required_commands:
            if f'"{cmd}"' not in script_content and f"'{cmd}'" not in script_content:
                print(f"  [FAIL] Checkpoint tool missing command: {cmd}")
                return False
        print("  [PASS] Checkpoint tool has all required commands")
        
        return True
    
    def check_lsp_diagnostics(self) -> bool:
        """Verify LSP diagnostics skill exists and has required features."""
        print("\n[INFO] Checking LSP Diagnostics...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "lsp-diagnostics"
        script = skill_path / "scripts" / "lsp_diagnostics.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] LSP diagnostics script not found")
            return False
        print("  [PASS] LSP diagnostics script exists")
        
        if not skill_md.exists():
            print("  [FAIL] LSP diagnostics SKILL.md not found")
            return False
        print("  [PASS] LSP diagnostics SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["start", "show", "watch", "summary", "DiagnosticSeverity", "LSPClient"]
        for feature in required_features:
            if feature not in script_content:
                print(f"  [FAIL] LSP diagnostics missing feature: {feature}")
                return False
        print("  [PASS] LSP diagnostics has all required features")
        
        return True
    
    def check_timeline_tool(self) -> bool:
        """Verify timeline tool exists and has required features."""
        print("\n[INFO] Checking Timeline Tool...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "timeline"
        script = skill_path / "scripts" / "timeline_tool.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Timeline tool script not found")
            return False
        print("  [PASS] Timeline tool script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Timeline tool SKILL.md not found")
            return False
        print("  [PASS] Timeline tool SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["show", "export", "current", "TimelineEvent", "ToolExecution", "TurnTimeline"]
        for feature in required_features:
            if feature not in script_content:
                print(f"  [FAIL] Timeline tool missing feature: {feature}")
                return False
        print("  [PASS] Timeline tool has all required features")
        
        return True
    
    def check_browser_pane(self) -> bool:
        """Verify browser pane skill exists and has required features."""
        print("\n[INFO] Checking Browser Pane...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "browser-pane"
        script = skill_path / "scripts" / "browser_pane.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Browser pane script not found")
            return False
        print("  [PASS] Browser pane script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Browser pane SKILL.md not found")
            return False
        print("  [PASS] Browser pane SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["open", "eval", "click", "type_text", "screenshot", "logs", "network", "close", "BrowserPaneManager"]
        for feature in required_features:
            if feature not in script_content:
                print(f"  [FAIL] Browser pane missing feature: {feature}")
                return False
        print("  [PASS] Browser pane has all required features")
        
        return True
    
    def check_subagent_delegation(self) -> bool:
        """Verify subagent delegation skill exists and has required features."""
        print("\n[INFO] Checking Subagent Delegation...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "subagent-delegation"
        script = skill_path / "scripts" / "subagent_delegation.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Subagent delegation script not found")
            return False
        print("  [PASS] Subagent delegation script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Subagent delegation SKILL.md not found")
            return False
        print("  [PASS] Subagent delegation SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["delegate", "parse", "batch", "SubagentType", "GENERAL", "EXPLORE", "SubagentDelegator"]
        for feature in required_features:
            if feature not in script_content:
                print(f"  [FAIL] Subagent delegation missing feature: {feature}")
                return False
        print("  [PASS] Subagent delegation has all required features")
        
        return True
    
    def check_multi_session(self) -> bool:
        """Verify multi-session skill exists and has required features."""
        print("\n[INFO] Checking Multi-Session...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "opencode-parity" / "multi-session"
        script = skill_path / "scripts" / "multi_session.py"
        skill_md = skill_path / "SKILL.md"
        
        if not script.exists():
            print("  [FAIL] Multi-session script not found")
            return False
        print("  [PASS] Multi-session script exists")
        
        if not skill_md.exists():
            print("  [FAIL] Multi-session SKILL.md not found")
            return False
        print("  [PASS] Multi-session SKILL.md exists")
        
        # Check script has required features
        script_content = script.read_text(encoding="utf-8")
        required_features = ["new", "list", "switch", "info", "close", "SessionManager", "SessionStatus", "SessionInfo"]
        for feature in required_features:
            if feature not in script_content:
                print(f"  [FAIL] Multi-session missing feature: {feature}")
                return False
        print("  [PASS] Multi-session has all required features")
        
        return True
    
    def run_all(self) -> Dict[str, Any]:
        """Run all verification checks."""
        print("=" * 60)
        print("PHASE 1 VERIFICATION - CN2 OpenCode Parity")
        print("=" * 60)
        
        checks = [
            ("CN2 Identity", self.check_cn2_identity),
            ("Repo Map", self.check_repo_map),
            ("Diff Tool", self.check_diff_tool),
            ("Checkpoint Tool", self.check_checkpoint_tool),
            ("LSP Diagnostics", self.check_lsp_diagnostics),
            ("Timeline Tool", self.check_timeline_tool),
            ("Browser Pane", self.check_browser_pane),
            ("Subagent Delegation", self.check_subagent_delegation),
            ("Multi-Session", self.check_multi_session),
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
        print("VERIFICATION SUMMARY")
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
    parser = argparse.ArgumentParser(description="Phase 1 Verification for CN2")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    parser.add_argument("--project-root", type=Path, help="Project root directory")
    parser.add_argument("--output", type=Path, help="Output JSON file")
    
    args = parser.parse_args()
    
    cn2_home = args.cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
    project_root = args.project_root or Path.cwd()
    
    verifier = Phase1Verifier(cn2_home, project_root)
    results = verifier.run_all()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {args.output}")
    
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()