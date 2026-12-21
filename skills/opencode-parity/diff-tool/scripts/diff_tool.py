#!/usr/bin/env python3
"""Diff Tool - Unified/side-by-side diffs with approval gates for CN2."""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum


class DiffMode(Enum):
    UNIFIED = "unified"
    SIDE_BY_SIDE = "side-by-side"


class ApprovalDecision(Enum):
    APPROVE = "approve"
    REJECT = "reject"
    EDIT = "edit"
    SKIP = "skip"


class PermissionMode(Enum):
    AUTO = "auto"
    ASK = "ask"
    DENY = "deny"
    PIN = "pin"


@dataclass
class DiffHunk:
    """A single diff hunk."""
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: List[Tuple[str, str]]  # (prefix, content) where prefix is ' ', '+', '-', '?'


@dataclass
class FileDiff:
    """Diff for a single file."""
    file_path: str
    old_content: str
    new_content: str
    hunks: List[DiffHunk]
    is_binary: bool = False
    is_new: bool = False
    is_deleted: bool = False


@dataclass
class ApprovalPolicy:
    """Permission policy configuration."""
    default_mode: PermissionMode = PermissionMode.ASK
    tier1_auto: bool = True
    tier2_mode: PermissionMode = PermissionMode.ASK
    tier3_mode: PermissionMode = PermissionMode.DENY
    patterns: Dict[str, PermissionMode] = None
    pin_config: Dict[str, Any] = None

    def __post_init__(self):
        if self.patterns is None:
            self.patterns = {}
        if self.pin_config is None:
            self.pin_config = {
                "enabled": True,
                "length": 6,
                "attempts": 3,
                "lockout_seconds": 300
            }

    def get_mode_for_file(self, file_path: str) -> PermissionMode:
        """Get permission mode for a specific file."""
        # Check patterns (most specific first)
        for pattern, mode in sorted(self.patterns.items(), key=lambda x: -len(x[0])):
            if self._match_pattern(file_path, pattern):
                return mode
        return self.default_mode

    def _match_pattern(self, file_path: str, pattern: str) -> bool:
        """Match file path against glob pattern."""
        # Convert glob to regex
        regex = pattern.replace(".", r"\.").replace("*", ".*").replace("?", ".")
        return re.fullmatch(regex, file_path) is not None


@dataclass
class DiffResult:
    """Result of a diff operation."""
    file_path: str
    decision: ApprovalDecision
    applied: bool = False
    error: Optional[str] = None


