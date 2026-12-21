"""Desktop Control tools for Hermes agent integration — $0 local-first."""

from __future__ import annotations

import json
from typing import Any, Optional

from .skill import DesktopControlSkill, create_desktop_control_skill

# Global skill instance
_skill: Optional[DesktopControlSkill] = None


def get_skill() -> DesktopControlSkill:
    """Get or create the desktop control skill instance."""
    global _skill
    if _skill is None:
        _skill = create_desktop_control_skill()
    return _skill


def inspect_ui_tree(
    window_title: Optional[str] = None,
    max_depth: int = 10,
    filter_type: Optional[str] = None,
) -> str:
    """Inspect the UI Automation tree for a window or the desktop.
    
    Args:
        window_title: Window title to inspect (default: foreground window)
        max_depth: Maximum tree depth to traverse
        filter_type: Filter by control type name (e.g., "Button", "Edit")
    
    Returns:
        JSON string of the UI tree
    """
    skill = get_skill()
    result = skill.inspect_ui_tree(window_title, max_depth, filter_type)
    return json.dumps(result, indent=2)


def click_element(
    automation_id: Optional[str] = None,
    name: Optional[str] = None,
    window_title: Optional[str] = None,
    x: Optional[int] = None,
    y: Optional[int] = None,
    button: str = "left",
    double: bool = False,
) -> str:
    """Click a UI element by automation ID, name, or coordinates.
    
    Args:
        automation_id: Element's AutomationId
        name: Element's display name
        window_title: Target window title
        x: Fallback X coordinate
        y: Fallback Y coordinate
        button: Mouse button (left, right, middle)
        double: Double-click
    
    Returns:
        JSON result with success status and element info
    """
    skill = get_skill()
    result = skill.click_element(
        automation_id=automation_id,
        name=name,
        window_title=window_title,
        x=x,
        y=y,
        button=button,
        double=double,
    )
    return json.dumps(result)


def type_text(
    text: str,
    interval: float = 0.01,
    press_enter: bool = False,
) -> str:
    """Type text at current cursor position.
    
    Args:
        text: Text to type
        interval: Delay between keystrokes
        press_enter: Press Enter after typing
    
    Returns:
        JSON result with success status
    """
    skill = get_skill()
    result = skill.type_text(text, interval, press_enter)
    return json.dumps(result)


def scroll(
    direction: str = "down",
    amount: int = 300,
    x: Optional[int] = None,
    y: Optional[int] = None,
) -> str:
    """Scroll in active window or at coordinates.
    
    Args:
        direction: up, down, left, right
        amount: Scroll amount in pixels
        x: X coordinate for scroll
        y: Y coordinate for scroll
    
    Returns:
        JSON result with success status
    """
    skill = get_skill()
    result = skill.scroll(direction, amount, x, y)
    return json.dumps(result)


def launch_app(
    name: str,
    path: Optional[str] = None,
    args: Optional[list[str]] = None,
    wait: bool = True,
) -> str:
    """Launch an application.
    
    Args:
        name: App name or executable
        path: Full executable path
        args: Command line arguments
        wait: Wait for launch
    
    Returns:
        JSON result with success status and PID
    """
    skill = get_skill()
    result = skill.launch_app(name, path, args, wait)
    return json.dumps(result)


def hotkey(
    keys: list[str],
    window_title: Optional[str] = None,
) -> str:
    """Send keyboard shortcut.
    
    Args:
        keys: Keys to press (e.g., ["ctrl", "s"])
        window_title: Target window title
    
    Returns:
        JSON result with success status
    """
    skill = get_skill()
    result = skill.hotkey(keys, window_title)
    return json.dumps(result)


def capture_screen(
    window_title: Optional[str] = None,
    region: Optional[dict[str, int]] = None,
    force: bool = False,
) -> str:
    """Capture screen with change detection.
    
    Args:
        window_title: Specific window to capture
        region: {x, y, width, height} region
        force: Force capture even if no change
    
    Returns:
        JSON result with base64 image and change status
    """
    skill = get_skill()
    result = skill.capture_screen(window_title, region, force)
    return json.dumps(result)


def run_build(
    command: str,
    cwd: Optional[str] = None,
    timeout: int = 300,
) -> str:
    """Execute build command via terminal (OpenCode/Cline integration).
    
    Args:
        command: Build command (e.g., "npm run build", "cargo build")
        cwd: Working directory
        timeout: Timeout in seconds
    
    Returns:
        JSON result with output, exit code, and duration
    """
    skill = get_skill()
    result = skill.run_build(command, cwd, timeout)
    return json.dumps(result)


# Tool schemas for Hermes registration
TOOL_SCHEMAS = {
    "inspect_ui_tree": {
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
    "click_element": {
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
    "type_text": {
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
    "scroll": {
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
    "launch_app": {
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
    "hotkey": {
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
    "capture_screen": {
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
    "run_build": {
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
}


def register_desktop_control_tools(tool_registry: Any) -> None:
    """Register desktop control tools with Hermes tool registry."""
    for name, schema in TOOL_SCHEMAS.items():
        tool_func = globals()[name]
        tool_registry.register(
            name=name,
            func=tool_func,
            schema=schema,
            requires_confirmation=True,  # Tier 2 actions require confirmation
        )