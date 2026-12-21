#!/usr/bin/env python3
"""Multi-Session - Concurrent session management for CN2."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class SessionStatus(Enum):
    ACTIVE = "active"
    IDLE = "idle"
    BUSY = "busy"
    CLOSED = "closed"


@dataclass
class SessionInfo:
    """Session metadata."""
    session_id: str
    name: str
    status: SessionStatus
    created_at: int
    last_activity: int
    current_turn: Optional[str] = None
    message_count: int = 0
    token_usage: int = 0
    working_dir: str = ""
    profile: str = "default"


class SessionManager:
    """Manages CN2 sessions."""
    
    def __init__(self, cn2_home: Path):
        self.cn2_home = cn2_home
        self.sessions_dir = cn2_home / "sessions"
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.index_file = cn2_home / "sessions" / "index.json"
        self._load_index()
    
    def _load_index(self):
        """Load session index."""
        if self.index_file.exists():
            try:
                with open(self.index_file) as f:
                    self.index = json.load(f)
            except Exception:
                self.index = {}
        else:
            self.index = {}
    
    def _save_index(self):
        """Save session index."""
        with open(self.index_file, "w") as f:
            json.dump(self.index, f, indent=2)
    
    def create_session(self, name: Optional[str] = None, profile: str = "default",
                       working_dir: Optional[str] = None) -> SessionInfo:
        """Create a new session."""
        session_id = str(uuid.uuid4())
        now = int(time.time())
        
        session = SessionInfo(
            session_id=session_id,
            name=name or f"Session {len(self.index) + 1}",
            status=SessionStatus.ACTIVE,
            created_at=now,
            last_activity=now,
            working_dir=working_dir or os.getcwd(),
            profile=profile
        )
        
        self.index[session_id] = asdict(session)
        self._save_index()
        
        # Create session database
        db_path = self.sessions_dir / f"{session_id}.db"
        self._init_session_db(db_path)
        
        return session
    
    def _init_session_db(self, db_path: Path):
        """Initialize session database."""
        import sqlite3
        with sqlite3.connect(db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    turn_id TEXT,
                    metadata TEXT
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS turns (
                    turn_id TEXT PRIMARY KEY,
                    user_message TEXT NOT NULL,
                    started_at INTEGER NOT NULL,
                    completed_at INTEGER,
                    status TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS tool_calls (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    turn_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    args TEXT NOT NULL,
                    result TEXT,
                    error TEXT,
                    started_at INTEGER NOT NULL,
                    completed_at INTEGER,
                    status TEXT NOT NULL
                )
            """)
            conn.commit()
    
    def get_session(self, session_id: str) -> Optional[SessionInfo]:
        """Get session info."""
        if session_id in self.index:
            return SessionInfo(**self.index[session_id])
        return None
    
    def list_sessions(self, status: Optional[SessionStatus] = None) -> List[SessionInfo]:
        """List all sessions."""
        sessions = []
        for sid, data in self.index.items():
            session = SessionInfo(**data)
            if status is None or session.status == status:
                sessions.append(session)
        # Sort by last activity descending
        sessions.sort(key=lambda s: s.last_activity, reverse=True)
        return sessions
    
    def switch_session(self, session_id: str) -> bool:
        """Switch to a session (mark as active)."""
        if session_id not in self.index:
            return False
        
        # Mark all others as idle
        for sid, data in self.index.items():
            if data["status"] == SessionStatus.ACTIVE.value:
                data["status"] = SessionStatus.IDLE.value
        
        # Mark target as active
        self.index[session_id]["status"] = SessionStatus.ACTIVE.value
        self.index[session_id]["last_activity"] = int(time.time())
        self._save_index()
        return True
    
    def close_session(self, session_id: str, force: bool = False) -> bool:
        """Close a session."""
        if session_id not in self.index:
            return False
        
        session = SessionInfo(**self.index[session_id])
        if session.status == SessionStatus.BUSY and not force:
            print(f"Session {session_id} is busy. Use --force to close.")
            return False
        
        # Mark as closed
        self.index[session_id]["status"] = SessionStatus.CLOSED.value
        self._save_index()
        
        # Optionally remove database
        db_path = self.sessions_dir / f"{session_id}.db"
        if db_path.exists():
            db_path.unlink()
        
        return True
    
    def update_activity(self, session_id: str, turn_id: Optional[str] = None):
        """Update session activity."""
        if session_id in self.index:
            self.index[session_id]["last_activity"] = int(time.time())
            if turn_id:
                self.index[session_id]["current_turn"] = turn_id
            self._save_index()


