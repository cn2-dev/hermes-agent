"""CN2 Mobile Control — Android bridge via AccessibilityService + ADB fallback.

$0 local-first — zero paid cloud dependencies.

Components:
- ADBBridge: Wi-Fi ADB fallback for screen capture, input, app control
- AccessibilityService: Android AccessibilityService bridge for UI inspection, gestures
- MobileBridge: Unified interface combining both backends

Android App Requirements:
- com.cn2.mobile app with AccessibilityService
- Accessibility permission granted by user
- USB debugging enabled for ADB fallback
- Wi-Fi ADB enabled for wireless connection

$0 local-first — zero paid cloud dependencies.
"""

__version__ = "0.1.0"

from .bridge import MobileBridge, MobileBridgeConfig, get_mobile_bridge, start_mobile_bridge, stop_mobile_bridge
from .adb_bridge import ADBBridge, ADBConfig, ADBDevice, get_adb_bridge, start_adb_bridge, stop_adb_bridge
from .accessibility import AccessibilityService, AccessibilityConfig, AccessibilityNode, get_accessibility_service, start_accessibility_service, stop_accessibility_service

__all__ = [
    # Bridge
    "MobileBridge",
    "MobileBridgeConfig",
    "get_mobile_bridge",
    "start_mobile_bridge",
    "stop_mobile_bridge",
    # ADB
    "ADBBridge",
    "ADBConfig",
    "ADBDevice",
    "get_adb_bridge",
    "start_adb_bridge",
    "stop_adb_bridge",
    # Accessibility
    "AccessibilityService",
    "AccessibilityConfig",
    "AccessibilityNode",
    "get_accessibility_service",
    "start_accessibility_service",
    "stop_accessibility_service",
]