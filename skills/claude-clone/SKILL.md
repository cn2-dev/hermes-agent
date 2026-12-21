# Claude Code Clone

**Name:** Claude Code Clone  
**Description:** Original Claude-like coding assistant with computer use and artifacts.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** coding-assistant  
**Tags:** [claude, computer-use, artifacts, code-editing]

## When to Use

- Need a Claude Code-like interface for terminal-based coding
- Want computer use capabilities (screen interaction, clicking, typing)
- Need artifact support (HTML/React previews, code artifacts)
- Want MCP (Model Context Protocol) integration

## Prerequisites

- Python 3.11+
- Terminal/CLI environment
- Optional: `pyautogui` for computer use

## How to Run

```bash
# Start Claude Code Clone session
cn2 claude-clone start

# Use computer use
cn2 claude-clone computer-use click 100 200
cn2 claude-clone computer-use type "hello world"
cn2 claude-clone computer-use screenshot

# Create artifact
cn2 claude-clone artifact create --type react --name "MyApp"

# Use MCP
cn2 claude-clone mcp list
cn2 claude-clone mcp invoke <server> <tool>
```

## Procedure

### 1. Computer Use (Claude-like)

```python
from claude_clone import ComputerUse

computer = ComputerUse()

# Screenshot
screenshot = computer.screenshot()

# Click at coordinates
computer.click(x=100, y=200)

# Type text
computer.type_text("hello world")

# Press keys
computer.press_key("enter")
computer.press_key("ctrl+s")

# Scroll
computer.scroll(direction="down", amount=3)
```

### 2. Artifacts (Claude-like)

```python
from claude_clone import ArtifactManager

artifacts = ArtifactManager()

# Create HTML artifact
artifact = artifacts.create(
    type="html",
    name="dashboard",
    content="<div>Hello</div>"
)

# Create React artifact
artifact = artifacts.create(
    type="react",
    name="component",
    content="export default function Component() { ... }"
)

# View artifact
artifacts.view(artifact.id)

# Export artifact
artifacts.export(artifact.id, format="html")
```

### 3. MCP Integration (Claude-like)

```python
from claude_clone import MCPClient

mcp = MCPClient()

# List available MCP servers
servers = mcp.list_servers()

# Invoke tool on MCP server
result = mcp.invoke(
    server="filesystem",
    tool="read_file",
    params={"path": "/path/to/file"}
)

# List available tools on a server
tools = mcp.list_tools("filesystem")
```

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 claude-clone start` | Start session |
| `cn2 claude-clone computer-use` | Computer use commands |
| `cn2 claude-clone artifact` | Artifact management |
| `cn2 claude-clone mcp` | MCP integration |

## Verification

1. `cn2 claude-clone start` → starts interactive session
2. `cn2 claude-clone computer-use screenshot` → captures screen
3. `cn2 claude-clone artifact create --type react` → creates artifact
4. `cn2 claude-clone mcp list` → lists MCP servers

## Pitfalls

- Computer use requires screen permissions on macOS
- Artifacts require a browser to view
- MCP requires MCP servers to be installed
- This is an ORIGINAL implementation, not a copy of Claude

## References

- [Anthropic Computer Use](https://docs.anthropic.com/en/docs/build-with-claude/computer-use)
- [Claude Artifacts](https://docs.anthropic.com/en/docs/build-with-claude/artifacts)
- [MCP Specification](https://modelcontextprotocol.io/)