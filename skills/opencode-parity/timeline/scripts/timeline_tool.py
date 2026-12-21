#!/usr/bin/env python3
"""Timeline Tool - Collapsible execution timeline for CN2."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum
from collections import defaultdict


class EventType(Enum):
    TURN_STARTED = "turn_started"
    TURN_COMPLETED = "turn_completed"
    TOOL_STARTED = "tool_started"
    TOOL_COMPLETED = "tool_completed"
    TOOL_FAILED = "tool_failed"
    SUBAGENT_STARTED = "subagent_started"
    SUBAGENT_COMPLETED = "subagent_completed"
    USER_MESSAGE = "user_message"
    ASSISTANT_MESSAGE = "assistant_message"


class ToolStatus(Enum):
    RUNNING = "running"
    SUCCESS = "success"
    ERROR = "error"
    CANCELLED = "cancelled"


@dataclass
class TimelineEvent:
    """A single timeline event."""
    event_id: str
    event_type: EventType
    turn_id: str
    session_id: str
    timestamp: int
    parent_event_id: Optional[str] = None
    data: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.data is None:
            self.data = {}


@dataclass
class ToolExecution:
    """A tool execution record."""
    event_id: str
    turn_id: str
    tool_name: str
    args: Dict[str, Any]
    result: Optional[str] = None
    error: Optional[str] = None
    status: ToolStatus = ToolStatus.RUNNING
    started_at: int = 0
    completed_at: int = 0
    duration_ms: int = 0
    parent_tool_id: Optional[str] = None  # For nested tool calls
    subagent_id: Optional[str] = None


@dataclass
class TurnTimeline:
    """Timeline for a single turn."""
    turn_id: str
    session_id: str
    user_message: str
    started_at: int
    completed_at: Optional[int] = None
    tools: List[ToolExecution] = None
    subagents: List[str] = None  # subagent turn IDs
    
    def __post_init__(self):
        if self.tools is None:
            self.tools = []
        if self.subagents is None:
            self.subagents = []
    
    @property
    def duration_ms(self) -> int:
        if self.completed_at:
            return self.completed_at - self.started_at
        return int(time.time() * 1000) - self.started_at
    
    @property
    def has_errors(self) -> bool:
        return any(t.status == ToolStatus.ERROR for t in self.tools)


class TimelineStore:
    """Stores and retrieves timeline data from SQLite."""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS timeline_events (
                    event_id TEXT PRIMARY KEY,
                    event_type TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    timestamp INTEGER NOT NULL,
                    parent_event_id TEXT,
                    data TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timeline_turn ON timeline_events(turn_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timeline_session ON timeline_events(session_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timeline_time ON timeline_events(timestamp)
            """)
            conn.commit()
    
    def record_event(self, event: TimelineEvent):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO timeline_events (event_id, event_type, turn_id, session_id, timestamp, parent_event_id, data)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (event.event_id, event.event_type.value, event.turn_id, event.session_id, 
                  event.timestamp, event.parent_event_id, json.dumps(event.data or {})))
            conn.commit()
    
    def get_events_for_turn(self, turn_id: str) -> List[TimelineEvent]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM timeline_events WHERE turn_id = ? ORDER BY timestamp
            """, (turn_id,))
            events = []
            for row in cursor.fetchall():
                events.append(TimelineEvent(
                    event_id=row["event_id"],
                    event_type=EventType(row["event_type"]),
                    turn_id=row["turn_id"],
                    session_id=row["session_id"],
                    timestamp=row["timestamp"],
                    parent_event_id=row["parent_event_id"],
                    data=json.loads(row["data"]) if row["data"] else {}
                ))
            return events
    
    def get_events_for_session(self, session_id: str, limit: int = 1000) -> List[TimelineEvent]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM timeline_events WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?
            """, (session_id, limit))
            events = []
            for row in cursor.fetchall():
                events.append(TimelineEvent(
                    event_id=row["event_id"],
                    event_type=EventType(row["event_type"]),
                    turn_id=row["turn_id"],
                    session_id=row["session_id"],
                    timestamp=row["timestamp"],
                    parent_event_id=row["parent_event_id"],
                    data=json.loads(row["data"]) if row["data"] else {}
                ))
            return list(reversed(events))
    
    def get_recent_turns(self, session_id: str, limit: int = 50) -> List[str]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT DISTINCT turn_id FROM timeline_events 
                WHERE session_id = ? ORDER BY timestamp DESC LIMIT ?
            """, (session_id, limit))
            return [row[0] for row in cursor.fetchall()]


class TimelineRenderer:
    """Renders timeline in various formats."""
    
    def __init__(self, store: TimelineStore):
        self.store = store
    
    def build_turn_timeline(self, turn_id: str) -> Optional[TurnTimeline]:
        events = self.store.get_events_for_turn(turn_id)
        if not events:
            return None
        
        turn = None
        tools: Dict[str, ToolExecution] = {}
        
        for event in events:
            if event.event_type == EventType.TURN_STARTED:
                turn = TurnTimeline(
                    turn_id=event.turn_id,
                    session_id=event.session_id,
                    user_message=event.data.get("user_message", ""),
                    started_at=event.timestamp
                )
            elif event.event_type == EventType.TURN_COMPLETED:
                if turn:
                    turn.completed_at = event.timestamp
            elif event.event_type == EventType.TOOL_STARTED:
                tool = ToolExecution(
                    event_id=event.event_id,
                    turn_id=event.turn_id,
                    tool_name=event.data.get("tool_name", ""),
                    args=event.data.get("args", {}),
                    started_at=event.timestamp,
                    parent_tool_id=event.data.get("parent_tool_id"),
                    subagent_id=event.data.get("subagent_id")
                )
                tools[event.event_id] = tool
            elif event.event_type == EventType.TOOL_COMPLETED:
                if event.event_id in tools:
                    tool = tools[event.event_id]
                    tool.completed_at = event.timestamp
                    tool.duration_ms = event.timestamp - tool.started_at
                    tool.result = event.data.get("result")
                    tool.status = ToolStatus.SUCCESS
            elif event.event_type == EventType.TOOL_FAILED:
                if event.event_id in tools:
                    tool = tools[event.event_id]
                    tool.completed_at = event.timestamp
                    tool.duration_ms = event.timestamp - tool.started_at
                    tool.error = event.data.get("error")
                    tool.status = ToolStatus.ERROR
            elif event.event_type == EventType.SUBAGENT_STARTED:
                if turn:
                    turn.subagents.append(event.data.get("subagent_turn_id", ""))
        
        if turn:
            # Sort tools by start time
            turn.tools = sorted(tools.values(), key=lambda t: t.started_at)
        
        return turn
    
    def render_text(self, turn: TurnTimeline, errors_only: bool = False, 
                    tools_only: bool = False, expand_all: bool = False) -> str:
        lines = []
        
        if not tools_only:
            status = "✓" if not turn.has_errors else "✗"
            duration = self._format_duration(turn.duration_ms)
            preview = turn.user_message[:80].replace("\n", " ")
            lines.append(f"{status} Turn {turn.turn_id[:8]} | {duration} | {preview}")
            lines.append("─" * 80)
        
        for tool in turn.tools:
            if errors_only and tool.status != ToolStatus.ERROR:
                continue
            
            status_icon = {
                ToolStatus.SUCCESS: "✓",
                ToolStatus.ERROR: "✗",
                ToolStatus.RUNNING: "⟳",
                ToolStatus.CANCELLED: "○"
            }[tool.status]
            
            duration = self._format_duration(tool.duration_ms)
            args_preview = self._truncate_args(tool.args)
            
            lines.append(f"  {status_icon} {tool.tool_name} | {duration} | {args_preview}")
            
            # Expand if error, expand_all, or single tool
            if expand_all or tool.status == ToolStatus.ERROR or len(turn.tools) == 1:
                if tool.args:
                    lines.append(f"    Args: {json.dumps(tool.args, indent=6)[1:-1]}")
                if tool.result:
                    result_preview = tool.result[:500] + ("..." if len(tool.result) > 500 else "")
                    lines.append(f"    Result: {result_preview}")
                if tool.error:
                    lines.append(f"    Error: {tool.error}")
        
        return "\n".join(lines)
    
    def render_json(self, turn: TurnTimeline) -> str:
        return json.dumps({
            "turn_id": turn.turn_id,
            "session_id": turn.session_id,
            "user_message": turn.user_message,
            "started_at": turn.started_at,
            "completed_at": turn.completed_at,
            "duration_ms": turn.duration_ms,
            "has_errors": turn.has_errors,
            "tools": [asdict(t) for t in turn.tools],
            "subagents": turn.subagents
        }, indent=2)
    
    def _format_duration(self, ms: int) -> str:
        if ms < 1000:
            return f"{ms}ms"
        elif ms < 60000:
            return f"{ms/1000:.1f}s"
        else:
            return f"{ms/60000:.1f}m"
    
    def _truncate_args(self, args: Dict[str, Any], max_len: int = 60) -> str:
        if not args:
            return "{}"
        s = json.dumps(args, separators=(",", ":"))
        if len(s) > max_len:
            return s[:max_len-3] + "..."
        return s


def get_session_db(session_id: str, cn2_home: Path) -> Path:
    """Get the session database path."""
    return cn2_home / "sessions" / f"{session_id}.db"


def main():
    parser = argparse.ArgumentParser(description="CN2 Timeline Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Show command
    show_parser = subparsers.add_parser("show", help="Show timeline")
    show_parser.add_argument("--turn", help="Specific turn ID")
    show_parser.add_argument("--session", help="Session ID (default: current)")
    show_parser.add_argument("--errors-only", action="store_true", help="Show only errors")
    show_parser.add_argument("--tools-only", action="store_true", help="Show only tools")
    show_parser.add_argument("--expand-all", action="store_true", help="Expand all tool cards")
    show_parser.add_argument("--format", choices=["text", "json"], default="text")
    show_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    show_parser.add_argument("--limit", type=int, default=20, help="Max turns to show")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export timeline")
    export_parser.add_argument("--session", help="Session ID")
    export_parser.add_argument("--format", choices=["json", "html"], default="json")
    export_parser.add_argument("--output", help="Output file")
    export_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Current command (show current turn)
    current_parser = subparsers.add_parser("current", help="Show current turn timeline")
    current_parser.add_argument("--session", help="Session ID")
    current_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    args = parser.parse_args()
    
    cn2_home = args.cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
    
    # Determine session
    session_id = args.session
    if not session_id:
        # Try to find active session
        sessions_dir = cn2_home / "sessions"
        if sessions_dir.exists():
            session_files = list(sessions_dir.glob("*.db"))
            if session_files:
                # Use most recent
                session_id = max(session_files, key=lambda f: f.stat().st_mtime).stem
    
    if not session_id:
        print("No session found", file=sys.stderr)
        sys.exit(1)
    
    db_path = get_session_db(session_id, cn2_home)
    if not db_path.exists():
        print(f"Session database not found: {db_path}", file=sys.stderr)
        sys.exit(1)
    
    store = TimelineStore(db_path)
    renderer = TimelineRenderer(store)
    
    if args.command == "show":
        if args.turn:
            turn = renderer.build_turn_timeline(args.turn)
            if not turn:
                print(f"Turn not found: {args.turn}", file=sys.stderr)
                sys.exit(1)
            
            if args.format == "json":
                print(renderer.render_json(turn))
            else:
                print(renderer.render_text(turn, errors_only=args.errors_only, 
                                         tools_only=args.tools_only, expand_all=args.expand_all))
        else:
            # Show recent turns
            turn_ids = store.get_recent_turns(session_id, limit=args.limit)
            for i, turn_id in enumerate(turn_ids):
                turn = renderer.build_turn_timeline(turn_id)
                if turn:
                    if i > 0:
                        print()
                    print(renderer.render_text(turn, errors_only=args.errors_only,
                                             tools_only=args.tools_only, expand_all=args.expand_all))
    
    elif args.command == "export":
        turn_ids = store.get_recent_turns(session_id, limit=1000)
        timeline_data = {
            "session_id": session_id,
            "exported_at": int(time.time()),
            "turns": []
        }
        
        for turn_id in turn_ids:
            turn = renderer.build_turn_timeline(turn_id)
            if turn:
                timeline_data["turns"].append(json.loads(renderer.render_json(turn)))
        
        output = json.dumps(timeline_data, indent=2)
        
        if args.output:
            Path(args.output).write_text(output)
            print(f"Exported to {args.output}")
        else:
            print(output)
    
    elif args.command == "current":
        # Show most recent turn
        turn_ids = store.get_recent_turns(session_id, limit=1)
        if turn_ids:
            turn = renderer.build_turn_timeline(turn_ids[0])
            if turn:
                print(renderer.render_text(turn, expand_all=True))
        else:
            print("No turns found for this session")


if __name__ == "__main__":
    main()