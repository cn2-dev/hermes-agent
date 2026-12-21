"""CN2 Mobile Bridge — Unified interface for Android control.

Combines ADB fallback and AccessibilityService for complete mobile control.
Routes commands to the best available backend (AccessibilityService preferred, ADB fallback).

$0 local-first — zero paid cloud dependencies.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Optional, List, Dict

from .adb_bridge import ADBBridge, ADBConfig, ADBDevice, get_adb_bridge, start_adb_bridge, stop_adb_bridge
from .accessibility import AccessibilityService, AccessibilityConfig, AccessibilityNode, get_accessibility_service, start_accessibility_service, stop_accessibility_service

logger = logging.getLogger(__name__)


@dataclass
class MobileBridgeConfig:
    """Configuration for mobile bridge."""
    # ADB config
    adb: ADBConfig = field(default_factory=ADBConfig)
    # Accessibility config
    accessibility: AccessibilityConfig = field(default_factory=AccessibilityConfig)
    # Preferred backend
    preferred_backend: str = "accessibility"  # "accessibility" or "adb"
    # Auto-fallback
    auto_fallback: bool = True


class MobileBridge:
    """Unified mobile control bridge.
    
    Combines AccessibilityService (preferred) and ADB (fallback)
    for complete Android control without root.
    """
    
    def __init__(self, config: Optional[MobileBridgeConfig] = None):
        self.config = config or MobileBridgeConfig()
        self._adb: Optional[ADBBridge] = None
        self._accessibility: Optional[Any] = None
        self._active_backend: str = "none"
        self._devices: Dict[str, ADBDevice] = {}
        self._initialized = False
    
    async def initialize(self) -> None:
        """Initialize both backends."""
        if self._initialized:
            return
        
        # Start ADB bridge (always available as fallback)
        self._adb = await start_adb_bridge(self.config.adb)
        self._devices = {d.serial: d for d in self._adb.list_devices()}
        
        # Try to start AccessibilityService
        try:
            self._accessibility = await start_accessibility_service(self.config.accessibility)
            logger.info("AccessibilityService bridge started")
        except Exception as e:
            logger.warning(f"AccessibilityService unavailable: {e}")
            self._accessibility = None
        
        self._initialized = True
        await self._select_backend()
    
    async def _select_backend(self) -> None:
        """Select the best available backend."""
        if self.config.preferred_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            self._active_backend = "accessibility"
            logger.info("Using AccessibilityService backend")
        elif self._adb and self._adb.is_connected():
            self._active_backend = "adb"
            logger.info("Using ADB backend (fallback)")
        else:
            self._active_backend = "none"
            logger.warning("No mobile backend available")
    
    @property
    def active_backend(self) -> str:
        return self._active_backend
    
    @property
    def is_connected(self) -> bool:
        return self._active_backend != "none"
    
    def list_devices(self) -> List[ADBDevice]:
        """List all known devices."""
        return list(self._devices.values())
    
    def get_device(self, serial: str) -> Optional[ADBDevice]:
        """Get device by serial."""
        return self._devices.get(serial)
    
    async def refresh_devices(self) -> List[ADBDevice]:
        """Refresh device list from ADB."""
        if self._adb:
            await self._adb._discover_devices()
            self._devices = {d.serial: d for d in self._adb.list_devices()}
        return self.list_devices()
    
    async def connect_wifi(self, ip: str, port: int = 5555) -> bool:
        """Connect to device via Wi-Fi ADB."""
        if self._adb:
            result = await self._adb.connect_wifi(ip, port)
            if result:
                await self.refresh_devices()
                await self._select_backend()
            return result
        return False
    
    async def disconnect(self, serial: Optional[str] = None) -> bool:
        """Disconnect from device(s)."""
        if self._adb:
            result = await self._adb.disconnect(serial)
            await self.refresh_devices()
            await self._select_backend()
            return result
        return False
    
    # --- Unified API (routes to active backend) ---
    
    async def capture_screen(self, serial: str, force: bool = False) -> Dict[str, Any]:
        """Capture screen from device."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            img_bytes = await self._accessibility.capture_screen()
            if img_bytes:
                import base64, hashlib
                frame_hash = hashlib.md5(img_bytes).hexdigest()
                img_b64 = base64.b64encode(img_bytes).decode("ascii")
                return {
                    "success": True,
                    "image_base64": img_b64,
                    "hash": frame_hash,
                    "changed": True,
                    "timestamp": int(time.time() * 1000),
                    "size": len(img_bytes),
                }
        
        # Fallback to ADB
        if self._adb:
            return await self._adb.capture_screen_base64(serial, force)
        
        return {"success": False, "error": "No backend available"}
    
    async def click(self, serial: str, x: int, y: int) -> bool:
        """Click at coordinates."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            # AccessibilityService uses node-based clicking, not coordinates
            # Would need to find node at coordinates
            pass
        
        # ADB fallback
        if self._adb:
            return await self._adb.tap(serial, x, y)
        return False
    
    async def click_text(self, serial: str, text: str, package: Optional[str] = None) -> bool:
        """Click first element matching text."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.click_text(text, package)
        
        # ADB fallback would need UI tree parsing
        return False
    
    async def type_text(self, serial: str, text: str) -> bool:
        """Type text."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.type_text(text)
        
        if self._adb:
            return await self._adb.type_text(serial, text)
        return False
    
    async def swipe(self, serial: str, x1: int, y1: int, x2: int, y2: int, duration: int = 300) -> bool:
        """Swipe gesture."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.swipe(x1, y1, x2, y2, duration)
        
        if self._adb:
            return await self._adb.swipe(serial, x1, y1, x2, y2, duration)
        return False
    
    async def scroll(self, serial: str, direction: str, x: Optional[int] = None, y: Optional[int] = None) -> bool:
        """Scroll in direction."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            # Would need node_id for accessibility scroll
            pass
        
        if self._adb:
            if x is not None and y is not None:
                await self._adb.tap(serial, x, y)
            await self._adb.run_shell(serial, f"input swipe 500 500 500 {1000 if direction == 'up' else 1500} 300")
            return True
        return False
    
    async def launch_app(self, serial: str, package: str, activity: Optional[str] = None) -> bool:
        """Launch app by package name."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.launch_app(package)
        
        if self._adb:
            return await self._adb.launch_app(serial, package, activity)
        return False
    
    async def get_running_apps(self, serial: str) -> List[Dict[str, str]]:
        """Get running apps."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.get_running_apps()
        
        # ADB fallback
        if self._adb:
            output = await self._adb.run_shell(serial, "dumpsys activity activities | grep mResumedActivity")
            # Parse output
            return []
        return []
    
    async def get_ui_tree(self, serial: str) -> Optional[Any]:
        """Get UI tree from active backend."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.get_tree()
        return None
    
    async def find_and_click(self, serial: str, text: str, package: Optional[str] = None) -> bool:
        """Find element by text and click it."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.click_text(text, package)
        return False
    
    async def type_text(self, serial: str, text: str) -> bool:
        """Type text."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.type_text(text)
        
        if self._adb:
            return await self._adb.type_text(serial, text)
        return False
    
    async def send_sms(self, serial: str, number: str, text: str) -> bool:
        """Send SMS."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.send_sms(number, text)
        
        if self._adb:
            return await self._adb.send_sms(serial, number, text)
        return False
    
    async def call_number(self, serial: str, number: str) -> bool:
        """Initiate phone call."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.call_number(number)
        
        if self._adb:
            return await self._adb.call_number(serial, number)
        return False
    
    async def get_contacts(self, serial: str) -> List[Dict[str, str]]:
        """Get contacts."""
        if self._active_backend == "accessibility" and self._accessibility and self._accessibility.is_connected():
            return await self._accessibility.get_contacts()
        
        if self._adb:
            return await self._adb.get_contacts(serial)
        return []
    
    async def get_device_info(self, serial: str) -> Dict[str, Any]:
        """Get device info."""
        if self._adb:
            return await self._adb.get_device_info(serial)
        return {"serial": serial, "error": "No backend"}
    
    async def execute_adb_shell(self, serial: str, command: str) -> str:
        """Execute arbitrary ADB shell command."""
        if self._adb:
            return await self._adb.run_shell(serial, command)
        return ""
    
    async def close(self) -> None:
        """Cleanup all backends."""
        if self._accessibility:
            await stop_accessibility_service()
        if self._adb:
            await stop_adb_bridge()
        self._initialized = False


# Global bridge instance
_bridge: Optional[Any] = None


def get_mobile_bridge(config: Optional[MobileBridgeConfig] = None) -> MobileBridge:
    """Get or create global mobile bridge instance."""
    global _bridge
    if _bridge is None:
        _bridge = MobileBridge(config)
    return _bridge


async def start_mobile_bridge(config: Optional[MobileBridgeConfig] = None) -> MobileBridge:
    """Start the mobile bridge."""
    bridge = get_mobile_bridge(config)
    await bridge.initialize()
    return bridge


async def stop_mobile_bridge() -> None:
    """Stop the mobile bridge."""
    global _bridge
    if _bridge:
        await _bridge.close()
        _bridge = None