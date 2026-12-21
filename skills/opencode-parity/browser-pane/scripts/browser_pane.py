#!/usr/bin/env python3
"""Browser Pane - In-app browser for CN2 desktop."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import uuid
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any
from enum import Enum


class LogLevel(Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclass
class ConsoleLog:
    level: LogLevel
    message: str
    timestamp: int
    source: str
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass
class NetworkRequest:
    request_id: str
    url: str
    method: str
    status: Optional[int] = None
    status_text: Optional[str] = None
    response_headers: Dict[str, str] = None
    request_headers: Dict[str, str] = None
    resource_type: str = "unknown"
    timestamp: int = 0
    duration_ms: int = 0


@dataclass
class BrowserTab:
    tab_id: str
    url: str
    title: str
    active: bool = False


class BrowserPaneManager:
    """Manages browser pane via CDP."""
    
    def __init__(self, cdp_url: Optional[str] = None):
        self.cdp_url = cdp_url or os.environ.get("BROWSER_CDP_URL", "http://localhost:9222")
        self.ws = None
        self.tab_id = None
        self._message_id = 0
        self._pending: Dict[int, asyncio.Future] = {}
        self._event_handlers: Dict[str, List[callable]] = {}
        self.console_logs: List[ConsoleLog] = []
        self.network_requests: List[NetworkRequest] = []
    
    async def connect(self) -> bool:
        """Connect to CDP endpoint."""
        try:
            import websockets
            # Get available targets
            async with websockets.connect(f"{self.cdp_url}/json") as ws:
                targets = json.loads(await ws.recv())
                # Find or create a page target
                page_target = next((t for t in targets if t.get("type") == "page"), None)
                if not page_target:
                    # Create new target
                    async with websockets.connect(f"{self.cdp_url}/json/new") as ws2:
                        result = await ws2.recv()
                        page_target = json.loads(result)
                
                self.tab_id = page_target["id"]
                ws_url = page_target["webSocketDebuggerUrl"]
                
                self.ws = await websockets.connect(ws_url)
                asyncio.create_task(self._read_loop())
                
                # Enable domains
                await self._send("Runtime.enable", {})
                await self._send("Console.enable", {})
                await self._send("Network.enable", {})
                await self._send("Page.enable", {})
                
                return True
        except Exception as e:
            print(f"Failed to connect to browser: {e}")
            return False
    
    async def _read_loop(self):
        """Read messages from CDP."""
        try:
            async for message in self.ws:
                data = json.loads(message)
                
                # Handle response
                if "id" in data and "result" in data:
                    future = self._pending.pop(data["id"], None)
                    if future and not future.done():
                        future.set_result(data["result"])
                
                elif "id" in data and "error" in data:
                    future = self._pending.pop(data["id"], None)
                    if future and not future.done():
                        future.set_exception(Exception(data["error"]))
                
                # Handle events
                elif "method" in data:
                    method = data["method"]
                    params = data.get("params", {})
                    for handler in self._event_handlers.get(method, []):
                        try:
                            handler(params)
                        except Exception:
                            pass
        except Exception:
            pass
    
    async def _send(self, method: str, params: Dict[str, Any]) -> Any:
        """Send CDP command."""
        self._message_id += 1
        msg_id = self._message_id
        
        future = asyncio.Future()
        self._pending[msg_id] = future
        
        message = {
            "id": msg_id,
            "method": method,
            "params": params
        }
        
        await self.ws.send(json.dumps(message))
        return await future
    
    def on(self, event: str, handler: callable):
        """Register event handler."""
        if event not in self._event_handlers:
            self._event_handlers[event] = []
        self._event_handlers[event].append(handler)
    
    async def navigate(self, url: str) -> bool:
        """Navigate to URL."""
        try:
            result = await self._send("Page.navigate", {"url": url})
            return "error" not in result
        except Exception as e:
            print(f"Navigation failed: {e}")
            return False
    
    async def evaluate(self, expression: str, await_promise: bool = True) -> Any:
        """Evaluate JavaScript."""
        try:
            result = await self._send("Runtime.evaluate", {
                "expression": expression,
                "awaitPromise": await_promise,
                "returnByValue": True
            })
            return result.get("result", {}).get("value")
        except Exception as e:
            print(f"Evaluation failed: {e}")
            return None
    
    async def click(self, selector: str) -> bool:
        """Click element."""
        try:
            # Get element position
            box = await self.evaluate(f"""
                (() => {{
                    const el = document.querySelector('{selector}');
                    if (!el) return null;
                    const rect = el.getBoundingClientRect();
                    return {{x: rect.left + rect.width/2, y: rect.top + rect.height/2}};
                }})()
            """)
            
            if not box:
                print(f"Element not found: {selector}")
                return False
            
            # Send mouse events
            await self._send("Input.dispatchMouseEvent", {
                "type": "mouseMoved",
                "x": box["x"],
                "y": box["y"]
            })
            await self._send("Input.dispatchMouseEvent", {
                "type": "mousePressed",
                "x": box["x"],
                "y": box["y"],
                "button": "left",
                "clickCount": 1
            })
            await self._send("Input.dispatchMouseEvent", {
                "type": "mouseReleased",
                "x": box["x"],
                "y": box["y"],
                "button": "left",
                "clickCount": 1
            })
            return True
        except Exception as e:
            print(f"Click failed: {e}")
            return False
    
    async def type_text(self, selector: str, text: str) -> bool:
        """Type text into input."""
        try:
            # Focus element
            await self.evaluate(f"document.querySelector('{selector}')?.focus()")
            
            # Send key events
            for char in text:
                await self._send("Input.dispatchKeyEvent", {
                    "type": "char",
                    "text": char
                })
            return True
        except Exception as e:
            print(f"Type failed: {e}")
            return False
    
    async def screenshot(self, selector: Optional[str] = None, path: Optional[str] = None) -> Optional[str]:
        """Take screenshot."""
        try:
            if selector:
                # Element screenshot
                result = await self.evaluate(f"""
                    (() => {{
                        const el = document.querySelector('{selector}');
                        if (!el) return null;
                        return el.getBoundingClientRect();
                    }})()
                """)
                if not result:
                    print(f"Element not found: {selector}")
                    return None
                
                clip = {
                    "x": result["x"],
                    "y": result["y"],
                    "width": result["width"],
                    "height": result["height"],
                    "scale": 1
                }
                result = await self._send("Page.captureScreenshot", {"format": "png", "clip": clip})
            else:
                result = await self._send("Page.captureScreenshot", {"format": "png"})
            
            data = result.get("data")
            if data and path:
                import base64
                Path(path).write_bytes(base64.b64decode(data))
                return path
            return data
        except Exception as e:
            print(f"Screenshot failed: {e}")
            return None
    
    def get_console_logs(self, level: Optional[LogLevel] = None) -> List[ConsoleLog]:
        """Get collected console logs."""
        # This would be populated via event handlers
        return []
    
    def get_network_requests(self) -> List[NetworkRequest]:
        """Get collected network requests."""
        return []
    
    async def close(self):
        """Close connection."""
        if self.ws:
            await self.ws.close()


# Global manager instance
_manager: Optional[BrowserPaneManager] = None


def get_manager(cdp_url: Optional[str] = None) -> BrowserPaneManager:
    global _manager
    if _manager is None:
        _manager = BrowserPaneManager(cdp_url)
    return _manager


async def ensure_connected(cdp_url: Optional[str] = None) -> BrowserPaneManager:
    manager = get_manager(cdp_url)
    if manager.ws is None:
        await manager.connect()
    return manager


def main():
    parser = argparse.ArgumentParser(description="CN2 Browser Pane")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Open command
    open_parser = subparsers.add_parser("open", help="Open URL in browser pane")
    open_parser.add_argument("url", help="URL to open")
    open_parser.add_argument("--cdp", help="CDP URL")
    
    # Evaluate command
    eval_parser = subparsers.add_parser("eval", help="Evaluate JavaScript")
    eval_parser.add_argument("expression", help="JS expression")
    eval_parser.add_argument("--cdp", help="CDP URL")
    
    # Click command
    click_parser = subparsers.add_parser("click", help="Click element")
    click_parser.add_argument("selector", help="CSS selector")
    click_parser.add_argument("--cdp", help="CDP URL")
    
    # Type command
    type_parser = subparsers.add_parser("type", help="Type text")
    type_parser.add_argument("selector", help="CSS selector")
    type_parser.add_argument("text", help="Text to type")
    type_parser.add_argument("--cdp", help="CDP URL")
    
    # Screenshot command
    ss_parser = subparsers.add_parser("screenshot", help="Take screenshot")
    ss_parser.add_argument("--selector", help="CSS selector for element screenshot")
    ss_parser.add_argument("--output", help="Output file path")
    ss_parser.add_argument("--cdp", help="CDP URL")
    
    # Logs command
    logs_parser = subparsers.add_parser("logs", help="Get console logs")
    logs_parser.add_argument("--level", choices=["debug", "info", "warning", "error"], help="Filter by level")
    logs_parser.add_argument("--cdp", help="CDP URL")
    
    # Network command
    net_parser = subparsers.add_parser("network", help="Get network requests")
    net_parser.add_argument("--filter", help="Filter by URL pattern")
    net_parser.add_argument("--cdp", help="CDP URL")
    
    # Close command
    subparsers.add_parser("close", help="Close browser pane")
    close_parser = subparsers.add_parser("close", help="Close browser pane")
    close_parser.add_argument("--cdp", help="CDP URL")
    
    args = parser.parse_args()
    
    async def run():
        manager = await ensure_connected(args.cdp)
        
        if args.command == "open":
            success = await manager.navigate(args.url)
            if success:
                print(f"Opened: {args.url}")
            else:
                print("Failed to open URL", file=sys.stderr)
                sys.exit(1)
        
        elif args.command == "eval":
            result = await manager.evaluate(args.expression)
            print(json.dumps(result, indent=2))
        
        elif args.command == "click":
            success = await manager.click(args.selector)
            if success:
                print(f"Clicked: {args.selector}")
            else:
                print("Click failed", file=sys.stderr)
                sys.exit(1)
        
        elif args.command == "type":
            success = await manager.type_text(args.selector, args.text)
            if success:
                print(f"Typed in: {args.selector}")
            else:
                print("Type failed", file=sys.stderr)
                sys.exit(1)
        
        elif args.command == "screenshot":
            data = await manager.screenshot(args.selector, args.output)
            if data:
                if args.output:
                    print(f"Screenshot saved to: {args.output}")
                else:
                    print(data[:100] + "..." if len(data) > 100 else data)
            else:
                print("Screenshot failed", file=sys.stderr)
                sys.exit(1)
        
        elif args.command == "logs":
            logs = manager.get_console_logs(LogLevel(args.level) if args.level else None)
            for log in logs:
                print(f"[{log.level.value.upper()}] {log.message}")
        
        elif args.command == "network":
            requests = manager.get_network_requests()
            for req in requests:
                print(f"{req.method} {req.url} -> {req.status or 'pending'}")
        
        elif args.command == "close":
            await manager.close()
            print("Browser pane closed")
    
    asyncio.run(run())


if __name__ == "__main__":
    main()