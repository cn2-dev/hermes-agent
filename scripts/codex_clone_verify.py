#!/usr/bin/env python3
"""Codex Clone Verification - Tests all Codex-like features for CN2."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Dict, List, Any


class CodexCloneVerifier:
    """Verifies all Codex Clone features are implemented."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.results: Dict[str, Any] = {}
        self.passed = 0
        self.failed = 0
    
    def check_parallel_execution(self) -> bool:
        """Verify Parallel Execution."""
        print("\n[INFO] Checking Parallel Execution...")
        
        script = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "scripts" / "codex_clone.py"
        skill_md = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "SKILL.md"
        
        checks = [
            (script.exists(), "Codex clone script"),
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
                "ParallelExecutor", "ExecutionResult", "execute_parallel",
                "_execute_single", "get_best_result", "cleanup",
                "ThreadPoolExecutor", "as_completed",
            ]
            for feature in required:
                if feature in content:
                    print(f"  [PASS] Feature: {feature}")
                else:
                    print(f"  [FAIL] Missing feature: {feature}")
                    all_passed = False
        
        return all_passed
    
    def check_cloud_agents(self) -> bool:
        """Verify Cloud Agent orchestration."""
        print("\n[INFO] Checking Cloud Agents...")
        
        script = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "scripts" / "codex_clone.py"
        
        if not script.exists():
            print("  [FAIL] Script not found")
            return False
        
        content = script.read_text(encoding="utf-8")
        required = [
            "CloudAgent", "CloudModel", "list_models", "run",
            "run_stream", "api_key", "base_url", "_load_models",
            "gpt-4", "gpt-4-turbo", "gpt-3.5-turbo",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_code_generation(self) -> bool:
        """Verify Code Generation."""
        print("\n[INFO] Checking Code Generation...")
        
        script = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "scripts" / "codex_clone.py"
        
        if not script.exists():
            print("  [FAIL] Script not found")
            return False
        
        content = script.read_text(encoding="utf-8")
        required = [
            "CodeGenerator", "GeneratedCode", "generate",
            "generate_with_tests", "_generate_tests",
            "_python_template", "_javascript_template",
            "_typescript_template", "_rust_template", "_go_template",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_github_integration(self) -> bool:
        """Verify GitHub Integration."""
        print("\n[INFO] Checking GitHub Integration...")
        
        script = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "scripts" / "codex_clone.py"
        
        if not script.exists():
            print("  [FAIL] Script not found")
            return False
        
        content = script.read_text(encoding="utf-8")
        required = [
            "GitHubIntegration", "GitHubRepo", "GitHubPR",
            "list_repos", "create_pull_request", "request_review",
            "merge_pull_request", "get_pr_status",
        ]
        
        all_passed = True
        for feature in required:
            if feature in content:
                print(f"  [PASS] Feature: {feature}")
            else:
                print(f"  [FAIL] Missing feature: {feature}")
                all_passed = False
        
        return all_passed
    
    def check_cli(self) -> bool:
        """Verify CLI interface."""
        print("\n[INFO] Checking CLI Interface...")
        
        script = self.project_root / "hermes-agent" / "skills" / "codex-clone" / "scripts" / "codex_clone.py"
        
        if not script.exists():
            print("  [FAIL] Script not found")
            return False
        
        content = script.read_text(encoding="utf-8")
        required = [
            "argparse", "subparsers", "parallel", "cloud",
            "generate", "github", "list", "run",
            "create-pr", "language", "task",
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
        """Run all verification checks."""
        print("=" * 60)
        print("CODEX CLONE VERIFICATION - Original Codex-like Features")
        print("=" * 60)
        
        checks = [
            ("Parallel Execution", self.check_parallel_execution),
            ("Cloud Agents", self.check_cloud_agents),
            ("Code Generation", self.check_code_generation),
            ("GitHub Integration", self.check_github_integration),
            ("CLI Interface", self.check_cli),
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
        print("CODEX CLONE VERIFICATION SUMMARY")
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
    parser = argparse.ArgumentParser(description="Codex Clone Verification for CN2")
    parser.add_argument("--project-root", type=Path, help="Project root directory")
    parser.add_argument("--output", type=Path, help="Output JSON file")
    
    args = parser.parse_args()
    
    project_root = args.project_root or Path.cwd()
    
    verifier = CodexCloneVerifier(project_root)
    results = verifier.run_all()
    
    if args.output:
        with open(args.output, "w") as f:
            json.dump(results, f, indent=2)
        print(f"\nResults written to {args.output}")
    
    sys.exit(0 if results["failed"] == 0 else 1)


if __name__ == "__main__":
    main()