class DiffEngine:
    """Core diff computation and rendering engine."""

    def __init__(self, tab_size: int = 4):
        self.tab_size = tab_size

    def compute_diff(self, old_content: str, new_content: str, file_path: str) -> FileDiff:
        """Compute unified diff between two strings."""
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)
        
        # Check for binary
        if self._is_binary(old_content) or self._is_binary(new_content):
            return FileDiff(
                file_path=file_path,
                old_content=old_content,
                new_content=new_content,
                hunks=[],
                is_binary=True
            )
        
        # Check for new/deleted file
        is_new = len(old_lines) == 0
        is_deleted = len(new_lines) == 0
        
        # Compute unified diff
        diff = list(difflib.unified_diff(
            old_lines, new_lines,
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm=""
        ))
        
        # Parse hunks
        hunks = self._parse_hunks(diff)
        
        return FileDiff(
            file_path=file_path,
            old_content=old_content,
            new_content=new_content,
            hunks=hunks,
            is_new=is_new,
            is_deleted=is_deleted
        )

    def _is_binary(self, content: str) -> bool:
        """Check if content appears binary."""
        if not content:
            return False
        # Check for null bytes
        if '\x00' in content:
            return True
        # Check for high ratio of non-printable chars
        printable = sum(1 for c in content[:1000] if c.isprintable() or c in '\n\r\t')
        return printable / min(len(content), 1000) < 0.7

    def _parse_hunks(self, diff_lines: List[str]) -> List[DiffHunk]:
        """Parse unified diff output into hunks."""
        hunks = []
        current_hunk = None
        
        for line in diff_lines:
            if line.startswith("@@"):
                # Save previous hunk
                if current_hunk:
                    hunks.append(current_hunk)
                
                # Parse hunk header: @@ -old_start,old_count +new_start,new_count @@
                match = re.match(r"@@\s+-(\d+),?(\d*)\s+\+(\d+),?(\d*)\s+@@", line)
                if match:
                    old_start = int(match.group(1))
                    old_count = int(match.group(2)) if match.group(2) else 1
                    new_start = int(match.group(3))
                    new_count = int(match.group(4)) if match.group(4) else 1
                    current_hunk = DiffHunk(
                        old_start=old_start,
                        old_count=old_count,
                        new_start=new_start,
                        new_count=new_count,
                        lines=[]
                    )
            elif current_hunk and line:
                prefix = line[0] if line else ' '
                content = line[1:] if len(line) > 1 else ""
                current_hunk.lines.append((prefix, content))
        
        if current_hunk:
            hunks.append(current_hunk)
        
        return hunks

    def render_unified(self, file_diff: FileDiff, context_lines: int = 3) -> str:
        """Render unified diff format."""
        if file_diff.is_binary:
            return f"Binary file {file_diff.file_path} differs"
        
        if file_diff.is_new:
            return self._render_new_file(file_diff)
        if file_diff.is_deleted:
            return self._render_deleted_file(file_diff)
        
        output = []
        output.append(f"--- a/{file_diff.file_path}")
        output.append(f"+++ b/{file_diff.file_path}")
        
        for hunk in file_diff.hunks:
            output.append(f"@@ -{hunk.old_start},{hunk.old_count} +{hunk.new_start},{hunk.new_count} @@")
            for prefix, content in hunk.lines:
                output.append(f"{prefix}{content}")
        
        return "\n".join(output)

    def render_side_by_side(self, file_diff: FileDiff, width: int = 80) -> str:
        """Render side-by-side diff format."""
        if file_diff.is_binary:
            return f"Binary file {file_diff.file_path} differs"
        
        if file_diff.is_new:
            return self._render_new_file_side_by_side(file_diff, width)
        if file_diff.is_deleted:
            return self._render_deleted_file_side_by_side(file_diff, width)
        
        # Build line-by-line comparison
        old_lines = file_diff.old_content.splitlines(keepends=False)
        new_lines = file_diff.new_content.splitlines(keepends=False)
        
        # Use difflib to get opcode-level changes
        matcher = difflib.SequenceMatcher(None, old_lines, new_lines)
        
        output = []
        output.append(f"{'OLD':<{width}} | {'NEW':<{width}}")
        output.append("-" * (width * 2 + 3))
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal":
                for k in range(i1, i2):
                    line = old_lines[k]
                    output.append(f"{line:<{width}} | {line:<{width}}")
            elif tag == "delete":
                for k in range(i1, i2):
                    line = old_lines[k]
                    output.append(f"\033[31m{line:<{width}}\033[0m | {'':<{width}}")
            elif tag == "insert":
                for k in range(j1, j2):
                    line = new_lines[k]
                    output.append(f"{'':<{width}} | \033[32m{line:<{width}}\033[0m")
            elif tag == "replace":
                max_len = max(i2 - i1, j2 - j1)
                for k in range(max_len):
                    old_line = old_lines[i1 + k] if i1 + k < i2 else ""
                    new_line = new_lines[j1 + k] if j1 + k < j2 else ""
                    if old_line:
                        output.append(f"\033[31m{old_line:<{width}}\033[0m | ", end="")
                    else:
                        output.append(f"{'':<{width}} | ", end="")
                    if new_line:
                        output.append(f"\033[32m{new_line:<{width}}\033[0m")
                    else:
                        output.append(f"{'':<{width}}")
        
        return "\n".join(output)

    def _render_new_file(self, file_diff: FileDiff) -> str:
        output = [f"--- /dev/null", f"+++ b/{file_diff.file_path}"]
        lines = file_diff.new_content.splitlines(keepends=False)
        output.append(f"@@ -0,0 +1,{len(lines)} @@")
        for line in lines:
            output.append(f"+{line}")
        return "\n".join(output)

    def _render_deleted_file(self, file_diff: FileDiff) -> str:
        output = [f"--- a/{file_diff.file_path}", f"+++ /dev/null"]
        lines = file_diff.old_content.splitlines(keepends=False)
        output.append(f"@@ -1,{len(lines)} +0,0 @@")
        for line in lines:
            output.append(f"-{line}")
        return "\n".join(output)

    def _render_new_file_side_by_side(self, file_diff: FileDiff, width: int) -> str:
        lines = file_diff.new_content.splitlines(keepends=False)
        output = [f"{'':<{width}} | {'NEW':<{width}}", "-" * (width * 2 + 3)]
        for line in lines:
            output.append(f"{'':<{width}} | \033[32m{line:<{width}}\033[0m")
        return "\n".join(output)

    def _render_deleted_file_side_by_side(self, file_diff: FileDiff, width: int) -> str:
        lines = file_diff.old_content.splitlines(keepends=False)
        output = [f"{'OLD':<{width}} | {'':<{width}}", "-" * (width * 2 + 3)]
        for line in lines:
            output.append(f"\033[31m{line:<{width}}\033[0m | {'':<{width}}")
        return "\n".join(output)


