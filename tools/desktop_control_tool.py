"""Desktop Control Tool — Windows UI Automation and screen vision for CN2.

This tool module wraps the desktop-control skill and exposes its capabilities
as core Hermes tools. Available only in desktop sessions (source=desktop).
$0 local-first — zero paid API dependencies.
"""

import json
import hashlib
import logging
import os
import subprocess
import time
from typing import Any, Optional

from tools.registry import registry, tool_error
from tools.desktop_ui import emit

logger = logging.getLogger(__name__)


def _check_desktop_session() -> bool:
    """Check if we're running in a desktop session with UI access."""
    from gateway.session_context import get_session_env
    return bool(get_session_env("HERMES_UI_SESSION_ID", ""))


def _check_uia_available() -> bool:
    """Check if UI Automation backend is available."""
    try:
        import uiautomation
        return True
    except ImportError:
        try:
            import pywinauto
            return True
        except ImportError:
            return False


def _check_pyautogui_available() -> bool:
    """Check if pyautogui is available."""
    try:
        import pyautogui
        return True
    except ImportError:
        return False


def _check_capture_available() -> bool:
    """Check if screen capture backend is available."""
    try:
        import mss
        return True
    except ImportError:
        try:
            import dxcam
            return True
        except ImportError:
            return False


def _check_build_available() -> bool:
    """Check if build execution is available."""
    return True  # Always available via subprocess


# --- Tool Handlers ---

def _handle_inspect_ui_tree(
    window_title: Optional[str] = None,
    max_depth: int = 10,
    filter_type: Optional[str] = None,
    task_id: Optional[str] = None,
) -> str:
    """Inspect the UI Automation tree for a window or the desktop."""
    if not _check_desktop_session():
        return tool_error("Desktop UI Automation only available in desktop sessions")
    if not _check_uia_available():
        return tool_error("UI Automation backend not available. Install uiautomation or pywinauto")
    
    try:
        import uiautomation as auto
    except ImportError:
        try:
            import pywinauto as auto
        except ImportError:
            return tool_error("No UI Automation backend available")
    
    try:
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if not window.Exists():
                return tool_error(f"Window not found: {window_title}")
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
        
        tree = walk_control(root)
        return json.dumps({"success": True, "tree": tree}, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"UI tree inspection failed: {e}")


def _handle_click_element(
    automation_id: Optional[str] = None,
    name: Optional[str] = None,
    window_title: Optional[str] = None,
    x: Optional[int] = None,
    y: Optional[int] = None,
    button: str = "left",
    double: bool = False,
    task_id: Optional[str] = None,
) -> str:
    """Click a UI element by automation ID, name, or coordinates."""
    if not _check_desktop_session():
        return tool_error("Desktop UI Automation only available in desktop sessions")
    if not _check_uia_available():
        return tool_error("UI Automation backend not available")
    
    try:
        import uiautomation as auto
    except ImportError:
        try:
            import pywinauto as auto
        except ImportError:
            return tool_error("No UI Automation backend available")
    
    try:
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if not window.Exists():
                return tool_error(f"Window not found: {window_title}")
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
            
            return json.dumps({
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
            }, ensure_ascii=False)
        
        if x is not None and y is not None:
            import pyautogui
            pyautogui.click(x, y, button=button)
            return json.dumps({"success": True, "coordinates": {"x": x, "y": y}}, ensure_ascii=False)
        
        return tool_error("Element not found and no coordinates provided")
    except Exception as e:
        return tool_error(f"Click failed: {e}")


def _handle_type_text(
    text: str,
    interval: float = 0.01,
    press_enter: bool = False,
    task_id: Optional[str] = None,
) -> str:
    """Type text at current cursor position."""
    if not _check_desktop_session():
        return tool_error("Desktop input only available in desktop sessions")
    if not _check_pyautogui_available():
        return tool_error("pyautogui not available")
    
    try:
        import pyautogui
        pyautogui.write(text, interval=interval)
        if press_enter:
            pyautogui.press("enter")
        return json.dumps({"success": True, "chars_typed": len(text)}, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"Type text failed: {e}")


