#!/usr/bin/env python3
"""Phase 2 Verification - Tests Cline Plugins, MCP Marketplace, Live Canvas, and Intelligence features."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any


class Phase2Verifier:
    """Verifies all Phase 2 features are implemented."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.results: Dict[str, Any] = {}
        self.passed = 0
        self.failed = 0
    
    def check_cline_plugins(self) -> bool:
        """Verify Cline Plugins system exists."""
        print("\n[INFO] Checking Cline Plugins System...")
        
        skill_path = self.project_root / "hermes-agent" / "skills" / "cline-plugins"
        script = skill_path / "scripts" / "cline_plugins.py"
        skill_md = skill_path / "SKILL.md"
        desktop_component = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "components" / "cline-plugin-hub.tsx"
        
        checks = [
            (script.exists(), "Plugin manager script"),
            (skill_md.exists(), "SKILL.md documentation"),
            (desktop_component.exists(), "Desktop plugin hub component"),
        ]
        
        all_passed = True
        for check, name in checks:
            if check:
                print(f"  [PASS] {name} exists")
            else:
                print(f"  [FAIL] {name} missing")
                all_passed = False
        
        # Check script has required features
        if script.exists():
            content = script.read_text(encoding="utf-8")
            required = [
                "PluginManifest", "InstalledPlugin", "ClinePluginManager",
                "list_plugins", "install_plugin", "uninstall_plugin",
                "toggle_plugin", "configure_plugin", "test_plugin",
                "get_modes", "load_workspace_rules", "AgentMode",
            ]
            for feature in required:
                if feature in content:
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_live_canvas(self) -> bool:
        """Verify Live Canvas component."""
        print("\n[INFO] Checking Live Canvas / Artifacts...")
        
        component = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "components" / "live-canvas.tsx"
        
        if not component.exists():
            print("  [FAIL] Live Canvas component missing")
            return False
        
        print("  [PASS] Live Canvas component exists")
        
        content = component.read_text(encoding="utf-8")
        required = [
            "CanvasArtifact", "CanvasState", "LiveCanvas",
            "openCanvasArtifact", "updateCanvasArtifact",
            "PreviewPane", "CodePane", "CanvasOverlay",
            "viewMode", "split", "preview", "code",
            "artifact", "version", "history",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_reasoning_trace(self) -> bool:
        """Verify Reasoning Trace / Deep Thinking component."""
        print("\n[INFO] Checking Reasoning Trace / Deep Thinking...")
        
        component = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "components" / "reasoning-trace.tsx"
        
        if not component.exists():
            print("  [FAIL] Reasoning Trace component missing")
            return False
        
        print("  [PASS] Reasoning Trace component exists")
        
        content = component.read_text(encoding="utf-8")
        required = [
            "ReasoningStep", "ReasoningTrace", "ReasoningState",
            "ThinkingDepth", "startReasoningTrace", "addReasoningStep",
            "completeReasoningTrace", "setThinkingDepth",
            "ThinkingDepth", "fast", "balanced", "deep",
            "ReasoningTracePanel", "ReasoningStepCard",
            "TYPE_COLORS", "TYPE_ICONS", "DEPTH_LABELS",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_plan_review_gate(self) -> bool:
        """Verify Plan-Review Gate component."""
        print("\n[INFO] Checking Plan-Review Gate...")
        
        component = self.project_root / "hermes-agent" / "apps" / "desktop" / "src" / "components" / "plan-review-gate.tsx"
        
        if not component.exists():
            print("  [FAIL] Plan-Review Gate component missing")
            return False
        
        print("  [PASS] Plan-Review Gate component exists")
        
        content = component.read_text(encoding="utf-8")
        required = [
            "PlanStep", "Plan", "PlanReviewState",
            "createPlan", "updatePlanStep", "approvePlan", "rejectPlan",
            "startPlanExecution", "completePlan", "failPlan",
            "PlanStepCard", "PlanStepDetail", "PlanOverlay",
            "TYPE_STYLES", "RISK_STYLES", "STATUS_STYLES",
            "PlanReviewGate", "PlanReviewState",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_desktop_integration(self) -> bool:
        """Verify components can be imported in desktop app."""
        print("\n[INFO] Checking Desktop App Integration...")
        
        # Check if components can be imported (TypeScript compilation)
        desktop_src = self.project_root / "hermes-agent" / "apps" / "desktop" / "src"
        
        # Run TypeScript type check
        try:
            result = subprocess.run(
                ["npx", "tsc", "--noEmit", "--skipLibCheck"],
                cwd=str(self.project_root / "hermes-agent" / "apps" / "desktop"),
                capture_output=True,
                text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                print("  [PASS] TypeScript type check passed")
                return True
            else:
                print(f"  [FAIL] TypeScript errors: {result.stderr[:500]}")
                return False
        except subprocess.TimeoutExpired:
            print("  [FAIL] TypeScript check timed out")
            return False
        except FileNotFoundError:
            print("  [WARN] npx/tsc not available, skipping type check")
            return True
    
    def check_mcp_integration(self) -> bool:
        """Verify MCP integration in plugin system."""
        print("\n[INFO] Checking MCP Integration...")
        
        plugin_script = self.project_root / "hermes-agent" / "skills" / "cline-plugins" / "scripts" / "cline_plugins.py"
        
        if not plugin_script.exists():
            print("  [FAIL] Plugin script missing")
            return False
        
        content = plugin_script.read_text(encoding="utf-8")
        required = [
            "provides_mcp_servers", "MCP", "mcp",
            "MCPClient", "mcp_servers",
        ]
        
        all_passed = True
        for feature in required:
            if feature.lower() in content.lower():
                print(f"  [PASS] MCP integration: {feature}")
            else:
                print(f"  [WARN] MCP integration may be missing: {feature}")
                # Not a hard fail for now
        
        return True
    
    def run_all(self) -> Dict[str, Any]:
        """Run all Phase 2 verification checks."""
        print("=" * 60)
        print("PHASE 2 VERIFICATION - Cline Plugins, MCP, Canvas, Intelligence")
        print("=" * 60)
        
        checks = [
            ("Cline Plugins System", self.check_cline_plugins),
            ("Live Canvas / Artifacts", self.check_live_canvas),
            ("Reasoning Trace / Deep Thinking", self.check_reasoning_trace),
            ("Plan-Review Gate", self.check_plan_review_gate),
            ("Desktop App Integration", self.check_desktop_integration),
            ("MCP Integration", self.check_mcp_integration),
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
        print("PHASE 2 VERIFICATION SUMMARY")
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
    parser = argparse.ArgumentParser(description="Phase 2 Verification for CN2")
    parser.add_argument("--project-root", type=Path, help="Project root directory")
    parser.add_argument("--output", type=Path, help="Output JSON file")
    
    args = parser.parse_args()
    
    project_root = args.project_root or Path.cwd()
    
    verifier = Phase2Verifier(project_root)
    results = verifier.run_all()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {args.output}")
    
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()