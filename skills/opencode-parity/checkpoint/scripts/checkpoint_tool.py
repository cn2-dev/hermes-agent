#!/usr/bin/env python3
"""Checkpoint Tool - Per-turn git checkpoints with rollback for CN2."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime


@dataclass
class Checkpoint:
    """A single checkpoint record."""
    turn_id: str
    commit_hash: str
    message: str
    timestamp: int
    files_changed: List[str]
    diff_summary: str
    session_id: str
    user_message_preview: str


class CheckpointManager:
    """Manages git checkpoints for CN2 sessions."""

    def __init__(self, repo_root: Path, cn2_home: Optional[Path] = None):
        self.repo_root = repo_root.resolve()
        self.cn2_home = cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
        self.checkpoint_dir = self.cn2_home / "checkpoints"
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        # Verify git repo
        self._verify_git_repo()

    def _verify_git_repo(self) -> bool:
        """Verify we're in a git repository."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_root), "rev-parse", "--git-dir"],
                capture_output=True, timeout=5
            )
            return result.returncode == 0
        except Exception:
            return False

    def _run_git(self, args: List[str], capture: bool = True) -> subprocess.CompletedProcess:
        """Run a git command."""
        return subprocess.run(
            ["git", "-C", str(self.repo_root)] + args,
            capture_output=capture, text=True, timeout=30
        )

    def _get_current_branch(self) -> str:
        """Get current branch name."""
        result = self._run_git(["branch", "--show-current"])
        return result.stdout.strip() if result.returncode == 0 else "HEAD"

    def _get_status(self) -> Dict[str, List[str]]:
        """Get git status."""
        result = self._run_git(["status", "--porcelain"])
        if result.returncode != 0:
            return {"modified": [], "added": [], "deleted": [], "untracked": []}
        
        status = {"modified": [], "added": [], "deleted": [], "untracked": []}
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            code = line[:2]
            path = line[3:]
            if code.startswith("M"):
                status["modified"].append(path)
            elif code.startswith("A"):
                status["added"].append(path)
            elif code.startswith("D"):
                status["deleted"].append(path)
            elif code.startswith("?"):
                status["untracked"].append(path)
        return status

    def _create_checkpoint_commit(self, message: str) -> Optional[str]:
        """Create a checkpoint commit and return its hash."""
        # Add all changes
        self._run_git(["add", "-A"], capture=False)
        
        # Commit with checkpoint message
        result = self._run_git(["commit", "--no-verify", "-m", message], capture=False)
        if result.returncode != 0:
            return None
        
        # Get commit hash
        result = self._run_git(["rev-parse", "HEAD"])
        return result.stdout.strip() if result.returncode == 0 else None

    def _get_diff_summary(self, commit_hash: str) -> str:
        """Get a summary of changes in a commit."""
        result = self._run_git(["show", "--stat", "--oneline", commit_hash])
        if result.returncode == 0:
            lines = result.stdout.strip().split("\n")
            if len(lines) > 1:
                return lines[-1]  # Last line has the summary
        return ""

    def create_checkpoint(self, turn_id: str, session_id: str, user_message: str) -> Optional[Checkpoint]:
        """Create a checkpoint before a mutating turn."""
        # Check if there are any changes to commit
        status = self._get_status()
        all_changes = status["modified"] + status["added"] + status["deleted"] + status["untracked"]
        
        if not all_changes:
            return None  # Nothing to checkpoint
        
        # Create commit message
        msg_preview = user_message[:50].replace("\n", " ")
        commit_message = f"cn2:turn:{turn_id}:{msg_preview}"
        
        # Create checkpoint commit
        commit_hash = self._create_checkpoint_commit(commit_message)
        if not commit_hash:
            return None
        
        # Get diff summary
        diff_summary = self._get_diff_summary(commit_hash)
        
        # Create checkpoint record
        checkpoint = Checkpoint(
            turn_id=turn_id,
            commit_hash=commit_hash,
            message=commit_message,
            timestamp=int(time.time()),
            files_changed=all_changes,
            diff_summary=diff_summary,
            session_id=session_id,
            user_message_preview=msg_preview
        )
        
        # Save metadata
        self._save_checkpoint_metadata(checkpoint)
        
        return checkpoint

    def _save_checkpoint_metadata(self, checkpoint: Checkpoint):
        """Save checkpoint metadata to JSON."""
        meta_file = self.checkpoint_dir / f"{checkpoint.turn_id}.json"
        with open(meta_file, "w") as f:
            json.dump(asdict(checkpoint), f, indent=2)

    def _load_checkpoint_metadata(self, turn_id: str) -> Optional[Checkpoint]:
        """Load checkpoint metadata from JSON."""
        meta_file = self.checkpoint_dir / f"{turn_id}.json"
        if not meta_file.exists():
            return None
        try:
            with open(meta_file) as f:
                data = json.load(f)
            return Checkpoint(**data)
        except Exception:
            return None

    def list_checkpoints(self, limit: int = 50) -> List[Checkpoint]:
        """List checkpoints, most recent first."""
        checkpoints = []
        for meta_file in sorted(self.checkpoint_dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
            turn_id = meta_file.stem
            cp = self._load_checkpoint_metadata(turn_id)
            if cp:
                checkpoints.append(cp)
            if len(checkpoints) >= limit:
                break
        return checkpoints

    def restore_checkpoint(self, turn_id: str, dry_run: bool = False) -> bool:
        """Restore repository to a checkpoint."""
        checkpoint = self._load_checkpoint_metadata(turn_id)
        if not checkpoint:
            print(f"Checkpoint not found: {turn_id}")
            return False
        
        print(f"Restoring to checkpoint: {checkpoint.turn_id}")
        print(f"Commit: {checkpoint.commit_hash[:8]}")
        print(f"Message: {checkpoint.message}")
        print(f"Files: {len(checkpoint.files_changed)} changed")
        print(f"Summary: {checkpoint.diff_summary}")
        
        if dry_run:
            print("\n[DRY RUN] Would run: git restore --source={checkpoint.commit_hash} -- .")
            return True
        
        # Confirm
        confirm = input("\nProceed with restore? (y/N): ").strip().lower()
        if confirm != "y":
            print("Cancelled.")
            return False
        
        # Restore files from checkpoint commit
        result = self._run_git(["restore", "--source", checkpoint.commit_hash, "--", "."], capture=False)
        if result.returncode != 0:
            print(f"Error restoring: {result.stderr}")
            return False
        
        print("Restore complete.")
        return True

    def show_checkpoint(self, turn_id: str) -> bool:
        """Show detailed diff for a checkpoint."""
        checkpoint = self._load_checkpoint_metadata(turn_id)
        if not checkpoint:
            print(f"Checkpoint not found: {turn_id}")
            return False
        
        print(f"Checkpoint: {checkpoint.turn_id}")
        print(f"Commit: {checkpoint.commit_hash}")
        print(f"Time: {datetime.fromtimestamp(checkpoint.timestamp).strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Session: {checkpoint.session_id}")
        print(f"User message: {checkpoint.user_message_preview}")
        print(f"Files changed: {len(checkpoint.files_changed)}")
        print(f"Summary: {checkpoint.diff_summary}")
        print()
        
        # Show full diff
        result = self._run_git(["show", checkpoint.commit_hash])
        if result.returncode == 0:
            print(result.stdout)
        else:
            print(f"Error showing diff: {result.stderr}")
            return False
        
        return True

    def undo_last(self, session_id: str) -> bool:
        """Undo the last checkpoint for a session."""
        checkpoints = self.list_checkpoints()
        session_checkpoints = [cp for cp in checkpoints if cp.session_id == session_id]
        
        if not session_checkpoints:
            print("No checkpoints found for this session.")
            return False
        
        # Get the most recent
        last_checkpoint = session_checkpoints[0]
        print(f"Undoing last turn: {last_checkpoint.turn_id}")
        return self.restore_checkpoint(last_checkpoint.turn_id)

    def prune_checkpoints(self, keep: int = 50) -> int:
        """Remove old checkpoints, keeping the most recent N."""
        checkpoints = self.list_checkpoints(limit=1000)
        removed = 0
        
        for checkpoint in checkpoints[keep:]:
            meta_file = self.checkpoint_dir / f"{checkpoint.turn_id}.json"
            try:
                meta_file.unlink()
                removed += 1
            except Exception:
                pass
        
        print(f"Pruned {removed} old checkpoints (kept {keep})")
        return removed


def main():
    parser = argparse.ArgumentParser(description="CN2 Checkpoint Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # List command
    list_parser = subparsers.add_parser("list", help="List checkpoints")
    list_parser.add_argument("--limit", type=int, default=20, help="Max checkpoints to show")
    list_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    list_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore to a checkpoint")
    restore_parser.add_argument("turn_id", help="Turn ID to restore")
    restore_parser.add_argument("--dry-run", action="store_true", help="Show what would be restored")
    restore_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    restore_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Show command
    show_parser = subparsers.add_parser("show", help="Show checkpoint details")
    show_parser.add_argument("turn_id", help="Turn ID to show")
    show_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    show_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Undo command
    undo_parser = subparsers.add_parser("undo", help="Undo last checkpoint")
    undo_parser.add_argument("--session", required=True, help="Session ID")
    undo_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    undo_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Prune command
    prune_parser = subparsers.add_parser("prune", help="Prune old checkpoints")
    prune_parser.add_argument("--keep", type=int, default=50, help="Number of checkpoints to keep")
    prune_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    prune_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Create command (internal use)
    create_parser = subparsers.add_parser("create", help="Create a checkpoint (internal)")
    create_parser.add_argument("--turn-id", required=True, help="Turn ID")
    create_parser.add_argument("--session-id", required=True, help="Session ID")
    create_parser.add_argument("--message", required=True, help="User message preview")
    create_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    create_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    args = parser.parse_args()
    
    manager = CheckpointManager(args.repo, args.cn2_home)
    
    if args.command == "list":
        checkpoints = manager.list_checkpoints(limit=args.limit)
        if not checkpoints:
            print("No checkpoints found.")
            return
        
        print(f"{'TURN ID':<20} {'TIME':<20} {'COMMIT':<10} {'FILES':<6} {'MESSAGE'}")
        print("-" * 100)
        for cp in checkpoints:
            time_str = datetime.fromtimestamp(cp.timestamp).strftime('%Y-%m-%d %H:%M:%S')
            commit_short = cp.commit_hash[:8]
            files_count = len(cp.files_changed)
            print(f"{cp.turn_id:<20} {time_str:<20} {commit_short:<10} {files_count:<6} {cp.user_message_preview}")
    
    elif args.command == "restore":
        manager.restore_checkpoint(args.turn_id, dry_run=args.dry_run)
    
    elif args.command == "show":
        manager.show_checkpoint(args.turn_id)
    
    elif args.command == "undo":
        manager.undo_last(args.session)
    
    elif args.command == "prune":
        manager.prune_checkpoints(keep=args.keep)
    
    elif args.command == "create":
        cp = manager.create_checkpoint(args.turn_id, args.session_id, args.message)
        if cp:
            print(json.dumps(asdict(cp)))
        else:
            print("No changes to checkpoint", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()