---
name: desktop-control
version: "0.1.0"
description: "Windows desktop autonomous control via UI Automation and screen vision — $0 local-first"
author: "CN2"
license: "MIT"
min_hermes_version: "0.1.0"
tags:
  - windows
  - automation
  - ui-automation
  - screen-capture
  - computer-use
  - local-first
---

# Desktop Control Skill

Provides CN2 with the ability to control Windows desktop applications, capture screen content, and execute autonomous build/test workflows — 100% locally with zero paid API dependencies.

## Capabilities

- **Screen Vision**: Capture screen with change-gated diffing and sensitive window masking (local mss/dxcam)
- **UI Automation**: Inspect, click, type, scroll via Windows UI Automation (uiautomation/pywinauto)
- **Input Control**: Mouse/keyboard via pyautogui with safety guardrails
- **App Management**: Launch, focus, close applications
- **Build Integration**: Execute builds via OpenCode/Cline terminal tools

## Execution Modes

| Mode | Description | Pointer | Safety |
|------|-------------|---------|--------|
| `guide` | Highlight/point only, no clicks | Never moves | Tier 1 (auto) |
| `dry-run` | Plan actions, show preview | Never moves | Tier 1 (auto) |
| `background` | UIA actions in target app | Never moves | Tier 2 (confirm) |
| `drive` | Real mouse/keyboard input | Moves | Tier 2 (confirm) |

## Safety Policy (3-Tier)

- **Tier 1 (Auto)**: Screen capture, UI inspection, app listing
- **Tier 2 (Confirm)**: Click, type, scroll, launch app, hotkey, build execute
- **Tier 3 (Block/PIN)**: File delete, registry edit, financial, credentials

## Emergency Stop

Press `Esc` twice within 1 second to immediately abort all running desktop automation.

## Configuration

```yaml
desktop_control:
  capture:
    backend: "mss"  # or "dxcam"
    diff_threshold: 5  # pixel difference % to trigger capture
    sensitive_windows: []  # window titles to mask
  uia:
    backend: "uiautomation"  # or "pywinauto"
    timeout_ms: 5000
  input:
    backend: "pyautogui"
    failsafe: true  # move mouse to corner to abort
  safety:
    tier: 2  # 1=auto, 2=confirm, 3=block
    esc_twice_ms: 1000
  build:
    terminal_tool: "terminal.exec"  # OpenCode/Cline integration
```

## Tools

### `inspect_ui_tree`
Get the UI Automation tree for a window or the desktop.

**Args:**
- `window_title` (string, optional): Window title to inspect (default: foreground)
- `max_depth` (int, optional): Max tree depth (default: 10)
- `filter_type` (string, optional): Filter by control type/name

**Returns:** JSON tree of UI elements with properties (name, control_type, bounding_rect, automation_id, etc.)

### `click_element`
Click a UI element by automation ID, name, or coordinates.

**Args:**
- `automation_id` (string, optional): Element's AutomationId
- `name` (string, optional): Element's display name
- `window_title` (string, optional): Target window
- `x` (int, optional): Fallback X coordinate
- `y` (int, optional): Fallback Y coordinate
- `button` (string, optional): "left", "right", "middle" (default: "left")
- `double` (bool, optional): Double-click (default: false)

**Returns:** `{ success: true, element: {...} }`

### `type_text`
Type text into a focused element or at current cursor.

**Args:**
- `text` (string): Text to type
- `interval` (float, optional): Delay between keystrokes (default: 0.01)
- `press_enter` (bool, optional): Press Enter after typing (default: false)

**Returns:** `{ success: true, chars_typed: int }`

### `scroll`
Scroll in active window or at coordinates.

**Args:**
- `direction` (string): "up", "down", "left", "right"
- `amount` (int, optional): Scroll amount in pixels (default: 300)
- `x` (int, optional): X coordinate for scroll
- `y` (int, optional): Y coordinate for scroll

**Returns:** `{ success: true, scrolled: int, direction: string }`

### `launch_app`
Launch an application by name, path, or command.

**Args:**
- `name` (string): App name (e.g., "notepad", "code", "chrome")
- `path` (string, optional): Full executable path
- `args` (string[], optional): Command line arguments
- `wait` (bool, optional): Wait for launch (default: true)

**Returns:** `{ success: true, pid: int, window_title: string }`

### `hotkey`
Send a keyboard shortcut.

**Args:**
- `keys` (string[]): Keys to press (e.g., ["ctrl", "s"])
- `window_title` (string, optional): Target window

**Returns:** `{ success: true }`

### `capture_screen`
Capture screen with change detection.

**Args:**
- `window_title` (string, optional): Specific window to capture
- `region` (object, optional): `{x, y, width, height}` region
- `force` (bool, optional): Force capture even if no change detected

**Returns:** `{ success: true, image_base64: string, changed: bool, timestamp: int }`

### `run_build`
Execute build command via terminal (OpenCode/Cline integration).

**Args:**
- `command` (string): Build command (e.g., "npm run build", "cargo build", "pnpm run build")
- `cwd` (string, optional): Working directory
- `timeout` (int, optional): Timeout in seconds (default: 300)

**Returns:** `{ success: bool, output: string, exit_code: int, duration_ms: int }`