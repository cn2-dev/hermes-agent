# Cline Plugins System

**Name:** Cline Plugins  
**Description:** Cline/MCP-compatible plugin system with custom modes, workspace rules, and visual plugin hub.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** plugin-system  
**Tags:** [cline, mcp, plugins, modes, workspace-rules, plugin-hub]

## When to Use

- Loading Cline/MCP-compatible plugins
- Custom agent modes: `Plan`, `Act/Build`, `Architect`, `Review`
- Workspace instruction files: `.cn2rules`, `.clinerules`
- Visual MCP & Plugin Hub in Desktop app

## Prerequisites

- CN2 desktop app (`apps/desktop`)
- MCP client (`tools/connectors/mcp/`)
- Python 3.11+

## How to Run

```bash
# List available plugins
cn2 cline-plugins list

# Install a plugin
cn2 cline-plugins install <plugin-name>

# Configure plugin
cn2 cline-plugins config <plugin-name>

# Test plugin
cn2 cline-plugins test <plugin-name>

# Toggle plugin
cn2 cline-plugins toggle <plugin-name>
```

## Procedure

### 1. Plugin System Architecture

The Cline plugin system integrates with CN2's existing MCP client and tool registry:

- **Plugin Discovery**: Scans `~/.cn2/plugins/` and official registry
- **Plugin Manifest**: `plugin.json` with metadata, capabilities, config schema
- **MCP Integration**: Plugins can provide MCP servers, tools, resources
- **Mode Support**: Each plugin declares supported modes (`plan`, `act`, `architect`, `review`)

### 2. Workspace Rules Files

Automatic loading when opening project folder:

| File | Purpose |
|------|---------|
| `.cn2rules` | CN2-specific workspace instructions (priority) |
| `.clinerules` | Cline-compatible workspace instructions |
| `.cn2/rules/` | Directory of rule files (auto-merged) |

Rules are injected as system context at session start.

### 3. Custom Modes

| Mode | Description | Behavior |
|------|-------------|----------|
| `Plan` | Analysis & planning only | No file edits, presents structured plan with diffs |
| `Act/Build` | Execution mode | Executes approved plans with full verification loop |
| `Architect` | High-level design | System architecture, API design, data models |
| `Review` | Code review | Analyzes changes, suggests improvements, verifies |

Mode switching updates available toolsets and system prompt.

### 4. MCP & Plugin Hub Drawer (Desktop)

Visual interface in `apps/desktop` with tabs:
- **Discover**: Browse plugin registry, search, filter by category
- **Installed**: Manage installed plugins, toggle on/off
- **Configure**: Plugin settings, credentials, permissions
- **Test**: One-click test with live output

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 cline-plugins list` | List all available plugins |
| `cn2 cline-plugins install <name>` | Install plugin |
| `cn2 cline-plugins config <name>` | Configure plugin |
| `cn2 cline-plugins test <name>` | Test plugin |
| `cn2 cline-plugins toggle <name>` | Enable/disable plugin |
| `cn2 cline-plugins modes` | List available modes |

## Verification

1. Install a test plugin → verify it appears in "Installed"
2. Toggle plugin off → verify tools removed from agent
3. Switch to `Plan` mode → verify no edit tools available
4. Switch to `Act` mode → verify full toolset with verification loop
5. Add `.cn2rules` to project → verify loaded at session start
6. Open Desktop Plugin Hub → verify all 4 tabs work

## Pitfalls

- Plugin conflicts: same tool names from different plugins
- MCP server lifecycle: must start/stop with plugin toggle
- Workspace rules: only loaded at session start, not mid-conversation
- Mode switching: deferred to next turn (prompt caching invariant)

## References

- [Cline plugin specification](https://github.com/cline/cline/blob/main/docs/plugins.md)
- [MCP specification](https://modelcontextprotocol.io/)
- [CN2 plugin architecture](tools/connectors/mcp/)