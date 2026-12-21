"""ADB Bridge — Wi-Fi ADB fallback for non-rooted Android devices.

Provides screen capture, input injection, app control via ADB over Wi-Fi.
Works on standard non-rooted Android devices with USB debugging enabled.

$0 local-first — uses standard ADB protocol over local network.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import json
import logging
import os
import re
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, List, Dict

logger = logging.getLogger(__name__)


@dataclass
class ADBDevice:
    """Represents a connected ADB device."""
    serial: str
    model: str = ""
    product: str = ""
    device: str = ""
    transport: str = "wifi"  # wifi, usb
    status: str = "unknown"  # connected, disconnected, unauthorized
    last_seen: float = field(default_factory=time.time)


@dataclass
class ADBConfig:
    """Configuration for ADB bridge."""
    adb_path: str = "adb"  # Path to adb executable
    default_port: int = 5555
    connect_timeout: int = 10
    command_timeout: int = 30
    screenshot_format: str = "png"  # png, jpg
    max_screenshot_size: tuple = (1920, 1080)
    auto_reconnect: bool = True
    reconnect_interval: int = 5


class ADBBridge:
    """ADB bridge for Android device control over Wi-Fi.
    
    Provides screen capture, input injection, app management via ADB.
    Works on non-rooted devices with USB debugging enabled.
    """
    
    def __init__(self, config: Optional[ADBConfig] = None):
        self.config = config or ADBConfig()
        self._devices: Dict[str, ADBDevice] = {}
        self._connected = False
        self._last_screenshot_hash: Optional[str] = None
        self._screenshot_cache: Dict[str, bytes] = {}
        self._monitor_task: Optional[asyncio.Task] = None
        self._reconnect_tasks: Dict[str, asyncio.Task] = {}
    
    async def start(self) -> None:
        """Start the ADB bridge and discover devices."""
        await self._ensure_adb_server()
        await self._discover_devices()
        logger.info("ADB Bridge started")
    
    async def stop(self) -> None:
        """Stop the ADB bridge and cleanup."""
        if self._monitor_task:
            self._monitor_task.cancel()
            try:
                await self._monitor_task
            except asyncio.CancelledError:
                pass
        
        for task in self._reconnect_tasks.values():
            task.cancel()
        
        self._connected = False
        logger.info("ADB Bridge stopped")
    
    async def _ensure_adb_server(self) -> None:
        """Ensure ADB server is running."""
        try:
            await self._run_adb(["start-server"])
            logger.debug("ADB server started")
        except Exception as e:
            logger.warning(f"Could not start ADB server: {e}")
    
    async def _discover_devices(self) -> List[ADBDevice]:
        """Discover connected ADB devices (USB + Wi-Fi)."""
        try:
            output = await self._run_adb(["devices", "-l"])
            devices = self._parse_device_list(output)
            
            for device in devices:
                self._devices[device.serial] = device
                if device.status == "device":
                    self._connected = True
                    logger.info(f"Found device: {device.serial} ({device.model})")
            
            return list(self._devices.values())
        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
            return []
    
    def _parse_device_list(self, output: str) -> List[ADBDevice]:
        """Parse `adb devices -l` output."""
        devices = []
        for line in output.strip().split('\n')[1:]:  # Skip header
            line = line.strip()
            if not line:
                continue
            
            parts = line.split()
            if len(parts) < 2:
                continue
            
            serial = parts[0]
            status = parts[1]
            
            # Parse key=value pairs
            props = {}
            for part in parts[2:]:
                if ':' in part:
                    k, v = part.split(':', 1)
                    props[k] = v
            
            device = ADBDevice(
                serial=serial,
                status=status,
                model=props.get('model', ''),
                product=props.get('product', ''),
                device=props.get('device', ''),
            )
            
            # Detect transport type
            if ':' in serial and serial.count(':') == 1:
                device.transport = "wifi"
            
            devices.append(device)
        
        return devices
    
    async def connect_wifi(self, ip: str, port: int = 5555) -> bool:
        """Connect to device over Wi-Fi ADB."""
        target = f"{ip}:{port}"
        
        try:
            # Try to connect
            output = await self._run_adb(["connect", target], timeout=self.config.connect_timeout)
            
            if "connected" in output.lower() or "already connected" in output.lower():
                # Discover the new device
                await self._discover_devices()
                
                # Verify connection
                device = self._devices.get(target)
                if device and device.status == "device":
                    logger.info(f"Connected to {target}")
                    return True
            
            logger.warning(f"Failed to connect to {target}: {output}")
            return False
        except Exception as e:
            logger.error(f"Wi-Fi ADB connect failed: {e}")
            return False
    
    async def disconnect(self, serial: Optional[str] = None) -> bool:
        """Disconnect from device(s)."""
        try:
            if serial:
                await self._run_adb(["disconnect", serial])
                self._devices.pop(serial, None)
            else:
                await self._run_adb(["disconnect"])
                self._devices.clear()
            
            self._connected = len([d for d in self._devices.values() if d.status == "device"]) > 0
            return True
        except Exception as e:
            logger.error(f"Disconnect failed: {e}")
            return False
    
    async def _run_adb(self, args: List[str], timeout: Optional[int] = None) -> str:
        """Run ADB command and return stdout."""
        cmd = [self.config.adb_path] + args
        timeout = timeout or self.config.command_timeout
        
        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            
            if proc.returncode != 0:
                raise RuntimeError(f"ADB command failed: {stderr.decode()}")
            
            return stdout.decode().strip()
        except asyncio.TimeoutError:
            raise RuntimeError(f"ADB command timed out after {timeout}s")
        except Exception as e:
            raise RuntimeError(f"ADB execution failed: {e}")
    
    async def run_shell(self, serial: str, command: str, timeout: Optional[int] = None) -> str:
        """Run shell command on device."""
        args = ["-s", serial, "shell", command]
        return await self._run_adb(args, timeout=timeout)
    
    async def capture_screen(self, serial: str, format: str = "png") -> bytes:
        """Capture device screen via ADB."""
        self._check_device(serial)
        
        # Use screencap
        output = await self._run_adb(
            ["-s", serial, "exec-out", "screencap", "-p"],
            timeout=10
        )
        
        # ADB returns raw PNG/JPG bytes
        if isinstance(output, str):
            return output.encode('latin-1')
        return output
    
    async def capture_screen_base64(self, serial: str, force: bool = False) -> Dict[str, Any]:
        """Capture screen and return base64 with change detection."""
        img_bytes = await self.capture_screen(serial)
        
        # Change detection
        frame_hash = hashlib.md5(img_bytes).hexdigest()
        changed = force or frame_hash != self._last_screenshot_hash
        
        if changed:
            self._last_screenshot_hash = frame_hash
        
        img_b64 = base64.b64encode(img_bytes).decode("ascii")
        
        return {
            "success": True,
            "image_base64": img_b64,
            "hash": frame_hash,
            "changed": changed,
            "timestamp": int(time.time() * 1000),
            "size": len(img_bytes),
        }
    
    async def tap(self, serial: str, x: int, y: int) -> bool:
        """Tap at coordinates."""
        self._check_device(serial)
        await self.run_shell(serial, f"input tap {x} {y}")
        return True
    
    async def swipe(self, serial: str, x1: int, y1: int, x2: int, y2: int, duration: int = 300) -> bool:
        """Swipe from (x1,y1) to (x2,y2)."""
        self._check_device(serial)
        await self.run_shell(serial, f"input swipe {x1} {y1} {x2} {y2} {duration}")
        return True
    
    async def type_text(self, serial: str, text: str) -> bool:
        """Type text (escapes special characters)."""
        self._check_device(serial)
        # Escape for shell
        escaped = text.replace(' ', '%s').replace('"', '\\"').replace("'", "\\'")
        await self.run_shell(serial, f"input text '{escaped}'")
        return True
    
    async def key_event(self, serial: str, keycode: int) -> bool:
        """Send key event."""
        self._check_device(serial)
        await self.run_shell(serial, f"input keyevent {keycode}")
        return True
    
    async def launch_app(self, serial: str, package: str, activity: Optional[str] = None) -> bool:
        """Launch app by package name."""
        self._check_device(serial)
        if activity:
            await self.run_shell(serial, f"am start -n {package}/{activity}")
        else:
            await self.run_shell(serial, f"monkey -p {package} -c android.intent.category.LAUNCHER 1")
        return True
    
    async def list_packages(self, serial: str, filter: Optional[str] = None) -> List[str]:
        """List installed packages."""
        self._check_device(serial)
        cmd = "pm list packages"
        if filter:
            cmd += f" {filter}"
        output = await self.run_shell(serial, cmd)
        packages = []
        for line in output.strip().split('\n'):
            if line.startswith("package:"):
                packages.append(line[8:])
        return packages
    
    async def get_contacts(self, serial: str) -> List[Dict[str, str]]:
        """Query contacts via content provider (requires READ_CONTACTS permission)."""
        self._check_device(serial)
        
        # Query contacts content provider
        cmd = 'content query --uri content://contacts/phones/ --projection "display_name,number"'
        output = await self.run_shell(serial, cmd)
        
        contacts = []
        for line in output.strip().split('\n'):
            if not line:
                continue
            # Parse: Row: 0 display_name=John Doe, number=+1234567890
            match = re.search(r'display_name=([^,]+),\s*number=(.+)', line)
            if match:
                contacts.append({
                    "name": match.group(1),
                    "phone": match.group(2),
                })
        return contacts
    
    async def call_number(self, serial: str, number: str) -> bool:
        """Initiate phone call (requires CALL_PHONE permission)."""
        self._check_device(serial)
        # Use intent to dial
        await self.run_shell(serial, f'am start -a android.intent.action.DIAL -d tel:{number}')
        return True
    
    async def send_sms(self, serial: str, number: str, text: str) -> bool:
        """Send SMS (requires SEND_SMS permission)."""
        self._check_device(serial)
        # Use intent to send SMS
        escaped = text.replace(' ', '%s').replace('"', '\\"')
        await self.run_shell(serial, f'am start -a android.intent.action.SENDTO -d "sms:{number}?body={escaped}"')
        return True
    
    def _check_device(self, serial: str) -> None:
        """Verify device is connected."""
        if serial not in self._devices:
            raise ValueError(f"Device not found: {serial}")
        if self._devices[serial].status != "device":
            raise ValueError(f"Device not ready: {self._devices[serial].status}")
    
    async def get_device_info(self, serial: str) -> Dict[str, Any]:
        """Get device info (model, Android version, etc.)."""
        self._check_device(serial)
        
        info = {"serial": serial}
        
        props = [
            ("model", "ro.product.model"),
            ("manufacturer", "ro.product.manufacturer"),
            ("android_version", "ro.build.version.release"),
            ("api_level", "ro.build.version.sdk"),
            ("brand", "ro.product.brand"),
            ("device", "ro.product.device"),
        ]
        
        for key, prop in props:
            try:
                value = await self.run_shell(serial, f"getprop {prop}")
                info[key] = value.strip()
            except Exception:
                info[key] = "unknown"
        
        # Battery info
        try:
            battery = await self.run_shell(serial, "dumpsys battery")
            info["battery"] = battery
        except Exception:
            pass
        
        return info
    
    def list_devices(self) -> List[ADBDevice]:
        """List all known devices."""
        return list(self._devices.values())
    
    def is_connected(self, serial: Optional[str] = None) -> bool:
        """Check if any device (or specific) is connected."""
        if serial:
            return serial in self._devices and self._devices[serial].status == "device"
        return self._connected


# Global bridge instance
_bridge: Optional[ADBBridge] = None


def get_adb_bridge(config: Optional[ADBConfig] = None) -> ADBBridge:
    """Get or create global ADB bridge instance."""
    global _bridge
    if _bridge is None:
        _bridge = ADBBridge(config)
    return _bridge


async def start_adb_bridge(config: Optional[ADBConfig] = None) -> ADBBridge:
    """Start the ADB bridge."""
    bridge = get_adb_bridge(config)
    await bridge.start()
    return bridge


async def stop_adb_bridge() -> None:
    """Stop the ADB bridge."""
    global _bridge
    if _bridge:
        await _bridge.stop()
        _bridge = None