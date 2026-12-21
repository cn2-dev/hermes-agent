# LSP Diagnostics Skill

**Name:** LSP Diagnostics  
**Description:** Real-time Language Server Protocol diagnostics feed with error/warning counts and inline annotations.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** code-analysis  
**Tags:** [lsp, diagnostics, errors, warnings, language-server, real-time]

## When to Use

- Real-time error/warning count in status bar (per file + project total)
- Click to open diagnostic panel with inline annotations
- Integration with Python (pyright), TypeScript (tsserver), Rust (rust-analyzer), Go (gopls), etc.
- Auto-refresh on file save/change

## Prerequisites

- Language servers installed (pyright, tsserver, rust-analyzer, gopls, etc.)
- Python 3.11+
- `python-lsp-jsonrpc` or similar LSP client library

## How to Run

```bash
# Start diagnostics for current project
cn2 lsp-diagnostics start

# Show current diagnostics
cn2 lsp-diagnostics show

# Show diagnostics for specific file
cn2 lsp-diagnostics show --file path/to/file.py

# Watch for changes (continuous)
cn2 lsp-diagnostics watch
```

## Procedure

### 1. LSP Client Management

The skill manages LSP client connections:
- One client per language/project root
- Automatic startup/shutdown based on file types in workspace
- Connection pooling for performance

### 2. Diagnostics Collection

On file save/change:
1. Notify LSP server of file change (`textDocument/didChange`)
2. Request diagnostics (`textDocument/diagnostic` or wait for push)
3. Parse and normalize diagnostics across languages
4. Update local cache and notify UI

### 3. UI Integration

- Status bar shows total error/warning count
- Click status bar → opens diagnostic panel
- Panel shows per-file list with inline annotations
- Click diagnostic → jumps to file:line in editor

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 lsp-diagnostics start` | Start LSP servers for project |
| `cn2 lsp-diagnostics show` | Show all diagnostics |
| `cn2 lsp-diagnostics show --file <path>` | Show file diagnostics |
| `cn2 lsp-diagnostics watch` | Continuous monitoring |
| `cn2 lsp-diagnostics stop` | Stop all LSP servers |

## Verification

1. Run `cn2 lsp-diagnostics start` in a Python project
2. Introduce a syntax error in a .py file
3. Verify status bar shows error count
4. Click status bar → verify diagnostic panel opens
5. Fix error → verify count updates in real-time

## Pitfalls

- LSP servers can be memory-intensive (one per language)
- Large projects: initial indexing takes time
- Some LSPs don't support push diagnostics (polling needed)
- Virtual environments: must detect correct python path

## References

- [LSP Specification](https://microsoft.github.io/language-server-protocol/)
- [pyright](https://github.com/microsoft/pyright)
- [typescript-language-server](https://github.com/typescript-language-server/typescript-language-server)
- [OpenCode LSP integration](https://github.com/sst/opencode/blob/main/packages/opencode/src/lsp.ts)