class ApprovalGate:
    """Handles approval decisions based on policy."""

    def __init__(self, policy: ApprovalPolicy):
        self.policy = policy
        self.pin_attempts = 0
        self.pin_locked_until = 0

    def check_approval(self, file_path: str, tier: int = 2) -> Tuple[PermissionMode, str]:
        """Check if approval is needed and return mode + reason."""
        mode = self.policy.get_mode_for_file(file_path)
        
        # Tier 1 (read-only) always auto if configured
        if tier == 1 and self.policy.tier1_auto:
            return PermissionMode.AUTO, "Tier 1 (read-only) auto-approved"
        
        # Tier 3 (destructive) uses tier3_mode
        if tier == 3:
            mode = self.policy.tier3_mode
        
        # Tier 2 uses tier2_mode or file-specific pattern
        elif tier == 2:
            if mode == self.policy.default_mode:
                mode = self.policy.tier2_mode
        
        reason = self._get_reason(mode, tier)
        return mode, reason

    def _get_reason(self, mode: PermissionMode, tier: int) -> str:
        reasons = {
            PermissionMode.AUTO: f"Auto-approved (tier {tier})",
            PermissionMode.ASK: f"Requires confirmation (tier {tier})",
            PermissionMode.DENY: f"Blocked by policy (tier {tier})",
            PermissionMode.PIN: f"Requires PIN (tier {tier})",
        }
        return reasons.get(mode, f"Mode: {mode.value}")

    def request_approval(self, file_diff: FileDiff, tier: int = 2) -> ApprovalDecision:
        """Request approval for a file diff (interactive)."""
        mode, reason = self.check_approval(file_diff.file_path, tier)
        
        print(f"\n{'='*60}")
        print(f"File: {file_diff.file_path}")
        print(f"Policy: {mode.value.upper()} - {reason}")
        print(f"{'='*60}")
        
        if mode == PermissionMode.AUTO:
            print("Auto-approving...")
            return ApprovalDecision.APPROVE
        
        if mode == PermissionMode.DENY:
            print("Blocked by policy.")
            return ApprovalDecision.REJECT
        
        if mode == PermissionMode.PIN:
            if not self._verify_pin():
                return ApprovalDecision.REJECT
            # After PIN, fall through to ASK
        
        # ASK mode - show diff and prompt
        print("\nProposed changes:")
        print("-" * 60)
        engine = DiffEngine()
        print(engine.render_unified(file_diff))
        print("-" * 60)
        
        while True:
            choice = input("\nApprove (A), Reject (R), Edit (E), Skip (S)? ").strip().upper()
            if choice in ("A", "APPROVE"):
                return ApprovalDecision.APPROVE
            elif choice in ("R", "REJECT"):
                return ApprovalDecision.REJECT
            elif choice in ("E", "EDIT"):
                return ApprovalDecision.EDIT
            elif choice in ("S", "SKIP"):
                return ApprovalDecision.SKIP
            else:
                print("Invalid choice. Use A/R/E/S.")

    def _verify_pin(self) -> bool:
        """Verify PIN entry."""
        import time
        
        if self.pin_locked_until > time.time():
            remaining = int(self.pin_locked_until - time.time())
            print(f"PIN locked. Try again in {remaining}s.")
            return False
        
        pin_length = self.policy.pin_config["length"]
        max_attempts = self.policy.pin_config["attempts"]
        lockout = self.policy.pin_config["lockout_seconds"]
        
        # In real implementation, PIN would be stored securely
        # For now, use a simple env var or config
        expected_pin = os.environ.get("CN2_APPROVAL_PIN", "123456")[:pin_length]
        
        for attempt in range(max_attempts):
            entered = input(f"Enter {pin_length}-digit PIN: ").strip()
            if entered == expected_pin:
                self.pin_attempts = 0
                return True
            else:
                self.pin_attempts += 1
                remaining = max_attempts - self.pin_attempts
                if remaining > 0:
                    print(f"Incorrect PIN. {remaining} attempts remaining.")
                else:
                    print(f"Too many failed attempts. Locked for {lockout}s.")
                    self.pin_locked_until = time.time() + lockout
        
        return False


