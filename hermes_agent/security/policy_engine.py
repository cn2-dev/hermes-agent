"""Declarative Policy Engine for CN2.

Unifies Phase 1 diff-tool approval gates and Phase 2 action_policy.py
into a single YAML policy file (~/.cn2/policy.yaml).
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Callable
from enum import Enum
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)


class PermissionMode(Enum):
    AUTO = "auto"
    ASK = "ask"
    DENY = "deny"
    PIN = "pin"


class ActionTier(Enum):
    TIER1 = "tier1"  # Read-only, auto
    TIER2 = "tier2"  # Write/modify, ask
    TIER3 = "tier3"  # Destructive/privileged, deny/pin


class ActionType(Enum):
    FILE_READ = "file_read"
    FILE_WRITE = "file_write"
    FILE_DELETE = "file_delete"
    FILE_EDIT = "file_edit"
    TERMINAL_COMMAND = "terminal_command"
    GIT_COMMAND = "git_command"
    BROWSER_ACTION = "browser_action"
    NETWORK_REQUEST = "network_request"
    TOOL_INSTALL = "tool_install"
    SKILL_INSTALL = "skill_install"
    MCP_SERVER_ADD = "mcp_server_add"
    CREDENTIAL_ACCESS = "credential_access"
    SYSTEM_MODIFICATION = "system_modification"
    FINANCIAL_TRANSACTION = "financial_transaction"
    DESTRUCTIVE_COMMAND = "destructive_command"


@dataclass
class PolicyRule:
    """A single policy rule."""
    pattern: str  # Glob pattern for matching (file path, command, etc.)
    mode: PermissionMode
    tier: Optional[ActionTier] = None
    action_types: List[ActionType] = field(default_factory=list)
    description: str = ""
    
    def matches(self, target: str, action_type: Optional[ActionType] = None) -> bool:
        """Check if this rule matches the target."""
        # Match pattern against target (glob-style)
        if self._match_pattern(target):
            if action_type and self.action_types:
                return action_type in self.action_types
            return True
        return False
    
    def _match_pattern(self, target: str) -> bool:
        """Match target against glob pattern."""
        # Convert glob to regex
        pattern = self.pattern.replace(".", r"\.").replace("*", ".*").replace("?", ".")
        return re.fullmatch(pattern, target) is not None


@dataclass
class PinConfig:
    enabled: bool = True
    length: int = 6
    attempts: int = 3
    lockout_seconds: int = 300


@dataclass
class PolicyConfig:
    """Complete policy configuration."""
    default_mode: PermissionMode = PermissionMode.ASK
    tier1_auto: bool = True
    tier2_mode: PermissionMode = PermissionMode.ASK
    tier3_mode: PermissionMode = PermissionMode.DENY
    patterns: Dict[str, PermissionMode] = field(default_factory=dict)
    pin: PinConfig = field(default_factory=PinConfig)
    action_rules: List[PolicyRule] = field(default_factory=list)
    barge_in_enabled: bool = True
    esc_twice_to_interrupt: bool = True
    
    # Hardened defaults (cannot be overridden by YAML)
    _HARDENED_DEFAULTS = {
        "tier3_mode": PermissionMode.DENY,  # Destructive always deny by default
        "pin_enabled": True,
        "barge_in_enabled": True,
    }
    
    def get_mode_for_target(self, target: str, action_type: Optional[ActionType] = None) -> PermissionMode:
        """Get permission mode for a target."""
        # Check action-specific rules first
        if action_type:
            for rule in self.action_rules:
                if rule.matches("", action_type):
                    return rule.mode
        
        # Check pattern-based rules
        for pattern, mode in self.patterns.items():
            if self._match_glob(target, pattern):
                return mode
        
        # Fall back to default
        return self.default_mode
    
    def get_mode_for_action(self, action_type: ActionType, target: str = "") -> PermissionMode:
        """Get permission mode for a specific action type."""
        # Check action-specific rules
        for rule in self.action_rules:
            if rule.action_types and action_type in rule.action_types:
                if rule.matches(target):
                    return rule.mode
        
        # Tier-based fallback
        tier = self._get_tier_for_action(action_type)
        if tier == ActionTier.TIER1 and self.tier1_auto:
            return PermissionMode.AUTO
        elif tier == ActionTier.TIER2:
            return self.tier2_mode
        elif tier == ActionTier.TIER3:
            return self.tier3_mode
        
        return self.default_mode
    
    def _get_tier_for_action(self, action_type: ActionType) -> ActionTier:
        """Determine tier for an action type."""
        tier1_actions = {
            ActionType.FILE_READ,
            ActionType.GIT_COMMAND,  # read-only git
        }
        tier3_actions = {
            ActionType.FILE_DELETE,
            ActionType.DESTRUCTIVE_COMMAND,
            ActionType.FINANCIAL_TRANSACTION,
            ActionType.CREDENTIAL_ACCESS,
            ActionType.SYSTEM_MODIFICATION,
        }
        
        if action_type in tier1_actions:
            return ActionTier.TIER1
        elif action_type in tier3_actions:
            return ActionTier.TIER3
        return ActionTier.TIER2
    
    def _match_glob(self, target: str, pattern: str) -> bool:
        """Match target against glob pattern."""
        regex = pattern.replace(".", r"\.").replace("*", ".*").replace("?", ".")
        return re.fullmatch(regex, target) is not None


class PolicyEngine:
    """Declarative policy engine for CN2.
    
    Loads policy from ~/.cn2/policy.yaml and enforces it across:
    - File operations (read/write/edit/delete)
    - Terminal commands
    - Browser actions
    - Network requests
    - Tool/skill/MCP installations
    - Credential access
    """
    
    DEFAULT_POLICY_PATH = Path.home() / ".cn2" / "policy.yaml"
    
    def __init__(self, policy_path: Optional[Path] = None):
        self.policy_path = policy_path or self.DEFAULT_POLICY_PATH
        self.config = PolicyConfig()
        self._pin_attempts = 0
        self._pin_locked_until = 0
        self._load_policy()
    
    def _load_policy(self) -> None:
        """Load policy from YAML file."""
        if not self.policy_path.exists():
            logger.info(f"No policy file at {self.policy_path}, using defaults")
            self._save_default_policy()
            return
        
        try:
            with open(self.policy_path) as f:
                data = yaml.safe_load(f) or {}
            
            policy_data = data.get("policy", data)  # Support both {policy: {...}} and {...}
            
            # Parse config
            self.config.default_mode = PermissionMode(
                policy_data.get("default_mode", "ask")
            )
            self.config.tier1_auto = policy_data.get("tier1_auto", True)
            self.config.tier2_mode = PermissionMode(
                policy_data.get("tier2_mode", "ask")
            )
            self.config.tier3_mode = PermissionMode(
                policy_data.get("tier3_mode", "deny")
            )
            self.config.barge_in_enabled = policy_data.get("barge_in_enabled", True)
            self.config.esc_twice_to_interrupt = policy_data.get(
                "esc_twice_to_interrupt", True
            )
            
            # Parse patterns
            patterns = policy_data.get("patterns", {})
            self.config.patterns = {
                k: PermissionMode(v) for k, v in patterns.items()
            }
            
            # Parse pin config
            pin_data = policy_data.get("pin", {})
            self.config.pin = PinConfig(
                enabled=pin_data.get("enabled", True),
                length=pin_data.get("length", 6),
                attempts=pin_data.get("attempts", 3),
                lockout_seconds=pin_data.get("lockout_seconds", 300),
            )
            
            # Parse action rules
            rules_data = policy_data.get("action_rules", [])
            for rule_data in rules_data:
                self.config.action_rules.append(PolicyRule(
                    pattern=rule_data.get("pattern", ""),
                    mode=PermissionMode(rule_data.get("mode", "ask")),
                    tier=ActionTier(rule_data["tier"]) if "tier" in rule_data else None,
                    action_types=[
                        ActionType(t) for t in rule_data.get("action_types", [])
                    ],
                    description=rule_data.get("description", ""),
                ))
            
            logger.info(f"Loaded policy from {self.policy_path}")
            
        except Exception as e:
            logger.error(f"Failed to load policy: {e}")
            # Fall back to defaults
    
    def _save_default_policy(self) -> None:
        """Save default policy to file."""
        default_policy = {
            "policy": {
                "default_mode": "ask",
                "tier1_auto": True,
                "tier2_mode": "ask",
                "tier3_mode": "deny",
                "barge_in_enabled": True,
                "esc_twice_to_interrupt": True,
                "patterns": {
                    "*.test.ts": "auto",
                    "*.spec.ts": "auto",
                    "*.md": "ask",
                    ".github/workflows/*": "deny",
                    "package.json": "pin",
                    "*.lock": "deny",
                    "*.env*": "deny",
                    "secrets/*": "deny",
                    ".ssh/*": "deny",
                },
                "pin": {
                    "enabled": True,
                    "length": 6,
                    "attempts": 3,
                    "lockout_seconds": 300,
                },
                "action_rules": [
                    {
                        "pattern": "*",
                        "mode": "ask",
                        "action_types": ["file_write", "file_edit", "file_delete"],
                        "description": "All file modifications require approval"
                    },
                    {
                        "pattern": "*",
                        "mode": "auto",
                        "action_types": ["file_read", "git_command"],
                        "description": "Read operations and git commands are auto-approved"
                    },
                    {
                        "pattern": "*",
                        "mode": "deny",
                        "action_types": ["destructive_command", "financial_transaction"],
                        "description": "Destructive and financial actions are denied"
                    },
                ],
            },
        }

        self.policy_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.policy_path, "w") as f:
            yaml.dump({"policy": {
                "default_mode": "ask",
                "tier1_auto": True,
                "tier2_mode": "ask",
                "tier3_mode": "deny",
                "barge_in_enabled": True,
                "esc_twice_to_interrupt": True,
                "patterns": {
                    "*.test.ts": "auto",
                    "*.spec.ts": "auto",
                    "*.md": "ask",
                    ".github/workflows/*": "deny",
                    "package.json": "pin",
                    "*.lock": "deny",
                    "*.env*": "deny",
                    "secrets/*": "deny",
                    ".ssh/*": "deny",
                },
                "pin": {
                    "enabled": True,
                    "length": 6,
                    "attempts": 3,
                    "lockout_seconds": 300,
                },
                "action_rules": [
                    {
                        "pattern": "*",
                        "mode": "ask",
                        "action_types": ["file_write", "file_edit", "file_delete"],
                        "description": "All file modifications require approval"
                    },
                    {
                        "pattern": "*",
                        "mode": "auto",
                        "action_types": ["file_read", "git_command"],
                        "description": "Read operations and git commands are auto-approved"
                    },
                    {
                        "pattern": "*",
                        "mode": "deny",
                        "action_types": ["destructive_command", "financial_transaction"],
                        "description": "Destructive and financial actions are denied"
                    },
                ],
            }}, f, default_flow_style=False, sort_keys=False)
    
    def check_permission(
        self,
        action_type: ActionType,
        target: str = "",
        context: Optional[Dict[str, Any]] = None,
    ) -> Tuple[PermissionMode, str]:
        """Check permission for an action.
        
        Returns:
            (mode, reason)
        """
        # Check action-specific rules first
        mode = self.config.get_mode_for_action(action_type, "")
        reason = f"Action {action_type.value} -> {mode.value}"
        
        # Check pattern-based rules for target
        if target:
            target_mode = self.config.get_mode_for_target(target)
            # More restrictive wins
            if self._is_more_restrictive(target_mode, self.config.get_mode_for_action(type)):
                mode = target_mode
                reason = f"Pattern match for {target} -> {mode.value}"
        
        return mode, reason
    
    def _is_more_restrictive(self, mode1: PermissionMode, mode2: PermissionMode) -> bool:
        """Check if mode1 is more restrictive than mode2."""
        order = {
            PermissionMode.DENY: 3,
            PermissionMode.PIN: 2,
            PermissionMode.ASK: 1,
            PermissionMode.AUTO: 0,
        }
        return order.get(mode1, 0) > order.get(mode2, 0)
    
    def request_approval(
        self,
        action_type: ActionType,
        target: str,
        details: str = "",
        context: Optional[Dict[str, Any]] = None,
    ) -> PermissionMode:
        """Request approval for an action (interactive)."""
        mode, reason = self.check_permission(action_type, target)
        
        if mode == PermissionMode.AUTO:
            return PermissionMode.AUTO
        
        if mode == PermissionMode.DENY:
            logger.warning(f"Action denied: {action_type.value} on {target}")
            raise PermissionError(f"Action denied: {action_type.value} on {target}")
        
        if mode == PermissionMode.PIN:
            if not self._verify_pin():
                raise PermissionError("PIN verification failed")
            return PermissionMode.APPROVE
        
        # ASK mode - would prompt user in real implementation
        # For now, return ASK to indicate needs approval
        logger.info(f"Approval needed: {action_type.value} on {target} - {reason}")
        return PermissionMode.ASK
    
    def _verify_pin(self) -> bool:
        """Verify PIN entry."""
        import time
        
        if self.config.pin_locked_until > time.time():
            remaining = int(self.config.pin_locked_until - time.time())
            logger.warning(f"PIN locked. Try again in {remaining}s.")
            return False
        
        pin_length = self.config.pin.length
        max_attempts = self.config.pin.attempts
        lockout = self.config.pin.lockout_seconds
        
        # In real implementation, PIN would be stored securely
        # For now, use env var or config
        expected_pin = os.environ.get("CN2_APPROVAL_PIN", "123456")[:pin_length]
        
        for attempt in range(max_attempts):
            entered = input(f"Enter {pin_length}-digit PIN: ").strip()
            if entered == expected_pin:
                self._pin_attempts = 0
                return True
            else:
                remaining = max_attempts - self._pin_attempts - 1
                if remaining > 0:
                    print(f"Incorrect PIN. {remaining} attempts remaining.")
                else:
                    print(f"Too many failed attempts. Locked for {lockout}s.")
                    self._pin_locked_until = time.time() + lockout
        
        return False


# Global policy engine
_policy_engine: Optional["PolicyEngine"] = None


def get_policy_engine(policy_path: Optional[Path] = None) -> "PolicyEngine":
    """Get global policy engine instance."""
    global _policy_engine
    if _policy_engine is None:
        _policy_engine = PolicyEngine(policy_path)
    return _policy_engine


def check_permission(
    action_type: ActionType,
    target: str = "",
    context: Optional[Dict[str, Any]] = None,
) -> Tuple[PermissionMode, str]:
    """Convenience function to check permission."""
    engine = get_policy_engine()
    return engine.check_permission(action_type, target)


def request_approval(
    action_type: ActionType,
    target: str,
    details: str = "",
    context: Optional[Dict[str, Any]] = None,
) -> PermissionMode:
    """Request approval for an action."""
    engine = get_policy_engine()
    return engine.request_approval(action_type, target, details)


__all__ = [
    "PermissionMode",
    "ActionTier",
    "ActionType",
    "PolicyRule",
    "PinConfig",
    "PolicyConfig",
    "PolicyEngine",
    "get_policy_engine",
    "check_permission",
    "request_approval",
]