class SessionCLI:
    """CLI interface for session management."""
    
    def __init__(self, manager: SessionManager):
        self.manager = manager
    
    def list_sessions(self, args) -> int:
        sessions = self.manager.list_sessions()
        
        if not sessions:
            print("No sessions found.")
            return 0
        
        print(f"{'SESSION ID':<36} {'NAME':<20} {'STATUS':<10} {'MESSAGES':<10} {'LAST ACTIVITY'}")
        print("-" * 100)
        
        for s in sessions:
            last_active = datetime.fromtimestamp(s.last_activity).strftime('%Y-%m-%d %H:%M:%S')
            status_marker = "→" if s.status == SessionStatus.ACTIVE else " "
            print(f"{status_marker} {s.session_id:<36} {s.name:<20} {s.status.value:<10} {s.message_count:<10} {last_active}")
        
        return 0
    
    def create_session(self, args) -> int:
        session = self.manager.create_session(
            name=args.name,
            profile=args.profile,
            working_dir=args.dir
        )
        print(f"Created session: {session.session_id} ({session.name})")
        return 0
    
    def switch_session(self, args) -> int:
        if self.manager.switch_session(args.session_id):
            print(f"Switched to session: {args.session_id}")
            return 0
        else:
            print(f"Session not found: {args.session_id}", file=sys.stderr)
            return 1
    
    def show_info(self, args) -> int:
        session = self.manager.get_session(args.session_id)
        if not session:
            print(f"Session not found: {args.session_id}", file=sys.stderr)
            return 1
        
        print(json.dumps(asdict(session), indent=2))
        return 0
    
    def close_session(self, args) -> int:
        if self.manager.close_session(args.session_id, force=args.force):
            print(f"Closed session: {args.session_id}")
            return 0
        else:
            print(f"Failed to close session: {args.session_id}", file=sys.stderr)
            return 1


def main():
    parser = argparse.ArgumentParser(description="CN2 Multi-Session Manager")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # List command
    list_parser = subparsers.add_parser("list", help="List sessions")
    list_parser.add_argument("--status", choices=[s.value for s in SessionStatus], help="Filter by status")
    
    # Create command
    create_parser = subparsers.add_parser("new", help="Create new session")
    create_parser.add_argument("--name", help="Session name")
    create_parser.add_argument("--profile", default="default", help="Profile name")
    create_parser.add_argument("--dir", help="Working directory")
    
    # Switch command
    switch_parser = subparsers.add_parser("switch", help="Switch session")
    switch_parser.add_argument("session_id", help="Session ID to switch to")
    
    # Info command
    info_parser = subparsers.add_parser("info", help="Show session info")
    info_parser.add_argument("session_id", help="Session ID")
    
    # Close command
    close_parser = subparsers.add_parser("close", help="Close session")
    close_parser.add_argument("session_id", help="Session ID")
    close_parser.add_argument("--force", action="store_true", help="Force close busy session")
    
    args = parser.parse_args()
    
    cn2_home = args.cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
    manager = SessionManager(cn2_home)
    cli = SessionCLI(manager)
    
    if args.command == "list":
        sys.exit(cli.list_sessions(args))
    elif args.command == "new":
        sys.exit(cli.create_session(args))
    elif args.command == "switch":
        sys.exit(cli.switch_session(args))
    elif args.command == "info":
        sys.exit(cli.show_info(args))
    elif args.command == "close":
        sys.exit(cli.close_session(args))


if __name__ == "__main__":
    main()