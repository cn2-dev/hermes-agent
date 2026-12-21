#!/usr/bin/env python3
"""Cline Plugins - Cline/MCP-compatible plugin system for CN2."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Any, Dict, List, Optional
from enum import Enum


class PluginStatus(Enum):
    INSTALLED = "installed"
    ENABLED = "enabled"
    DISABLED = "disabled"
    ERROR = "error"


class AgentMode(Enum):
    PLAN = "plan"
    ACT = "act"
    ARCHITECT = "architect"
    REVIEW = "review"


@dataclass
class PluginManifest:
    """Plugin manifest (plugin.json)."""
    name: str
    version: str
    description: str
    author: str
    license: str = "MIT"
    homepage: Optional[str] = None
    repository: Optional[str] = None
    # Plugin capabilities
    provides_mcp_servers: List[str] = field(default_factory=list)
    provides_tools: List[str] = field(default_factory=list)
    provides_resources: List[str] = field(default_factory=list)
    supported_modes: List[str] = field(default_factory=list)
    # Configuration
    config_schema: Dict[str, Any] = field(default_factory=dict)
    default_config: Dict[str, Any] = field(default_factory=dict)
    # Dependencies
    dependencies: List[str] = field(default_factory=list)
    min_cn2_version: str = "1.0.0"
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PluginManifest":
        return cls(**{k: v for k, v in data.items() if k in cls.__annotations__})


@dataclass
class InstalledPlugin:
    """Installed plugin record."""
    manifest: PluginManifest
    install_path: Path
    status: PluginStatus = PluginStatus.INSTALLED
    config: Dict[str, Any] = field(default_factory=dict)
    enabled_modes: List[str] = field(default_factory=list)
    error: Optional[str] = None


class ClinePluginManager:
    """Manages Cline-compatible plugins for CN2."""
    
    # Official plugin registry (can be extended)
    REGISTRY_URL = "https://registry.cn2.is-a.dev/plugins"
    
    # Built-in plugin categories
    CATEGORIES = [
        "code-generation", "code-analysis", "testing", "documentation",
        "deployment", "monitoring", "security", "database",
        "ai-ml", "devops", "ui", "api", "database", "other"
    ]
    
    def __init__(self, cn2_home: Path):
        self.cn2_home = cn2_home
        self.plugins_dir = cn2_home / "plugins"
        self.plugins_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = cn2_home / "plugins" / "registry.json"
        self._load_registry()
    
    def _load_registry(self):
        """Load plugin registry."""
        if self.registry_file.exists():
            try:
                with open(self.registry_file) as f:
                    self.registry = json.load(f)
            except Exception:
                self.registry = {"plugins": {}}
        else:
            self.registry = {"plugins": {}}
    
    def _save_registry(self):
        """Save plugin registry."""
        with open(self.registry_file, "w") as f:
            json.dump(self.registry, f, indent=2)
    
    def list_plugins(self, show_all: bool = False) -> List[Dict[str, Any]]:
        """List all installed plugins."""
        plugins = []
        for plugin_dir in self.plugins_dir.iterdir():
            if not plugin_dir.is_dir() or plugin_dir.name == "__pycache__":
                continue
            
            manifest_file = plugin_dir / "plugin.json"
            if not manifest_file.exists():
                continue
            
            try:
                with open(manifest_file) as f:
                    manifest_data = json.load(f)
                manifest = PluginManifest.from_dict(manifest_data)
                
                # Check for config
                config_file = plugin_dir / "config.json"
                config = {}
                if config_file.exists():
                    with open(config_file) as f:
                        config = json.load(f)
                
                status = PluginStatus.INSTALLED
                if config.get("enabled", True):
                    status = PluginStatus.ENABLED
                else:
                    status = PluginStatus.DISABLED
                
                plugins.append({
                    "name": manifest.name,
                    "version": manifest.version,
                    "description": manifest.description,
                    "author": manifest.author,
                    "category": manifest_data.get("category", "other"),
                    "status": status.value,
                    "path": str(plugin_dir),
                    "provides_mcp_servers": manifest.provides_mcp_servers,
                    "provides_tools": manifest.provides_tools,
                    "supported_modes": manifest.supported_modes,
                    "config": config,
                })
            except Exception as e:
                plugins.append({
                    "name": plugin_dir.name,
                    "error": str(e),
                    "status": PluginStatus.ERROR.value,
                })
        
        return plugins
    
    def install_plugin(self, source: str, name: Optional[str] = None) -> bool:
        """Install a plugin from various sources."""
        # Source can be: local path, git URL, registry name, or zip file
        try:
            if source.startswith("http://") or source.startswith("https://"):
                if source.endswith(".git"):
                    return self._install_from_git(source, name)
                elif source.endswith(".zip"):
                    return self._install_from_zip(source, name)
                else:
                    # Assume registry name
                    return self._install_from_registry(source)
            elif os.path.exists(source):
                return self._install_from_local(source, name)
            else:
                # Try registry
                return self._install_from_registry(source)
        except Exception as e:
            print(f"Install failed: {e}")
            return False
    
    def _install_from_local(self, path: str, name: Optional[str] = None) -> bool:
        """Install from local directory."""
        src = Path(source).resolve()
        if not src.exists():
            print(f"Source not found: {src}")
            return False
        
        # Read manifest to get name
        manifest_file = src / "plugin.json"
        if not manifest_file.exists():
            print(f"No plugin.json in {src}")
            return False
        
        with open(manifest_file) as f:
            manifest_data = json.load(f)
        manifest = PluginManifest.from_dict(manifest_data)
        
        plugin_name = name or manifest.name
        dest = self.plugins_dir / plugin_name
        
        if dest.exists():
            print(f"Plugin already exists: {plugin_name}")
            return False
        
        # Copy plugin
        shutil.copytree(src, dest)
        
        # Register
        self.registry["plugins"][plugin_name] = {
            "name": plugin_name,
            "version": manifest.version,
            "source": "local",
            "installed_at": int(os.path.getmtime(dest)),
        }
        self._save_registry()
        
        print(f"Installed plugin: {plugin_name} v{manifest.version}")
        return True
    
    def _install_from_git(self, url: str, name: Optional[str] = None) -> bool:
        """Install from git repository."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            repo_dir = tmpdir / "repo"
            
            result = subprocess.run(
                ["git", "clone", "--depth", "1", url, str(repo_dir)],
                capture_output=True, text=True, timeout=60
            )
            if result.returncode != 0:
                print(f"Git clone failed: {result.stderr}")
                return False
            
            return self._install_from_local(str(repo_dir), name)
    
    def _install_from_zip(self, url: str, name: Optional[str] = None) -> bool:
        """Install from zip file."""
        import urllib.request
        import zipfile
        
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)
            zip_path = tmpdir / "plugin.zip"
            
            try:
                urllib.request.urlretrieve(url, zip_path)
            except Exception as e:
                print(f"Download failed: {e}")
                return False
            
            extract_dir = tmpdir / "extracted"
            extract_dir.mkdir()
            
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(extract_dir)
            
            # Find plugin directory (might be nested)
            plugin_dirs = list(extract_dir.rglob("plugin.json"))
            if not plugin_dirs:
                print("No plugin.json found in zip")
                return False
            
            src = plugin_dirs[0].parent
            return self._install_from_local(str(src), name)
    
    def _install_from_registry(self, name: str) -> bool:
        """Install from official registry."""
        if name not in self.registry.get("plugins", {}):
            print(f"Plugin not found in registry: {name}")
            print("Run 'cn2 cline-plugins list --registry' to see available plugins")
            return False
        
        plugin_info = self.registry["plugins"][name]
        # In real implementation, download from registry URL
        print(f"Registry install not yet implemented for: {name}")
        return False
    
    def uninstall_plugin(self, name: str, force: bool = False) -> bool:
        """Uninstall a plugin."""
        plugin_dir = self.plugins_dir / name
        if not plugin_dir.exists():
            print(f"Plugin not found: {name}")
            return False
        
        # Check if enabled
        config_file = plugin_dir / "config.json"
        if config_file.exists():
            with open(config_file) as f:
                config = json.load(f)
            if config.get("enabled", True) and not force:
                print(f"Plugin is enabled. Use --force or disable first.")
                return False
        
        shutil.rmtree(plugin_dir)
        
        if name in self.registry.get("plugins", {}):
            del self.registry["plugins"][name]
            self._save_registry()
        
        print(f"Uninstalled plugin: {name}")
        return True
    
    def toggle_plugin(self, name: str, enable: Optional[bool] = None) -> bool:
        """Enable or disable a plugin."""
        plugin_dir = self.plugins_dir / name
        config_file = plugin_dir / "config.json"
        
        if not plugin_dir.exists():
            print(f"Plugin not found: {name}")
            return False
        
        config = {}
        if config_file.exists():
            with open(config_file) as f:
                config = json.load(f)
        
        current = config.get("enabled", True)
        new_state = enable if enable is not None else not current
        config["enabled"] = new_state
        
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)
        
        action = "enabled" if new_state else "disabled"
        print(f"Plugin {name} {action}")
        return True
    
    def configure_plugin(self, name: str, config_updates: Dict[str, Any]) -> bool:
        """Update plugin configuration."""
        plugin_dir = self.plugins_dir / name
        config_file = plugin_dir / "config.json"
        
        if not plugin_dir.exists():
            print(f"Plugin not found: {name}")
            return False
        
        config = {}
        if config_file.exists():
            with open(config_file) as f:
                config = json.load(f)
        
        config.update(config_updates)
        
        with open(config_file, "w") as f:
            json.dump(config, f, indent=2)
        
        print(f"Updated config for {name}")
        return True
    
    def test_plugin(self, name: str) -> bool:
        """Test a plugin by running its test suite or health check."""
        plugin_dir = self.plugins_dir / name
        if not plugin_dir.exists():
            print(f"Plugin not found: {name}")
            return False
        
        manifest_file = plugin_dir / "plugin.json"
        if not manifest_file.exists():
            print(f"No plugin.json in {name}")
            return False
        
        with open(manifest_file) as f:
            manifest_data = json.load(f)
        
        manifest = PluginManifest.from_dict(manifest_data)
        
        # Run test command if specified
        test_cmd = manifest_data.get("test_command")
        if test_cmd:
            print(f"Running test: {test_cmd}")
            result = subprocess.run(
                test_cmd, shell=True, cwd=str(plugin_dir),
                capture_output=True, text=True, timeout=60
            )
            if result.returncode == 0:
                print("Test passed")
                return True
            else:
                print(f"Test failed: {result.stderr}")
                return False
        
        # Try to load MCP servers
        if manifest.provides_mcp_servers:
            print(f"Plugin provides MCP servers: {manifest.provides_mcp_servers}")
            # In real implementation, would start MCP servers and test
            print("MCP server test not yet implemented")
            return True
        
        print("No test defined for this plugin")
        return True
    
    def get_modes(self) -> List[Dict[str, Any]]:
        """Get available agent modes."""
        modes = []
        for mode in AgentMode:
            mode_plugins = []
            for plugin in self.list_plugins():
                if mode.value in plugin.get("supported_modes", []):
                    mode_plugins.append(plugin["name"])
            
            modes.append({
                "name": mode.value,
                "description": self._get_mode_description(mode),
                "plugins": mode_plugins,
            })
        return modes
    
    def _get_mode_description(self, mode: AgentMode) -> str:
        descriptions = {
            AgentMode.PLAN: "Analysis & planning only - presents structured plan with diffs, no edits",
            AgentMode.ACT: "Execution mode - executes approved plans with full verification loop",
            AgentMode.ARCHITECT: "High-level design - system architecture, API design, data models",
            AgentMode.REVIEW: "Code review - analyzes changes, suggests improvements, verifies",
        }
        return descriptions.get(mode, "")
    
    def load_workspace_rules(self, workspace: Path) -> Dict[str, str]:
        """Load workspace rules from .cn2rules, .clinerules, .cn2/rules/."""
        rules = {}
        
        # .cn2rules (highest priority)
        cn2rules = workspace / ".cn2rules"
        if cn2rules.exists():
            rules[".cn2rules"] = cn2rules.read_text(encoding="utf-8")
        
        # .clinerules
        clinerules = workspace / ".clinerules"
        if clinerules.exists():
            rules[".clinerules"] = clinerules.read_text(encoding="utf-8")
        
        # .cn2/rules/ directory
        cn2_rules_dir = workspace / ".cn2" / "rules"
        if cn2_rules_dir.exists() and cn2_rules_dir.is_dir():
            for rule_file in sorted(cn2_rules_dir.glob("*.md")):
                rules[f".cn2/rules/{rule_file.name}"] = rule_file.read_text(encoding="utf-8")
        
        return rules
    
    def get_plugins_for_mode(self, mode: AgentMode) -> List[str]:
        """Get list of plugins that support a mode."""
        plugins = []
        for plugin in self.list_plugins():
            if mode.value in plugin.get("supported_modes", []):
                plugins.append(plugin["name"])
        return plugins