def _handle_scroll(
    direction: str = "down",
    amount: int = 300,
    x: Optional[int] = None,
    y: Optional[int] = None,
    task_id: Optional[str] = None,
) -> str:
    """Scroll in active window or at coordinates."""
    if not _check_desktop_session():
        return tool_error("Desktop input only available in desktop sessions")
    if not _check_pyautogui_available():
        return tool_error("pyautogui not available")
    
    try:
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
            return tool_error(f"Invalid direction: {direction}")
        return json.dumps({"success": True, "scrolled": amount, "direction": direction}, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"Scroll failed: {e}")


def _handle_launch_app(
    name: str,
    path: Optional[str] = None,
    args: Optional[list[str]] = None,
    wait: bool = True,
    task_id: Optional[str] = None,
) -> str:
    """Launch an application."""
    if not _check_desktop_session():
        return tool_error("App launch only available in desktop sessions")
    
    import subprocess
    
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
            return json.dumps({"success": True, "pid": proc.pid, "command": " ".join(cmd)}, ensure_ascii=False)
        else:
            proc = subprocess.Popen(cmd)
            return json.dumps({"success": True, "pid": proc.pid, "command": " ".join(cmd)}, ensure_ascii=False)
    except subprocess.TimeoutExpired:
        return json.dumps({"success": True, "pid": proc.pid, "command": " ".join(cmd), "note": "Launch timeout"}, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"Failed to launch {name}: {e}")


def _handle_hotkey(
    keys: list[str],
    window_title: Optional[str] = None,
    task_id: Optional[str] = None,
) -> str:
    """Send keyboard shortcut."""
    if not _check_desktop_session():
        return tool_error("Desktop input only available in desktop sessions")
    if not _check_pyautogui_available():
        return tool_error("pyautogui not available")
    
    try:
        import pyautogui
        import uiautomation as auto
        
        if window_title:
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if window.Exists():
                window.SetFocus()
        
        pyautogui.hotkey(*keys)
        return json.dumps({"success": True, "keys": keys}, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"Hotkey failed: {e}")


def _handle_capture_screen(
    window_title: Optional[str] = None,
    region: Optional[dict[str, int]] = None,
    force: bool = False,
    task_id: Optional[str] = None,
) -> str:
    """Capture screen with change detection."""
    if not _check_desktop_session():
        return tool_error("Screen capture only available in desktop sessions")
    if not _check_capture_available():
        return tool_error("Screen capture backend not available (install mss or dxcam)")
    
    try:
        # Determine capture region
        if window_title:
            import uiautomation as auto
            window = auto.WindowControl(searchDepth=1, Name=window_title)
            if window.Exists():
                rect = window.BoundingRectangle
                region = {
                    "left": rect.left,
                    "top": rect.top,
                    "width": rect.width(),
                    "height": rect.height(),
                }
        
        if hasattr(capture, "grab"):  # dxcam
            if region:
                frame = capture.grab(region=(region["left"], region["top"], region["left"] + region["width"], region["top"] + region["height"]))
            else:
                frame = capture.grab()
            import numpy as np
            img_bytes = frame.tobytes()
        else:  # mss
            import mss
            with mss.mss() as capture:
                monitor = region or {"left": 0, "top": 0, "width": 1920, "height": 1080}
                screenshot = capture.grab(monitor)
                import mss.tools
                import io
                img_bytes = mss.tools.to_png(screenshot.rgb, screenshot.size, io.BytesIO()).getvalue()
        
        import base64
        import hashlib
        frame_hash = hashlib.md5(img_bytes).hexdigest()
        img_b64 = base64.b64encode(img_bytes).decode("ascii")
        
        return json.dumps({
            "success": True,
            "image_base64": img_b64,
            "hash": frame_hash,
            "timestamp": int(time.time() * 1000),
        }, ensure_ascii=False)
    except Exception as e:
        return tool_error(f"Screen capture failed: {e}")


