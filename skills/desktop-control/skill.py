"""Desktop Control Skill implementation for Windows — $0 local-first."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import subprocess
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class DesktopControlConfig:
    """Configuration for desktop control."""
    capture: dict = field(default_factory=lambda: {
        "backend": "mss",
        "diff_threshold": 5,
        "sensitive_windows": [],
    })
    uia: dict = field(default_factory=lambda: {
        "backend": "uiautomation",
        "timeout_ms": 5000,
    })
    input: dict = field(default_factory=lambda: {
        "backend": "pyautogui",
        "failsafe": True,
    })
    safety: dict = field(default_factory=lambda: {
        "tier": 2,
        "esc_twice_ms": 1000,
    })
    build: dict = field(default_factory=lambda: {
        "terminal_tool": "terminal.exec",
    })


class DesktopControlSkill:
    """Windows desktop control via UI Automation and screen capture — $0 local-first."""
    
    def __init__(self, config: Optional[DesktopControlConfig] = None):
        self.config = config or DesktopControlConfig()
        self._capture_backend = None
        self._uia_backend = None
        self._input_backend = None
        self._last_frame = None
        self._last_frame_time = 0
        self._lock = threading.Lock()
        
        # Emergency stop state
        self._emergency_stop = False
        self._esc_press_times: list[float] = []
        
        # Start emergency stop listener
        self._start_esc_listener()
    
    def _start_esc_listener(self) -> None:
        """Start global ESC key listener for emergency stop."""
        try:
            from pynput import keyboard
            
            def on_press(key):
                if key == keyboard.Key.esc:
                    now = time.time()
                    self._esc_press_times.append(now)
                    # Keep only presses within the window
                    window = self.config.safety.get("esc_twice_ms", 1000) / 1000
                    self._esc_press_times = [t for t in self._esc_press_times if now - t < window]
                    
                    if len(self._esc_press_times) >= 2:
                        self._emergency_stop = True
                        logger.warning("EMERGENCY STOP: Esc pressed twice - aborting all automation")
                        self._esc_press_times.clear()
            
            listener = keyboard.Listener(on_press=on_press)
            listener.daemon = True
            listener.start()
            logger.info("Emergency stop listener started (Esc×2 to abort)")
        except ImportError:
            logger.warning("pynput not available - emergency stop disabled")
        except Exception as e:
            logger.warning(f"Failed to start emergency stop listener: {e}")
    
    def _check_emergency_stop(self) -> None:
        """Check and raise if emergency stop was triggered."""
        if self._emergency_stop:
            self._emergency_stop = False
            raise RuntimeError("Emergency stop activated (Esc×2) - all automation aborted")
    
    def _get_capture_backend(self):
        """Lazy-load screen capture backend."""
        if self._capture_backend is None:
            backend = self.config.capture.get("backend", "mss")
            if backend == "dxcam":
                try:
                    import dxcam
                    self._capture_backend = dxcam.create()
                    logger.info("Using dxcam for screen capture")
                except ImportError:
                    logger.warning("dxcam not available, falling back to mss")
                    backend = "mss"
            
            if backend == "mss":
                import mss
                self._capture_backend = mss.mss()
                logger.info("Using mss for screen capture")
        return self._capture_backend
    
    def _get_uia_backend(self):
        """Lazy-load UI Automation backend."""
        if self._uia_backend is None:
            backend = self.config.uia.get("backend", "uiautomation")
            if backend == "uiautomation":
                try:
                    import uiautomation as auto
                    self._uia_backend = auto
                    logger.info("Using uiautomation for UI Automation")
                except ImportError:
                    logger.warning("uiautomation not available, trying pywinauto")
                    backend = "pywinauto"
            
            if backend == "pywinauto":
                try:
                    import pywinauto
                    self._uia_backend = pywinauto
                    logger.info("Using pywinauto for UI Automation")
                except ImportError:
                    raise RuntimeError("No UI Automation backend available. Install uiautomation or pywinauto.")
        return self._uia_backend
    
    def _get_input_backend(self):
        """Lazy-load input backend."""
        if self._input_backend is None:
            backend = self.config.input.get("backend", "pyautogui")
            if backend == "pyautogui":
                import pyautogui
                pyautogui.FAILSAFE = self.config.input.get("failsafe", True)
                pyautogui.PAUSE = 0.01
                self._input_backend = pyautogui
                logger.info("Using pyautogui for input")
        return self._input_backend
    
    def _check_safety_tier(self, tier: int, action: str) -> bool:
        """Check if action is allowed at current safety tier."""
        current_tier = self.config.safety.get("tier", 2)
        if tier > current_tier:
            if current_tier == 1:
                raise PermissionError(f"Action '{action}' requires Tier 2 (confirm) but safety is Tier 1 (auto)")
            elif current_tier == 2 and tier == 3:
                raise PermissionError(f"Action '{action}' requires Tier 3 (PIN) but safety is Tier 2 (confirm)")
        return True
    
    def inspect_ui_tree(
        self,
        window_title: Optional[str] = None,
        max_depth: int = 10,
        filter_type: Optional[str] = None,
    ) -> dict[str, Any]:
        """Inspect UI Automation tree."""
        self._check_emergency_stop()
        self._check_safety_tier(1, "inspect_ui_tree")
        
        auto = self._get_uia_backend()
        
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if not window.Exists():
                raise ValueError(f"Window not found: {window_title}")
            root = window
        else:
            root = auto.GetRootControl()
        
        def walk_control(control, depth=0):
            if depth > max_depth:
                return None
            try:
                rect = control.BoundingRectangle
                result = {
                    "name": control.Name,
                    "control_type": control.ControlTypeName,
                    "automation_id": control.AutomationId,
                    "class_name": control.ClassName,
                    "rect": {
                        "left": rect.left,
                        "top": rect.top,
                        "right": rect.right,
                        "bottom": rect.bottom,
                        "width": rect.width(),
                        "height": rect.height(),
                    } if rect else None,
                    "is_enabled": control.IsEnabled,
                    "is_visible": control.IsVisible,
                    "children": [],
                }
                if filter_type and filter_type.lower() not in control.ControlTypeName.lower():
                    return None
                for child in control.GetChildren():
                    child_result = walk_control(child, depth + 1)
                    if child_result:
                        result["children"].append(child_result)
                return result
            except Exception as e:
                logger.debug(f"Error walking control: {e}")
                return None
        
        return walk_control(root)
    
    def click_element(
        self,
        automation_id: Optional[str] = None,
        name: Optional[str] = None,
        window_title: Optional[str] = None,
        x: Optional[int] = None,
        y: Optional[int] = None,
        button: str = "left",
        double: bool = False,
    ) -> dict[str, Any]:
        """Click a UI element."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "click_element")
        
        auto = self._get_uia_backend()
        
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if not window.Exists():
                raise ValueError(f"Window not found: {window_title}")
        else:
            window = auto.GetForegroundControl()
        
        element = None
        if automation_id:
            element = window.Control(AutomationId=automation_id)
        elif name:
            element = window.Control(Name=name)
        
        if element and element.Exists():
            if hasattr(element, "Click"):
                if double:
                    element.DoubleClick()
                else:
                    element.Click()
            else:
                import pyautogui
                rect = element.BoundingRectangle
                click_x = rect.left + rect.width() // 2
                click_y = rect.top + rect.height() // 2
                pyautogui.click(click_x, click_y, button=button)
            
            return {
                "success": True,
                "element": {
                    "name": element.Name,
                    "automation_id": element.AutomationId,
                    "control_type": element.ControlTypeName,
                    "rect": {
                        "left": rect.left,
                        "top": rect.top,
                        "right": rect.right,
                        "bottom": rect.bottom,
                    } if (rect := element.BoundingRectangle) else None,
                },
            }
        
        if x is not None and y is not None:
            import pyautogui
            pyautogui.click(x, y, button=button)
            return {"success": True, "coordinates": {"x": x, "y": y}}
        
        raise ValueError("Element not found and no coordinates provided")
    
    def type_text(self, text: str, interval: float = 0.01, press_enter: bool = False) -> dict[str, Any]:
        """Type text at current cursor position."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "type_text")
        
        import pyautogui
        pyautogui.write(text, interval=interval)
        if press_enter:
            pyautogui.press("enter")
        return {"success": True, "chars_typed": len(text)}
    
    def scroll(
        self,
        direction: str = "down",
        amount: int = 300,
        x: Optional[int] = None,
        y: Optional[int] = None,
    ) -> dict[str, Any]:
        """Scroll in active window or at coordinates."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "scroll")
        
        import pyautogui
        if x is not None and y is not None:
            pyautogui.moveTo(x, y, duration=0.1)
        if direction == "up":
            pyautogui.scroll(amount)
        elif direction == "down":
            pyautogui.scroll(-amount)
        elif direction == "left":
            pyautogui.hscroll(-amount)
        elif direction == "right":
            pyautogui.hscroll(amount)
        else:
            raise ValueError(f"Invalid direction: {direction}")
        return {"success": True, "scrolled": amount, "direction": direction}
    
    def launch_app(
        self,
        name: str,
        path: Optional[str] = None,
        args: Optional[list[str]] = None,
        wait: bool = True,
    ) -> dict[str, Any]:
        """Launch an application."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "launch_app")
        
        app_paths = {
            "notepad": "notepad.exe",
            "calculator": "calc.exe",
            "explorer": "explorer.exe",
            "cmd": "cmd.exe",
            "powershell": "powershell.exe",
            "code": "code.exe",
            "chrome": "chrome.exe",
            "firefox": "firefox.exe",
            "edge": "msedge.exe",
            "terminal": "wt.exe",
        }
        
        executable = path or app_paths.get(name.lower(), name)
        cmd = [executable] + (args or [])
        
        try:
            if wait:
                proc = subprocess.Popen(cmd)
                proc.wait(timeout=10)
                return {"success": True, "pid": proc.pid, "command": " ".join(cmd)}
            else:
                proc = subprocess.Popen(cmd)
                return {"success": True, "pid": proc.pid, "command": " ".join(cmd)}
        except subprocess.TimeoutExpired:
            return {"success": True, "pid": proc.pid, "command": " ".join(cmd), "note": "Launch timeout"}
        except Exception as e:
            raise RuntimeError(f"Failed to launch {name}: {e}")
    
    def hotkey(self, keys: list[str], window_title: Optional[str] = None) -> dict[str, Any]:
        """Send keyboard shortcut."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "hotkey")
        
        import pyautogui
        import uiautomation as auto
        
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if window.Exists():
                window.SetFocus()
        
        pyautogui.hotkey(*keys)
        return {"success": True, "keys": keys}
    
    def capture_screen(
        self,
        window_title: Optional[str] = None,
        region: Optional[dict[str, int]] = None,
        force: bool = False,
    ) -> dict[str, Any]:
        """Capture screen with change detection."""
        self._check_emergency_stop()
        self._check_safety_tier(1, "capture_screen")
        
        capture = self._get_capture_backend()
        
        # Determine capture region
        if window_title:
            auto = self._get_uia_backend()
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if window.Exists():
                rect = window.BoundingRectangle
                region = {
                    "left": rect.left,
                    "top": rect.top,
                    "width": rect.width(),
                    "height": rect.height(),
                }
        
        # Capture
        if hasattr(capture, "grab"):  # dxcam
            if region:
                frame = capture.grab(region=(region["left"], region["top"], region["left"] + region["width"], region["top"] + region["height"]))
            else:
                frame = capture.grab()
            import numpy as np
            img_bytes = frame.tobytes()
        else:  # mss
            monitor = region or {"left": 0, "top": 0, "width": 1920, "height": 1080}
            screenshot = capture.grab(monitor)
            import mss.tools
            import io
            img_bytes = mss.tools.to_png(screenshot.rgb, screenshot.size, io.BytesIO()).getvalue()
        
        # Change detection
        frame_hash = hashlib.md5(img_bytes).hexdigest()
        changed = force or frame_hash != self._last_frame
        
        with self._lock:
            self._last_frame = frame_hash
            self._last_frame_time = time.time()
        
        img_b64 = base64.b64encode(img_bytes).decode("ascii")
        
        return {
            "success": True,
            "image_base64": img_b64,
            "changed": changed,
            "timestamp": int(time.time() * 1000),
            "hash": frame_hash,
        }
    
    def run_build(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout: int = 300,
    ) -> dict[str, Any]:
        """Execute build command via terminal (OpenCode/Cline integration)."""
        self._check_emergency_stop()
        self._check_safety_tier(2, "run_build")
        
        work_dir = cwd or os.getcwd()
        
        try:
            start_time = time.time()
            proc = subprocess.run(
                command,
                shell=True,
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            duration_ms = int((time.time() - start_time) * 1000)
            
            return {
                "success": proc.returncode == 0,
                "output": proc.stdout,
                "error": proc.stderr,
                "exit_code": proc.returncode,
                "duration_ms": duration_ms,
                "command": command,
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "",
                "error": f"Build timed out after {timeout}s",
                "exit_code": -1,
                "duration_ms": timeout * 1000,
                "command": command,
            }
        except Exception as e:
            return {
                "success": False,
                "output": "",
                "error": str(e),
                "exit_code": -1,
                "duration_ms": 0,
                "command": command,
            }


def create_desktop_control_skill(config: Optional[dict] = None) -> DesktopControlSkill:
    """Factory function to create desktop control skill."""
    if config:
        dc_config = DesktopControlConfig(**config)
    else:
        dc_config = DesktopControlConfig()
    return DesktopControlSkill(dc_config)