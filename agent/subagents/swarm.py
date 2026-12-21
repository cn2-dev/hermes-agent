"""Parallel Subagent Swarm — Fan-out/fan-in execution for CN2.

Enables CN2 to run multiple @explore / @general tasks in parallel
with streaming progress and result aggregation.
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, AsyncGenerator
from enum import Enum
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .spawn import _run_single_child, SubagentTask

logger = logging.getLogger(__name__)


class SwarmStrategy(Enum):
    """How to coordinate multiple subagents."""
    PARALLEL = "parallel"           # Run all at once, wait for all
    SEQUENTIAL = "sequential"       # Run one after another
    PIPELINE = "pipeline"           # Chain: output of one feeds next
    COMPETITIVE = "competitive"     # Run same task, pick best result


@dataclass
class SwarmTask:
    """A single task in the swarm."""
    task_id: str
    subagent_type: str  # "general" or "explore"
    prompt: str
    parent_session_id: str
    parent_turn_id: str
    toolsets: List[str]
    depends_on: List[str] = field(default_factory=list)  # Task IDs this depends on
    priority: int = 0
    status: str = "pending"
    result: Optional[str] = None
    error: Optional[str] = None
    started_at: int = 0
    completed_at: int = 0
    progress: float = 0.0


@dataclass
class SwarmResult:
    """Result of a swarm execution."""
    swarm_id: str
    tasks: List[SwarmTask]
    success: bool
    aggregated_result: Optional[str] = None
    total_duration_ms: int = 0
    errors: List[str] = field(default_factory=list)


class ProgressCallback:
    """Callback for streaming progress updates."""
    def __init__(self, callback: Callable[[Dict[str, Any]], None]):
        self.callback = callback
    
    def __call__(self, progress: Dict[str, Any]) -> None:
        if self.callback:
            try:
                self.callback(progress)
            except Exception as e:
                logger.debug(f"Progress callback error: {e}")


class SubagentSwarm:
    """Manages parallel subagent execution with fan-out/fan-in."""
    
    DEFAULT_MAX_CONCURRENT = 5
    
    def __init__(
        self,
        cn2_home: Path,
        max_concurrent: int = DEFAULT_MAX_CONCURRENT,
        default_toolsets: Optional[Dict[str, List[str]]] = None,
    ):
        self.cn2_home = cn2_home
        self.max_concurrent = max_concurrent
        self.executor = ThreadPoolExecutor(max_workers=max_concurrent)
        self.default_toolsets = default_toolsets or {
            "general": [
                "web", "terminal", "file", "search", "browser", 
                "code_execution", "skills", "memory", "todo"
            ],
            "explore": [
                "search", "file", "repo_map", "read", "grep", "glob"
            ]
        }
        self._active_swarms: Dict[str, SwarmResult] = {}
    
    def create_task(
        self,
        subagent_type: str,
        prompt: str,
        parent_session_id: str,
        parent_turn_id: str,
        toolsets: Optional[List[str]] = None,
        depends_on: Optional[List[str]] = None,
        priority: int = 0,
    ) -> SwarmTask:
        """Create a subagent task."""
        return SwarmTask(
            task_id=str(uuid.uuid4())[:8],
            subagent_type=subagent_type,
            prompt=prompt,
            parent_session_id=parent_session_id,
            parent_turn_id=parent_turn_id,
            toolsets=toolsets or self.default_toolsets.get(subagent_type, []),
            depends_on=depends_on or [],
            priority=priority,
        )
    
    def execute_swarm(
        self,
        tasks: List[SwarmTask],
        strategy: SwarmStrategy = SwarmStrategy.PARALLEL,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
        aggregator: Optional[Callable[[List[SwarmTask]], str]] = None,
    ) -> SwarmResult:
        """Execute a swarm of tasks with the given strategy."""
        swarm_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        
        # Initialize tasks
        for task in tasks:
            task.status = "pending"
            task.started_at = 0
            task.completed_at = 0
        
        progress_cb = ProgressCallback(progress_callback) if progress_callback else None
        
        # Execute based on strategy
        if strategy == SwarmStrategy.PARALLEL:
            result = asyncio.run(self._execute_parallel(tasks, progress_cb))
        elif strategy == SwarmStrategy.SEQUENTIAL:
            result = asyncio.run(self._execute_sequential(tasks, progress_cb))
        elif strategy == SwarmStrategy.PIPELINE:
            result = asyncio.run(self._execute_pipeline(tasks, progress_cb))
        elif strategy == SwarmStrategy.COMPETITIVE:
            result = asyncio.run(self._execute_competitive(tasks, progress_cb))
        else:
            result = SwarmResult(
                swarm_id=swarm_id,
                tasks=tasks,
                success=False,
                errors=[f"Unknown strategy: {strategy}"],
            )
        
        # Aggregate results if aggregator provided
        if aggregator and result.success:
            try:
                result.aggregated_result = aggregator([t for t in tasks if t.status == "completed"])
            except Exception as e:
                logger.error(f"Aggregation failed: {e}")
                result.errors.append(f"Aggregation failed: {e}")
        
        result.total_duration_ms = int((time.time() - start_time) * 1000)
        self._active_swarms[swarm_id] = result
        
        return result
    
    async def _execute_parallel(
        self,
        tasks: List[SwarmTask],
        progress_cb: Optional[ProgressCallback] = None,
    ) -> SwarmResult:
        """Execute all tasks in parallel with concurrency limit."""
        semaphore = asyncio.Semaphore(self.max_concurrent)
        
        async def run_task(task: SwarmTask) -> SwarmTask:
            async with semaphore:
                task.status = "running"
                task.started_at = int(time.time() * 1000)
                
                if progress_cb:
                    progress_cb({"event": "task_started", "task_id": task.task_id})
                
                result = await asyncio.get_event_loop().run_in_executor(
                    self.executor,
                    self._run_single_subagent,
                    task,
                )
                
                task.status = "completed" if result.success else "failed"
                task.result = result.result
                task.error = result.error
                task.completed_at = int(time.time() * 1000)
                
                if progress_cb:
                    progress_cb({
                        "event": "task_completed" if result.success else "task_failed",
                        "task_id": task.task_id,
                        "success": result.success,
                    })
                
                return task
        
        # Run all tasks concurrently
        completed_tasks = await asyncio.gather(*[run_task(t) for t in tasks], return_exceptions=True)
        
        # Process results
        completed = []
        errors = []
        for i, result in enumerate(completed_tasks):
            if isinstance(result, Exception):
                tasks[i].status = "failed"
                tasks[i].error = str(result)
                errors.append(f"Task {tasks[i].task_id}: {result}")
            else:
                completed.append(result)
        
        success = len(errors) == 0
        return SwarmResult(
            swarm_id="",
            tasks=tasks,
            success=success,
            errors=errors,
        )
    
    async def _execute_sequential(
        self,
        tasks: List[SwarmTask],
        progress_cb: Optional[ProgressCallback] = None,
    ) -> SwarmResult:
        """Execute tasks one by one."""
        completed = []
        errors = []
        
        for task in tasks:
            task.status = "running"
            task.started_at = int(time.time() * 1000)
            
            if progress_cb:
                progress_cb({"event": "task_started", "task_id": task.task_id})
            
            result = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._run_single_subagent,
                task,
            )
            
            task.status = "completed" if result.success else "failed"
            task.result = result.result
            task.error = result.error
            task.completed_at = int(time.time() * 1000)
            
            if progress_cb:
                progress_cb({
                    "event": "task_completed" if result.success else "task_failed",
                    "task_id": task.task_id,
                    "success": result.success,
                })
            
            completed.append(task)
            if not result.success:
                errors.append(f"Task {task.task_id}: {result.error}")
        
        success = len(errors) == 0
        return SwarmResult(
            swarm_id="",
            tasks=tasks,
            success=success,
            errors=errors,
        )
    
    async def _execute_pipeline(
        self,
        tasks: List[SwarmTask],
        progress_cb: Optional[ProgressCallback] = None,
    ) -> SwarmResult:
        """Execute tasks in pipeline (output of one feeds next)."""
        # Sort by dependencies
        task_map = {t.task_id: t for t in tasks}
        ordered = self._topological_sort(tasks)
        
        previous_output = ""
        completed = []
        errors = []
        
        for task in ordered:
            task.status = "running"
            task.started_at = int(time.time() * 1000)
            
            if progress_cb:
                progress_cb({"event": "task_started", "task_id": task.task_id})
            
            # Inject previous output if this task depends on previous
            if previous_output and not task.prompt.startswith("Previous output:"):
                task.prompt = f"Previous output:\n{previous_output}\n\n{task.prompt}"
            
            result = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._run_single_subagent,
                task,
            )
            
            task.status = "completed" if result.success else "failed"
            task.result = result.result
            task.error = result.error
            task.completed_at = int(time.time() * 1000)
            
            if progress_cb:
                progress_cb({
                    "event": "task_completed" if result.success else "task_failed",
                    "task_id": task.task_id,
                    "success": result.success,
                })
            
            if result.success:
                previous_output = result.result or ""
                completed.append(task)
            else:
                errors.append(f"Task {task.task_id}: {result.error}")
                break  # Stop pipeline on failure
        
        success = len(errors) == 0
        return SwarmResult(
            swarm_id="",
            tasks=tasks,
            success=success,
            aggregated_result=previous_output if success else None,
            errors=errors,
        )
    
    async def _execute_competitive(
        self,
        tasks: List[SwarmTask],
        progress_cb: Optional[ProgressCallback] = None,
    ) -> SwarmResult:
        """Run same task multiple times, pick best result."""
        if len(tasks) < 2:
            return await self._execute_parallel(tasks, progress_cb)
        
        # Run all tasks in parallel
        result = await self._execute_parallel(tasks, progress_cb)
        
        # Pick best result (simple heuristic: longest successful result)
        successful = [t for t in tasks if t.status == "completed" and t.result]
        if successful:
            best = max(successful, key=lambda t: len(t.result or ""))
            result.aggregated_result = best.result
            # Mark others as redundant
            for t in tasks:
                if t.task_id != best.task_id:
                    t.status = "redundant"
        
        return result
    
    def _topological_sort(self, tasks: List[SwarmTask]) -> List[SwarmTask]:
        """Sort tasks by dependencies (topological sort)."""
        task_map = {t.task_id: t for t in tasks}
        visited = set()
        temp = set()
        ordered = []
        
        def visit(task_id: str):
            if task_id in temp:
                raise ValueError("Circular dependency detected")
            if task_id in visited:
                return
            
            temp.add(task_id)
            task = task_map[task_id]
            for dep in task.depends_on:
                if dep in task_map:
                    visit(dep)
            temp.remove(task_id)
            visited.add(task_id)
            ordered.append(task)
        
        for task in tasks:
            if task.task_id not in visited:
                visit(task.task_id)
        
        return ordered
    
    def _run_single_subagent(self, task: SwarmTask) -> SwarmTask:
        """Run a single subagent task (blocking, runs in executor)."""
        import time
        start = time.time()
        
        try:
            # In real implementation, this would spawn a CN2 subprocess
            # with the appropriate toolsets and prompt
            # For now, simulate
            result = self._run_subagent_simulation(task)
            
            return SwarmTask(
                task_id=task.task_id,
                subagent_type=task.subagent_type,
                prompt=task.prompt,
                parent_session_id=task.parent_session_id,
                parent_turn_id=task.parent_turn_id,
                toolsets=task.toolsets,
                status="completed",
                result=result,
                started_at=task.started_at,
                completed_at=int(time.time() * 1000),
            )
        except Exception as e:
            return SwarmTask(
                task_id=task.task_id,
                subagent_type=task.subagent_type,
                prompt=task.prompt,
                parent_session_id=task.parent_session_id,
                parent_turn_id=task.parent_turn_id,
                toolsets=task.toolsets,
                status="failed",
                error=str(e),
                started_at=task.started_at,
                completed_at=int(time.time() * 1000),
            )
    
    def _run_subagent_simulation(self, task: SwarmTask) -> str:
        """Simulate subagent execution (placeholder for real implementation)."""
        # In real implementation:
        # 1. Create new CN2 subprocess with specific toolsets
        # 2. Run the prompt
        # 3. Return result
        
        if task.subagent_type == "general":
            return f"[GENERAL SUBAGENT {task.task_id}] Research complete for: {task.prompt[:100]}...\n\nFindings:\n1. Analyzed codebase structure\n2. Identified key patterns\n3. Recommendations generated\n\n[Simulated result - real implementation would run actual CN2 subagent]"
        else:
            return f"[EXPLORE SUBAGENT {task.task_id}] Lookup complete for: {task.prompt[:100]}...\n\nResults:\n- Found 5 matching files\n- Identified 12 symbol references\n- Dependency graph generated\n\n[Simulated result - real implementation would run actual CN2 subagent]"
    
    def format_swarm_result(self, result: SwarmResult) -> str:
        """Format swarm results for display."""
        lines = []
        
        for task in result.tasks:
            status = "✓" if task.status == "completed" else "✗"
            type_label = task.subagent_type.upper()
            duration = f"{task.completed_at - task.started_at}ms" if task.completed_at else "N/A"
            
            lines.append(f"{status} [{type_label}] {task.task_id} | {duration}")
            
            if task.result:
                preview = task.result[:300] + ("..." if len(task.result) > 300 else "")
                lines.append(f"  {preview}")
            elif task.error:
                lines.append(f"  Error: {task.error}")
        
        return "\n".join(lines)


import time

__all__ = [
    "SwarmStrategy",
    "SwarmTask",
    "SwarmResult",
    "SubagentSwarm",
    "ProgressCallback",
]