def apply_diff(file_diff: FileDiff, dry_run: bool = False) -> bool:
    """Apply the diff to the actual file."""
    file_path = Path(file_diff.file_path)
    
    if file_diff.is_deleted:
        if not dry_run:
            file_path.unlink(missing_ok=True)
        print(f"Deleted: {file_path}")
        return True
    
    if dry_run:
        print(f"Would write: {file_path}")
        return True
    
    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write new content
    file_path.write_text(file_diff.new_content, encoding="utf-8")
    print(f"Applied: {file_path}")
    return True


def main():
    parser = argparse.ArgumentParser(description="CN2 Diff Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Diff command
    diff_parser = subparsers.add_parser("diff", help="Compute and render diff")
    diff_parser.add_argument("old_file", help="Original file")
    diff_parser.add_argument("new_file", help="New file (or - for stdin)")
    diff_parser.add_argument("--mode", choices=["unified", "side-by-side"], default="unified")
    diff_parser.add_argument("--output", help="Output file (default: stdout)")
    
    # Approve command
    approve_parser = subparsers.add_parser("approve", help="Interactive approval for diff")
    approve_parser.add_argument("old_file", help="Original file")
    approve_parser.add_argument("new_file", help="New file")
    approve_parser.add_argument("--tier", type=int, default=2, choices=[1, 2, 3], help="Approval tier")
    approve_parser.add_argument("--apply", action="store_true", help="Apply if approved")
    
    # Policy command
    policy_parser = subparsers.add_parser("policy", help="Show/configure approval policy")
    policy_parser.add_argument("--config", help="Config file path")
    policy_parser.add_argument("--set-pattern", nargs=2, metavar=("PATTERN", "MODE"), help="Set pattern mode")
    
    args = parser.parse_args()
    
    engine = DiffEngine()
    policy = ApprovalPolicy()
    
    # Load policy from config if provided
    if hasattr(args, 'config') and args.config:
        import yaml
        with open(args.config) as f:
            config = yaml.safe_load(f)
            if config and "permissions" in config:
                perm = config["permissions"]
                policy.default_mode = PermissionMode(perm.get("default_mode", "ask"))
                policy.tier1_auto = perm.get("tier1_auto", True)
                policy.tier2_mode = PermissionMode(perm.get("tier2_mode", "ask"))
                policy.tier3_mode = PermissionMode(perm.get("tier3_mode", "deny"))
                policy.patterns = {k: PermissionMode(v) for k, v in perm.get("patterns", {}).items()}
                policy.pin_config = perm.get("pin", policy.pin_config)
    
    if args.command == "diff":
        old_content = Path(args.old_file).read_text(encoding="utf-8")
        new_content = sys.stdin.read() if args.new_file == "-" else Path(args.new_file).read_text(encoding="utf-8")
        
        file_diff = engine.compute_diff(old_content, new_content, args.old_file)
        
        if args.mode == "side-by-side":
            output = engine.render_side_by_side(file_diff)
        else:
            output = engine.render_unified(file_diff)
        
        if args.output:
            Path(args.output).write_text(output, encoding="utf-8")
        else:
            print(output)
    
    elif args.command == "approve":
        old_content = Path(args.old_file).read_text(encoding="utf-8")
        new_content = Path(args.new_file).read_text(encoding="utf-8")
        
        file_diff = engine.compute_diff(old_content, new_content, args.old_file)
        
        gate = ApprovalGate(policy)
        decision = gate.request_approval(file_diff, tier=args.tier)
        
        print(f"\nDecision: {decision.value.upper()}")
        
        if decision == ApprovalDecision.APPROVE and args.apply:
            apply_diff(file_diff)
            print("Changes applied.")
        elif decision == ApprovalDecision.EDIT:
            print("Edit mode not yet implemented.")
    
    elif args.command == "policy":
        if args.set_pattern:
            pattern, mode_str = args.set_pattern
            policy.patterns[pattern] = PermissionMode(mode_str)
            print(f"Set {pattern} -> {mode_str}")
        else:
            # Print current policy
            print(json.dumps({
                "default_mode": policy.default_mode.value,
                "tier1_auto": policy.tier1_auto,
                "tier2_mode": policy.tier2_mode.value,
                "tier3_mode": policy.tier3_mode.value,
                "patterns": {k: v.value for k, v in policy.patterns.items()},
                "pin": policy.pin_config
            }, indent=2))


if __name__ == "__main__":
    main()