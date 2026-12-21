"""Android AccessibilityService bridge for CN2 Mobile Control.

Provides UI inspection, touch injection, text input, gesture control via Android AccessibilityService.
Works on non-rooted Android devices with Accessibility permission granted.

$0 local-first — uses standard Android AccessibilityService API.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict, Callable

logger = logging.getLogger(__name__)


@dataclass
class AccessibilityConfig:
    """Configuration for AccessibilityService bridge."""
    package_name: str = "com.cn2.mobile"  # CN2 mobile app package
    service_class: str = "com.cn2.mobile.CN2AccessibilityService"
    websocket_port: int = 8765  # WebSocket port for desktop communication
    enable_gestures: bool = True
    enable_text_input: bool = True
    enable_screen_capture: bool = True
    gesture_injection_delay: int = 50  # ms between gesture events


@dataclass
class AccessibilityNode:
    """Represents a node in the accessibility tree."""
    node_id: int
    class_name: str
    text: str = ""
    content_description: str = ""
    package_name: str = ""
    bounds: Dict[str, int] = field(default_factory=dict)  # left, top, right, bottom
    clickable: bool = False
    enabled: bool = True
    focused: bool = False
    scrollable: bool = False
    long_clickable: bool = False
    checkable: bool = False
    checked: bool = False
    selected: bool = False
    children: List['AccessibilityNode'] = field(default_factory=list)
    parent_id: Optional[int] = None


@dataclass
class TouchEvent:
    """Touch event for gesture injection."""
    action: str  # down, up, move
    x: float
    y: float
    pressure: float = 1.0
    size: float = 1.0
    pointer_id: int = 0
    timestamp: float = field(default_factory=time.time)


class AccessibilityService:
    """Android AccessibilityService bridge for CN2 Mobile Control.
    
    Communicates with the Android AccessibilityService via WebSocket
    to provide UI inspection, touch injection, text input, and gestures.
    
    Requires the CN2 mobile app with AccessibilityService to be installed
    and Accessibility permission granted by the user.
    """
    
    def __init__(self, config: Optional[AccessibilityConfig] = None):
        self.config = config or AccessibilityConfig()
        self._connected = False
        self._ws_server = None
        self._clients: set = set()
        self._current_tree: Optional[AccessibilityNode] = None
        self._tree_lock = asyncio.Lock()
        self._event_handlers: Dict[str, List[Callable]] = {}
        self._pending_commands: Dict[str, asyncio.Future] = {}
        self._command_id = 0
    
    async def start(self) -> None:
        """Start the WebSocket server for mobile communication."""
        try:
            import websockets
            
            self._ws_server = await websockets.serve(
                self._handle_client,
                "0.0.0.0",
                self.config.websocket_port,
                ping_interval=20,
                ping_timeout=10,
            )
            
            logger.info(f"AccessibilityService WebSocket server started on port {self.config.websocket_port}")
            self._connected = True
        except Exception as e:
            logger.error(f"Failed to start AccessibilityService: {e}")
            raise
    
    async def stop(self) -> None:
        """Stop the service."""
        if self._ws_server:
            self._ws_server.close()
            await self._ws_server.wait_closed()
        
        for client in self._clients:
            await client.close()
        
        self._connected = False
        logger.info("AccessibilityService stopped")
    
    async def _handle_client(self, websocket, path: str) -> None:
        """Handle incoming WebSocket connection from mobile app."""
        logger.info(f"Mobile client connected: {websocket.remote_address}")
        self._clients.add(websocket)
        
        try:
            async for message in websocket:
                await self._handle_message(websocket, message)
        except Exception as e:
            logger.warning(f"Client error: {e}")
        finally:
            self._clients.discard(websocket)
            logger.info(f"Mobile client disconnected: {websocket.remote_address}")
    
    async def _handle_message(self, websocket, message: str) -> None:
        """Handle incoming message from mobile app."""
        try:
            data = json.loads(message)
            msg_type = data.get("type")
            payload = data.get("payload", {})
            msg_id = data.get("id")
            
            if msg_type == "tree_update":
                await self._handle_tree_update(payload)
            elif msg_type == "event":
                await self._handle_event(payload)
            elif msg_type == "command_response":
                await self._handle_command_response(msg_id, payload)
            elif msg_type == "screen_capture":
                await self._handle_screen_capture(payload)
            else:
                logger.warning(f"Unknown message type: {msg_type}")
            
            # Resolve pending command if this is a response
            if msg_id and msg_id in self._pending_commands:
                future = self._pending_commands.pop(msg_id)
                future.set_result(payload)
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON from mobile")
        except Exception as e:
            logger.error(f"Message handling error: {e}")
    
    async def _handle_tree_update(self, payload: Dict) -> None:
        """Handle accessibility tree update from mobile."""
        async with self._tree_lock:
            self._current_tree = self._parse_tree(payload.get("tree", {}))
        
        # Notify listeners
        await self._emit_event("tree_update", self._current_tree)
    
    def _parse_tree(self, data: Dict) -> AccessibilityNode:
        """Parse tree data from mobile."""
        return AccessibilityNode(
            node_id=data.get("id", 0),
            class_name=data.get("className", ""),
            text=data.get("text", ""),
            content_description=data.get("contentDescription", ""),
            package_name=data.get("packageName", ""),
            bounds=data.get("bounds", {}),
            clickable=data.get("clickable", False),
            enabled=data.get("enabled", True),
            focused=data.get("focused", False),
            scrollable=data.get("scrollable", False),
            long_clickable=data.get("longClickable", False),
            checkable=data.get("checkable", False),
            checked=data.get("checked", False),
            selected=data.get("selected", False),
            children=[self._parse_tree(c) for c in data.get("children", [])],
            parent_id=data.get("parentId"),
        )
    
    async def _handle_event(self, payload: Dict) -> None:
        """Handle accessibility event from mobile."""
        event_type = payload.get("eventType")
        await self._emit_event(f"accessibility_event_{event_type}", payload)
    
    async def _handle_screen_capture(self, payload: Dict) -> None:
        """Handle screen capture from mobile."""
        await self._emit_event("screen_capture", payload)
    
    async def _handle_command_response(self, msg_id: str, payload: Dict) -> None:
        """Handle response to a command we sent."""
        if msg_id in self._pending_commands:
            future = self._pending_commands.pop(msg_id)
            future.set_result(payload)
    
    async def _emit_event(self, event_type: str, data: Any) -> None:
        """Emit event to registered handlers."""
        handlers = self._event_handlers.get(event_type, [])
        for handler in handlers:
            try:
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                logger.error(f"Event handler error: {e}")
    
    def on_event(self, event_type: str, handler: Callable) -> None:
        """Register event handler."""
        if event_type not in self._event_handlers:
            self._event_handlers[event_type] = []
        self._event_handlers[event_type].append(handler)
    
    def _next_command_id(self) -> str:
        self._command_id += 1
        return f"cmd_{self._command_id}_{int(time.time() * 1000)}"
    
    async def _send_command(self, command: str, payload: Dict, timeout: float = 10.0) -> Dict:
        """Send command to mobile and wait for response."""
        if not self._clients:
            raise RuntimeError("No mobile client connected")
        
        # Use first connected client
        client = next(iter(self._clients))
        
        msg_id = self._next_command_id()
        future = asyncio.Future()
        self._pending_commands[msg_id] = future
        
        message = {
            "id": msg_id,
            "type": "command",
            "command": command,
            "payload": payload,
        }
        
        await client.send(json.dumps(message))
        
        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            self._pending_commands.pop(msg_id, None)
            raise RuntimeError(f"Command {command} timed out")
    
    # --- Public API Methods ---
    
    async def get_tree(self, force_refresh: bool = False) -> Optional[AccessibilityNode]:
        """Get current accessibility tree."""
        async with self._tree_lock:
            if self._current_tree is None or force_refresh:
                # Request fresh tree
                await self._send_command("get_tree", {})
                # Wait briefly for update
                await asyncio.sleep(0.5)
            return self._current_tree
    
    async def find_nodes(
        self,
        text: Optional[str] = None,
        class_name: Optional[str] = None,
        package_name: Optional[str] = None,
        clickable_only: bool = False,
    ) -> List[AccessibilityNode]:
        """Find nodes matching criteria."""
        tree = await self.get_tree()
        if not tree:
            return []
        
        results = []
        
        def search(node: AccessibilityNode):
            match = True
            if text and text.lower() not in (node.text or "").lower() and text.lower() not in (node.content_description or "").lower():
                match = False
            if class_name and class_name.lower() not in (node.class_name or "").lower():
                match = False
            if package_name and package_name.lower() not in (node.package_name or "").lower():
                match = False
            if clickable_only and not node.clickable:
                match = False
            
            if match:
                results.append(node)
            
            for child in node.children:
                search(child)
        
        search(tree)
        return results
    
    async def click_node(self, node_id: int) -> bool:
        """Click a node by ID."""
        result = await self._send_command("click", {"nodeId": node_id})
        return result.get("success", False)
    
    async def click_text(self, text: str, package: Optional[str] = None) -> bool:
        """Click first node matching text."""
        nodes = await self.find_nodes(text=text, package_name=package, clickable_only=True)
        if nodes:
            return await self.click_node(nodes[0].node_id)
        return False
    
    async def type_text(self, text: str, node_id: Optional[int] = None) -> bool:
        """Type text into focused node or specific node."""
        payload = {"text": text}
        if node_id:
            payload["nodeId"] = node_id
        result = await self._send_command("type_text", payload)
        return result.get("success", False)
    
    async def swipe(
        self,
        x1: float, y1: float,
        x2: float, y2: float,
        duration: int = 300,
    ) -> bool:
        """Perform swipe gesture."""
        payload = {
            "x1": x1, "y1": y1,
            "x2": x2, "y2": y2,
            "duration": duration,
        }
        result = await self._send_command("swipe", payload)
        return result.get("success", False)
    
    async def scroll(
        self,
        direction: str,  # up, down, left, right
        node_id: Optional[int] = None,
    ) -> bool:
        """Scroll in direction."""
        payload = {"direction": direction}
        if node_id:
            payload["nodeId"] = node_id
        result = await self._send_command("scroll", payload)
        return result.get("success", False)
    
    async def launch_app(self, package_name: str) -> bool:
        """Launch app by package name."""
        result = await self._send_command("launch_app", {"package": package_name})
        return result.get("success", False)
    
    async def get_running_apps(self) -> List[Dict[str, str]]:
        """Get list of running apps."""
        result = await self._send_command("get_running_apps", {})
        return result.get("apps", [])
    
    async def get_contacts(self) -> List[Dict[str, str]]:
        """Query contacts (requires permission)."""
        result = await self._send_command("get_contacts", {})
        return result.get("contacts", [])
    
    async def call_number(self, number: str) -> bool:
        """Initiate phone call."""
        result = await self._send_command("call", {"number": number})
        return result.get("success", False)
    
    async def send_sms(self, number: str, text: str) -> bool:
        """Send SMS."""
        result = await self._send_command("send_sms", {"number": number, "text": text})
        return result.get("success", False)
    
    async def capture_screen(self) -> Optional[bytes]:
        """Capture screen from mobile."""
        result = await self._send_command("capture_screen", {})
        if result.get("success"):
            import base64
            return base64.b64decode(result.get("image", ""))
        return None
    
    def is_connected(self) -> bool:
        """Check if mobile client is connected."""
        return len(self._clients) > 0


# Global service instance
_service: Optional[AccessibilityService] = None


def get_accessibility_service(config: Optional[AccessibilityConfig] = None) -> AccessibilityService:
    """Get or create global AccessibilityService instance."""
    global _service
    if _service is None:
        _service = AccessibilityService(config)
    return _service


async def start_accessibility_service(config: Optional[AccessibilityConfig] = None) -> AccessibilityService:
    """Start the AccessibilityService bridge."""
    global _service
    _service = AccessibilityService(config)
    await _service.start()
    return _service


async def stop_accessibility_service() -> None:
    """Stop the AccessibilityService bridge."""
    global _service
    if _service:
        await _service.stop()
        _service = None