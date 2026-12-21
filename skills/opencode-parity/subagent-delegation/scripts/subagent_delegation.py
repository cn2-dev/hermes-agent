#!/usr/bin/env python3
"""Subagent Delegation - @general / @explore for CN2."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import uuid
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
from enum import Enum
from concurrent.futures import ThreadPoolExecutor


class SubagentType(Enum):
    GENERAL = "general"
    EXPLORE = "explore"


@dataclass
class SubagentTask:
    """A subagent task."""
    task_id: str
    subagent_type: SubagentType
    prompt: str
    parent_session_id: str
    parent_turn_id: str
    toolsets: List[str]
    status: str = "pending"
    result: Optional[str] = None
    error: Optional[str] = None
    started_at: int = 0
    completed_at: int = 0


@dataclass
class DelegationResult:
    """Result of a delegation."""
    task_id: str
    subagent_type: SubagentType
    success: bool
    result: Optional[str] = None
    error: Optional[str] = None
    duration_ms: int = 0


class SubagentDelegator:
    """Manages subagent delegation."""
    
    # Toolsets for each subagent type
    TOOLSETS = {
        SubagentType.GENERAL: [
            "web", "terminal", "file", "search", "browser", 
            "code_execution", "skills", "memory", "todo"
        ],
        SubagentType.EXPLORE: [
            "search", "file", "repo_map", "read", "grep", "glob"
        ]
    }
    
    # Max concurrent subagents
    MAX_CONCURRENT = 5
    
    def __init__(self, cn2_home: Path):
        self.cn2_home = cn2_home
        self.executor = ThreadPoolExecutor(max_workers=self.MAX_CONCURRENT)
    
    def parse_mentions(self, text: str) -> List[Tuple[SubagentType, str]]:
        """Parse @general and @explore mentions from text."""
        mentions = []
        
        # Pattern: @general <task> or @explore <query>
        pattern = r'@(general|explore)\s+(.+?)(?:\s+@|$)'
        matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
        
        for match in matches:
            subagent_type = SubagentType.GENERAL if match[0].lower() == "general" else SubagentType.EXPLORE
            prompt = match[1].strip()
            if prompt:
                mentions.append((subagent_type, prompt))
        
        return mentions
    
    def create_subagent_task(self, subagent_type: SubagentType, prompt: str,
                            parent_session_id: str, parent_turn_id: str) -> SubagentTask:
        """Create a subagent task."""
        return SubagentTask(
            task_id=str(uuid.uuid4())[:8],
            subagent_type=subagent_type,
            prompt=prompt,
            parent_session_id=parent_session_id,
            parent_turn_id=parent_turn_id,
            toolsets=self.TOOLSETS[subagent_type]
        )
    
    def execute_subagent(self, task: SubagentTask) -> DelegationResult:
        """Execute a subagent task (blocking)."""
        import time
        start = time.time()
        
        try:
            # In real implementation, this would spawn a CN2 subprocess
            # with the appropriate toolsets and prompt
            # For now, simulate
            result = self._run_subagent_simulation(task)
            
            return DelegationResult(
                task_id=task.task_id,
                subagent_type=task.subagent_type,
                success=True,
                result=result,
                duration_ms=int((time.time() - start) * 1000)
            )
        except Exception as e:
            return DelegationResult(
                task_id=task.task_id,
                subagent_type=task.subagent_type,
                success=False,
                error=str(e),
                duration_ms=int((time.time() - start) * 1000)
            )
    
    def _run_subagent_simulation(self, task: SubagentTask) -> str:
        """Simulate subagent execution (placeholder for real implementation)."""
        # In real implementation:
        # 1. Create new CN2 session with specific toolsets
        # 2. Run the prompt
        # 3. Return result
        
        if task.subagent_type == SubagentType.GENERAL:
            return f"[GENERAL SUBAGENT {task.task_id}] Research complete for: {task.prompt[:100]}...\n\nFindings:\n1. Analyzed codebase structure\n2. Identified key patterns\n3. Recommendations generated\n\n[Simulated result - real implementation would run actual CN2 subagent]"
        else:
            return f"[EXPLORE SUBAGENT {task.task_id}] Lookup complete for: {task.prompt[:100]}...\n\nResults:\n- Found 5 matching files\n- Identified 12 symbol references\n- Dependency graph generated\n\n[Simulated result - real implementation would run actual CN2 subagent]"
    
    async def execute_parallel(self, tasks: List[SubagentTask], 
                              progress_callback: Optional[Callable] = None) -> List[DelegationResult]:
        """Execute multiple subagents in parallel."""
        loop = asyncio.get_event_loop()
        
        # Submit all tasks
        futures = [
            loop.run_in_executor(self.executor, self.execute_subagent, task)
            for task in tasks
        ]
        
        results = []
        for i, future in enumerate(asyncio.as_completed(futures)):
            result = await future
            results.append(result)
            
            if progress_callback:
                progress_callback({
                    "completed": i + 1,
                    "total": len(tasks),
                    "task_id": result.task_id,
                    "success": result.success
                })
        
        return results


def format_delegation_result(results: List[DelegationResult]) -> str:
    """Format delegation results for display."""
    lines = []
    
    for result in results:
        status = "✓" if result.success else "✗"
        type_label = result.subagent_type.value.upper()
        duration = f"{result.duration_ms}ms"
        
        lines.append(f"{status} [{type_label}] {result.task_id} | {duration}")
        
        if result.success and result.result:
            # Truncate result for display
            preview = result.result[:300] + ("..." if len(result.result) > 300 else "")
            lines.append(f"  {preview}")
        elif result.error:
            lines.append(f"  Error: {result.error}")
    
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="CN2 Subagent Delegation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Delegate command
    delegate_parser = subparsers.add_parser("delegate", help="Delegate task to subagent")
    delegate_parser.add_argument("subagent_type", choices=["general", "explore"], help="Subagent type")
    delegate_parser.add_argument("prompt", help="Task prompt")
    delegate_parser.add_argument("--session", required=True, help="Parent session ID")
    delegate_parser.add_argument("--turn", required=True, help="Parent turn ID")
    delegate_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    
    # Parse mentions command
    parse_parser = subparsers.add_parser("parse", help="Parse mentions from text")
    parse_parser.add_argument("text", help="Text to parse")
    
    # Batch delegate command
    batch_parser = subparsers.add_parser("batch", help="Delegate multiple tasks")
    batch_parser.add_argument("--session", required=True, help="Parent session ID")
    batch_parser.add_argument("--turn", required=True, help="Parent turn ID")
    batch_parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    batch_parser.add_argument("tasks", nargs="+", help="Tasks in format 'type:prompt'")
    
    args = parser.parse_args()
    
    cn2_home = args.cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
    delegator = SubagentDelegator(cn2_home)
    
    if args.command == "parse":
        mentions = delegator.parse_mentions(args.text)
        for subagent_type, prompt in mentions:
            print(f"@{subagent_type.value}: {prompt}")
    
    elif args.command == "delegate":
        subagent_type = SubagentType(args.subagent_type)
        task = delegator.create_subagent_task(
            subagent_type, args.prompt, args.session, args.turn
        )
        result = delegator.execute_subagent(task)
        
        if result.success:
            print(result.result)
        else:
            print(f"Error: {result.error}", file=sys.stderr)
            sys.exit(1)
    
    elif args.command == "batch":
        tasks = []
        for task_str in args.tasks:
            if ":" not in task_str:
                print(f"Invalid task format: {task_str} (use type:prompt)", file=sys.stderr)
                sys.exit(1)
            type_str, prompt = task_str.split(":", 1)
            subagent_type = SubagentType(type_str)
            task = delegator.create_subagent_task(
                subagent_type, prompt, args.session, args.turn
            )
            tasks.append(task)
        
        async def run_batch():
            results = []
            
            def progress(prog):
                print(f"Progress: {prog['completed']}/{prog['total']} - {prog['task_id']} ({'✓' if prog['success'] else '✗'})")
            
            results = await delegator.execute_parallel(tasks, progress_callback=progress)
            print("\n" + "="*50)
            print(format_delegation_result(results))
        
        asyncio.run(run_batch())


if __name__ == "__main__":
    main()