def main():
    parser = argparse.ArgumentParser(description="CN2 Cline Plugins Manager")
    parser.add_argument("--cn2-home", type=Path, help="CN2 home directory")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # List command
    list_parser = subparsers.add_parser("list", help="List installed plugins")
    list_parser.add_argument("--all", action="store_true", help="Show all plugins including errors")
    list_parser.add_argument("--registry", action="store_true", help="List registry plugins")
    
    # Install command
    install_parser = subparsers.add_parser("install", help="Install plugin")
    install_parser.add_argument("source", help="Plugin source (path, git URL, registry name)")
    install_parser.add_argument("--name", help="Custom plugin name")
    
    # Uninstall command
    uninstall_parser = subparsers.add_parser("uninstall", help="Uninstall plugin")
    uninstall_parser.add_argument("name", help="Plugin name")
    uninstall_parser.add_argument("--force", action="store_true", help="Force uninstall enabled plugin")
    
    # Toggle command
    toggle_parser = subparsers.add_parser("toggle", help="Enable/disable plugin")
    toggle_parser.add_argument("name", help="Plugin name")
    toggle_parser.add_argument("--enable", action="store_true", help="Enable plugin")
    toggle_parser.add_argument("--disable", action="store_true", help="Disable plugin")
    
    # Config command
    config_parser = subparsers.add_parser("config", help="Configure plugin")
    config_parser.add_argument("name", help="Plugin name")
    config_parser.add_argument("--set", nargs=2, metavar=("KEY", "VALUE"), action="append", help="Set config value")
    config_parser.add_argument("--get", help="Get config value")
    config_parser.add_argument("--reset", action="store_true", help="Reset to defaults")
    
    # Test command
    test_parser = subparsers.add_parser("test", help="Test plugin")
    test_parser.add_argument("name", help="Plugin name")
    
    # Modes command
    modes_parser = subparsers.add_parser("modes", help="List available modes")
    
    # Workspace rules command
    rules_parser = subparsers.add_parser("rules", help="Show workspace rules")
    rules_parser.add_argument("--workspace", type=Path, default=Path.cwd(), help="Workspace path")
    
    args = parser.parse_args()
    
    cn2_home = args.cn2_home or Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
    manager = ClinePluginManager(cn2_home)
    
    if args.command == "list":
        if args.registry:
            print("Registry listing not yet implemented")
        else:
            plugins = manager.list_plugins(show_all=args.all)
            if not plugins:
                print("No plugins installed")
                return
            
            print(f"{'NAME':<30} {'VERSION':<10} {'STATUS':<10} {'MODES':<20} {'DESCRIPTION'}")
            print("-" * 100)
            for p in plugins:
                modes = ", ".join(p.get("supported_modes", []))
                desc = p.get("description", "")[:50]
                status = p.get("status", "unknown")
                print(f"{p['name']:<30} {p.get('version', ''):<10} {status:<10} {modes:<20} {desc}")
    
    elif args.command == "install":
        success = manager.install_plugin(args.source, args.name)
        sys.exit(0 if success else 1)
    
    elif args.command == "uninstall":
        success = manager.uninstall_plugin(args.name, force=args.force)
        sys.exit(0 if success else 1)
    
    elif args.command == "toggle":
        enable = None
        if args.enable:
            enable = True
        elif args.disable:
            enable = False
        success = manager.toggle_plugin(args.name, enable)
        sys.exit(0 if success else 1)
    
    elif args.command == "config":
        if args.get:
            # Get config value - not implemented
            print("Get config not yet implemented")
        elif args.reset:
            # Reset config - not implemented
            print("Reset config not yet implemented")
        elif args.set:
            updates = {k: v for k, v in args.set}
            success = manager.configure_plugin(args.name, updates)
            sys.exit(0 if success else 1)
        else:
            print("Use --set, --get, or --reset")
    
    elif args.command == "test":
        success = manager.test_plugin(args.name)
        sys.exit(0 if success else 1)
    
    elif args.command == "modes":
        modes = manager.get_modes()
        for mode in modes:
            plugins = ", ".join(mode["plugins"]) if mode["plugins"] else "none"
            print(f"\n{mode['name'].upper()} MODE")
            print(f"  {mode['description']}")
            print(f"  Plugins: {plugins}")
    
    elif args.command == "rules":
        rules = manager.load_workspace_rules(args.workspace)
        if not rules:
            print("No workspace rules found")
        else:
            for name, content in rules.items():
                print(f"\n=== {name} ===")
                print(content[:500] + ("..." if len(content) > 500 else ""))


if __name__ == "__main__":
    main()