#!/usr/bin/env python3
"""LSP Diagnostics - Real-time diagnostics feed for CN2."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
from enum import Enum


class DiagnosticSeverity(Enum):
    ERROR = 1
    WARNING = 2
    INFORMATION = 3
    HINT = 4


@dataclass
class Diagnostic:
    """A single diagnostic from LSP."""
    file_path: str
    line: int
    column: int
    end_line: int
    end_column: int
    severity: DiagnosticSeverity
    message: str
    source: str
    code: Optional[str] = None
    code_description: Optional[str] = None


@dataclass
class FileDiagnostics:
    """Diagnostics for a single file."""
    file_path: str
    diagnostics: List[Diagnostic]
    error_count: int = 0
    warning_count: int = 0
    
    def __post_init__(self):
        self.error_count = sum(1 for d in self.diagnostics if d.severity == DiagnosticSeverity.ERROR)
        self.warning_count = sum(1 for d in self.diagnostics if d.severity == DiagnosticSeverity.WARNING)


class LSPServerConfig:
    """Configuration for an LSP server."""
    
    CONFIGS = {
        "python": {
            "command": ["pyright-langserver", "--stdio"],
            "root_patterns": ["pyproject.toml", "setup.py", "requirements.txt", ".git"],
            "file_extensions": [".py"],
            "initialization_options": {}
        },
        "typescript": {
            "command": ["typescript-language-server", "--stdio"],
            "root_patterns": ["package.json", "tsconfig.json", ".git"],
            "file_extensions": [".ts", ".tsx", ".js", ".jsx"],
            "initialization_options": {}
        },
        "rust": {
            "command": ["rust-analyzer"],
            "root_patterns": ["Cargo.toml", ".git"],
            "file_extensions": [".rs"],
            "initialization_options": {}
        },
        "go": {
            "command": ["gopls"],
            "root_patterns": ["go.mod", ".git"],
            "file_extensions": [".go"],
            "initialization_options": {}
        },
    }


class LSPClient:
    """Simple LSP client for diagnostics."""
    
    def __init__(self, language: str, root_path: Path):
        self.language = language
        self.root_path = root_path
        self.config = LSPServerConfig.CONFIGS.get(language)
        self.process: Optional[subprocess.Popen] = None
        self.request_id = 0
        self.pending_requests: Dict[int, asyncio.Future] = {}
        self.diagnostics_cache: Dict[str, FileDiagnostics] = {}
        self._running = False
        self._reader_task: Optional[asyncio.Task] = None
    
    async def start(self) -> bool:
        """Start the LSP server."""
        if not self.config:
            return False
        
        try:
            self.process = await asyncio.create_subprocess_exec(
                *self.config["command"],
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.root_path)
            )
            self._running = True
            self._reader_task = asyncio.create_task(self._read_loop())
            
            # Send initialize request
            await self._send_request("initialize", {
                "processId": os.getpid(),
                "rootUri": self.root_path.as_uri(),
                "capabilities": {
                    "textDocument": {
                        "synchronization": {"dynamicRegistration": True},
                        "diagnostic": {"dynamicRegistration": True}
                    }
                },
                "initializationOptions": self.config.get("initialization_options", {})
            })
            
            # Send initialized notification
            await self._send_notification("initialized", {})
            
            return True
        except Exception as e:
            print(f"Failed to start {self.language} LSP: {e}")
            return False
    
    async def stop(self):
        """Stop the LSP server."""
        self._running = False
        if self._reader_task:
            self._reader_task.cancel()
            try:
                await self._reader_task
            except asyncio.CancelledError:
                pass
        if self.process:
            self.process.terminate()
            await self.process.wait()
    
    async def _read_loop(self):
        """Read messages from LSP server."""
        while self._running and self.process and self.process.stdout:
            try:
                line = await self.process.stdout.readline()
                if not line:
                    break
                line = line.decode().strip()
                if line.startswith("Content-Length:"):
                    content_length = int(line.split(":")[1].strip())
                    # Read headers
                    while True:
                        header = await self.process.stdout.readline()
                        if header == b"\r\n" or header == b"\n":
                            break
                    # Read content
                    content = await self.process.stdout.readexactly(content_length)
                    await self._handle_message(content.decode())
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"LSP read error: {e}")
    
    async def _handle_message(self, content: str):
        """Handle incoming LSP message."""
        try:
            msg = json.loads(content)
            
            # Response to request
            if "id" in msg and "result" in msg:
                future = self.pending_requests.pop(msg["id"], None)
                if future and not future.done():
                    future.set_result(msg["result"])
            
            elif "id" in msg and "error" in msg:
                future = self.pending_requests.pop(msg["id"], None)
                if future and not future.done():
                    future.set_exception(Exception(msg["error"]))
            
            # Notification (diagnostics, etc.)
            elif "method" in msg:
                if msg["method"] == "textDocument/publishDiagnostics":
                    await self._handle_diagnostics(msg["params"])
        except Exception as e:
            print(f"Error handling LSP message: {e}")
    
    async def _handle_diagnostics(self, params: Dict[str, Any]):
        """Handle diagnostics notification."""
        uri = params.get("uri", "")
        diagnostics = params.get("diagnostics", [])
        
        if uri.startswith("file://"):
            file_path = uri[7:]  # Remove file://
            # Convert to relative path
            try:
                rel_path = str(Path(file_path).relative_to(self.root_path))
            except ValueError:
                rel_path = file_path
            
            parsed_diagnostics = []
            for d in diagnostics:
                severity = DiagnosticSeverity(d.get("severity", 1))
                parsed_diagnostics.append(Diagnostic(
                    file_path=rel_path,
                    line=d["range"]["start"]["line"],
                    column=d["range"]["start"]["character"],
                    end_line=d["range"]["end"]["line"],
                    end_column=d["range"]["end"]["character"],
                    severity=severity,
                    message=d.get("message", ""),
                    source=d.get("source", self.language),
                    code=d.get("code"),
                    code_description=d.get("codeDescription", {}).get("href") if d.get("codeDescription") else None
                ))
            
            self.diagnostics_cache[rel_path] = FileDiagnostics(
                file_path=rel_path,
                diagnostics=parsed_diagnostics
            )
    
    async def _send_request(self, method: str, params: Dict[str, Any]) -> Any:
        """Send a request and wait for response."""
        self.request_id += 1
        request_id = self.request_id
        
        future = asyncio.Future()
        self.pending_requests[request_id] = future
        
        message = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params
        }
        
        await self._send_message(message)
        return await future
    
    async def _send_notification(self, method: str, params: Dict[str, Any]):
        """Send a notification (no response expected)."""
        message = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params
        }
        await self._send_message(message)
    
    async def _send_message(self, message: Dict[str, Any]):
        """Send a message to LSP server."""
        if not self.process or not self.process.stdin:
            return
        
        content = json.dumps(message)
        header = f"Content-Length: {len(content)}\r\n\r\n"
        self.process.stdin.write((header + content).encode())
        await self.process.stdin.drain()
    
    def get_diagnostics(self, file_path: Optional[str] = None) -> Dict[str, FileDiagnostics]:
        """Get cached diagnostics."""
        if file_path:
            return {file_path: self.diagnostics_cache.get(file_path, FileDiagnostics(file_path, []))}
        return dict(self.diagnostics_cache)


class LSPDiagnosticsManager:
    """Manages multiple LSP clients for a project."""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root.resolve()
        self.clients: Dict[str, LSPClient] = {}
        self._running = False
    
    def detect_languages(self) -> List[str]:
        """Detect which languages are present in the project."""
        languages = []
        for lang, config in LSPServerConfig.CONFIGS.items():
            for pattern in config["root_patterns"]:
                if list(self.project_root.glob(pattern)):
                    languages.append(lang)
                    break
        return languages
    
    async def start(self) -> Dict[str, bool]:
        """Start LSP servers for detected languages."""
        languages = self.detect_languages()
        results = {}
        
        for lang in languages:
            client = LSPClient(lang, self.project_root)
            success = await client.start()
            if success:
                self.clients[lang] = client
            results[lang] = success
        
        self._running = True
        return results
    
    async def stop(self):
        """Stop all LSP servers."""
        self._running = False
        for client in self.clients.values():
            await client.stop()
        self.clients.clear()
    
    def get_all_diagnostics(self) -> Dict[str, FileDiagnostics]:
        """Get diagnostics from all clients."""
        all_diagnostics = {}
        for client in self.clients.values():
            all_diagnostics.update(client.get_diagnostics())
        return all_diagnostics
    
    def get_summary(self) -> Dict[str, Any]:
        """Get project-wide diagnostics summary."""
        all_diagnostics = self.get_all_diagnostics()
        total_errors = sum(f.error_count for f in all_diagnostics.values())
        total_warnings = sum(f.warning_count for f in all_diagnostics.values())
        files_with_errors = sum(1 for f in all_diagnostics.values() if f.error_count > 0)
        files_with_warnings = sum(1 for f in all_diagnostics.values() if f.warning_count > 0)
        
        return {
            "total_errors": total_errors,
            "total_warnings": total_warnings,
            "files_with_errors": files_with_errors,
            "files_with_warnings": files_with_warnings,
            "total_files": len(all_diagnostics),
            "by_language": {
                lang: {
                    "errors": sum(f.error_count for f in client.get_diagnostics().values()),
                    "warnings": sum(f.warning_count for f in client.get_diagnostics().values()),
                    "files": len(client.get_diagnostics())
                }
                for lang, client in self.clients.items()
            }
        }


async def watch_diagnostics(project_root: Path, interval: float = 2.0, callback: Optional[Callable] = None):
    """Watch for diagnostics changes."""
    manager = LSPDiagnosticsManager(project_root)
    await manager.start()
    
    last_summary = None
    
    try:
        while True:
            summary = manager.get_summary()
            if summary != last_summary:
                last_summary = summary
                if callback:
                    callback(summary)
                else:
                    print(json.dumps(summary, indent=2))
            await asyncio.sleep(interval)
    finally:
        await manager.stop()


def main():
    parser = argparse.ArgumentParser(description="CN2 LSP Diagnostics")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Start command
    start_parser = subparsers.add_parser("start", help="Start LSP servers")
    start_parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project root")
    
    # Show command
    show_parser = subparsers.add_parser("show", help="Show diagnostics")
    show_parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project root")
    show_parser.add_argument("--file", type=str, help="Specific file")
    show_parser.add_argument("--format", choices=["json", "text"], default="text")
    
    # Watch command
    watch_parser = subparsers.add_parser("watch", help="Watch diagnostics continuously")
    watch_parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project root")
    watch_parser.add_argument("--interval", type=float, default=2.0, help="Check interval")
    
    # Stop command
    stop_parser = subparsers.add_parser("stop", help="Stop LSP servers")
    stop_parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project root")
    
    # Summary command
    summary_parser = subparsers.add_parser("summary", help="Show project diagnostics summary")
    summary_parser.add_argument("--project", type=Path, default=Path.cwd(), help="Project root")
    
    args = parser.parse_args()
    
    async def run():
        manager = LSPDiagnosticsManager(args.project)
        
        if args.command == "start":
            results = await manager.start()
            print(json.dumps(results, indent=2))
        
        elif args.command == "show":
            await manager.start()
            diagnostics = manager.get_all_diagnostics()
            
            if args.file:
                diagnostics = {args.file: diagnostics.get(args.file, FileDiagnostics(args.file, []))}
            
            if args.format == "json":
                output = {}
                for path, fd in diagnostics.items():
                    output[path] = {
                        "error_count": fd.error_count,
                        "warning_count": fd.warning_count,
                        "diagnostics": [asdict(d) for d in fd.diagnostics]
                    }
                print(json.dumps(output, indent=2))
            else:
                for path, fd in diagnostics.items():
                    if fd.error_count == 0 and fd.warning_count == 0:
                        continue
                    print(f"\n{path} ({fd.error_count} errors, {fd.warning_count} warnings):")
                    for d in fd.diagnostics:
                        severity = d.severity.name
                        print(f"  {path}:{d.line+1}:{d.column+1} [{severity}] {d.message}")
        
        elif args.command == "watch":
            def print_summary(summary):
                print(f"\r[{time.strftime('%H:%M:%S')}] Errors: {summary['total_errors']}, Warnings: {summary['total_warnings']}", end="", flush=True)
            
            await watch_diagnostics(args.project, args.interval, print_summary)
        
        elif args.command == "summary":
            await manager.start()
            summary = manager.get_summary()
            print(json.dumps(summary, indent=2))
        
        elif args.command == "stop":
            # This would need a way to signal running managers
            print("Stop not implemented for standalone use")
    
    asyncio.run(run())


if __name__ == "__main__":
    main()