def _handle_run_build(
    command: str,
    cwd: Optional[str] = None,
    timeout: int = 300,
    task_id: Optional[str] = None,
) -> str:
    """Execute build command via terminal (OpenCode/Cline integration)."""
    if not _check_desktop_session():
        return tool_error("Build execution only available in desktop sessions")
    
    import subprocess
    import os
    import time
    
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
        
        return json.dumps({
            "success": proc.returncode == 0,
            "output": proc.stdout,
            "error": proc.stderr,
            "exit_code": proc.returncode,
            "duration_ms": duration_ms,
            "command": command,
        }, ensure_ascii=False)
    except subprocess.TimeoutExpired:
        return json.dumps({
            "success": False,
            "output": "",
            "error": f"Build timed out after {timeout}s",
            "exit_code": -1,
            "duration_ms": timeout * 1000,
            "command": command,
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "success": False,
            "output": "",
            "error": str(e),
            "exit_code": -1,
            "duration_ms": 0,
            "command": command,
        }, ensure_ascii=False)


# --- Check Functions ---

def _check_inspect_ui_tree() -> bool:
    return _check_desktop_session() and _check_uia_available()

def _check_click_element() -> bool:
    return _check_desktop_session() and _check_uia_available()

def _check_type_text() -> bool:
    return _check_desktop_session()

def _check_scroll() -> bool:
    return _check_desktop_session()

def _check_launch_app() -> bool:
    return _check_desktop_session()

def _check_hotkey() -> bool:
    return _check_desktop_session()

def _check_capture_screen() -> bool:
    return _check_desktop_session() and _check_capture_available()

def _check_run_build() -> bool:
    return _check_desktop_session()


# --- Register Tools ---

# inspect_ui_tree
registry.register(
    name="inspect_ui_tree",
    toolset="desktop_control",
    schema={
        "name": "inspect_ui_tree",
        "description": "Inspect the UI Automation tree for a window or the desktop",
        "parameters": {
            "type": "object",
            "properties": {
                "window_title": {"type": "string", "description": "Window title to inspect (default: foreground)"},
                "max_depth": {"type": "integer", "description": "Maximum tree depth", "default": 10},
                "filter_type": {"type": "string", "description": "Filter by control type name"},
            },
            "required": [],
        },
    },
    handler=lambda args, **kw: _handle_inspect_ui_tree(
        window_title=args.get("window_title"),
        max_depth=args.get("max_depth", 10),
        filter_type=args.get("filter_type"),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_inspect_ui_tree,
    requires_env=[],
)

# click_element
registry.register(
    name="click_element",
    toolset="desktop_control",
    schema={
        "name": "click_element",
        "description": "Click a UI element by automation ID, name, or coordinates",
        "parameters": {
            "type": "object",
            "properties": {
                "automation_id": {"type": "string", "description": "Element's AutomationId"},
                "name": {"type": "string", "description": "Element's display name"},
                "window_title": {"type": "string", "description": "Target window title"},
                "x": {"type": "integer", "description": "Fallback X coordinate"},
                "y": {"type": "integer", "description": "Fallback Y coordinate"},
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                "double": {"type": "boolean", "default": False},
            },
            "required": [],
        },
    },
    handler=lambda args, **kw: _handle_click_element(
        automation_id=args.get("automation_id"),
        name=args.get("name"),
        window_title=args.get("window_title"),
        x=args.get("x"),
        y=args.get("y"),
        button=args.get("button", "left"),
        double=args.get("double", False),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_click_element,
    requires_env=[],
)

# type_text
registry.register(
    name="type_text",
    toolset="desktop_control",
    schema={
        "name": "type_text",
        "description": "Type text at current cursor position",
        "parameters": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "Text to type"},
                "interval": {"type": "number", "description": "Delay between keystrokes", "default": 0.01},
                "press_enter": {"type": "boolean", "default": False},
            },
            "required": ["text"],
        },
    },
    handler=lambda args, **kw: _handle_type_text(
        text=args.get("text", ""),
        interval=args.get("interval", 0.01),
        press_enter=args.get("press_enter", False),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_type_text,
    requires_env=[],
)

# scroll
registry.register(
    name="scroll",
    toolset="desktop_control",
    schema={
        "name": "scroll",
        "description": "Scroll in active window or at coordinates",
        "parameters": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "enum": ["up", "down", "left", "right"], "default": "down"},
                "amount": {"type": "integer", "description": "Scroll amount in pixels", "default": 300},
                "x": {"type": "integer", "description": "X coordinate for scroll"},
                "y": {"type": "integer", "description": "Y coordinate for scroll"},
            },
            "required": [],
        },
    },
    handler=lambda args, **kw: _handle_scroll(
        direction=args.get("direction", "down"),
        amount=args.get("amount", 300),
        x=args.get("x"),
        y=args.get("y"),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_scroll,
    requires_env=[],
)

# launch_app
registry.register(
    name="launch_app",
    toolset="desktop_control",
    schema={
        "name": "launch_app",
        "description": "Launch an application",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "App name or executable"},
                "path": {"type": "string", "description": "Full executable path"},
                "args": {"type": "array", "items": {"type": "string"}, "description": "Command line arguments"},
                "wait": {"type": "boolean", "default": True},
            },
            "required": ["name"],
        },
    },
    handler=lambda args, **kw: _handle_launch_app(
        name=args.get("name", ""),
        path=args.get("path"),
        args=args.get("args"),
        wait=args.get("wait", True),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_launch_app,
    requires_env=[],
)

# hotkey
registry.register(
    name="hotkey",
    toolset="desktop_control",
    schema={
        "name": "hotkey",
        "description": "Send keyboard shortcut",
        "parameters": {
            "type": "object",
            "properties": {
                "keys": {"type": "array", "items": {"type": "string"}, "description": "Keys to press (e.g., ['ctrl', 's'])"},
                "window_title": {"type": "string", "description": "Target window title"},
            },
            "required": ["keys"],
        },
    },
    handler=lambda args, **kw: _handle_hotkey(
        keys=args.get("keys", []),
        window_title=args.get("window_title"),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_hotkey,
    requires_env=[],
)

# capture_screen
registry.register(
    name="capture_screen",
    toolset="desktop_control",
    schema={
        "name": "capture_screen",
        "description": "Capture screen with change detection",
        "parameters": {
            "type": "object",
            "properties": {
                "window_title": {"type": "string", "description": "Specific window to capture"},
                "region": {"type": "object", "description": "Region {x, y, width, height}"},
                "force": {"type": "boolean", "default": False},
            },
            "required": [],
        },
    },
    handler=lambda args, **kw: _handle_capture_screen(
        window_title=args.get("window_title"),
        region=args.get("region"),
        force=args.get("force", False),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_capture_screen,
    requires_env=[],
)

# run_build
registry.register(
    name="run_build",
    toolset="desktop_control",
    schema={
        "name": "run_build",
        "description": "Execute build command via terminal (OpenCode/Cline integration)",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "Build command (e.g., 'npm run build')"},
                "cwd": {"type": "string", "description": "Working directory"},
                "timeout": {"type": "integer", "description": "Timeout in seconds", "default": 300},
            },
            "required": ["command"],
        },
    },
    handler=lambda args, **kw: _handle_run_build(
        command=args.get("command", ""),
        cwd=args.get("cwd"),
        timeout=args.get("timeout", 300),
        task_id=kw.get("task_id"),
    ),
    check_fn=_check_run_build,
    requires_env=[],
)