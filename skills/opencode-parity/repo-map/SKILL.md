# Repo Map Skill

**Name:** Repo Map  
**Description:** Builds and maintains a symbol index for fast codebase navigation and context injection.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** code-navigation  
**Tags:** [symbol-index, repo-map, code-navigation, tree-sitter]

## When to Use

- Building a searchable symbol index for a codebase
- Enabling `@file`, `@folder`, `@git` mention autocomplete in the composer
- Providing context-aware code navigation for CN2

## Prerequisites

- Python 3.11+
- `tree-sitter` and language grammars (auto-installed via skill)
- SQLite (built-in)

## How to Run

```bash
# Build initial index
cn2 repo-map build

# Show index statistics
cn2 repo-map stats

# Query symbols
cn2 repo-map query "function_name"

# Watch for changes (incremental updates)
cn2 repo-map watch
```

## Procedure

### 1. Index Building

The skill uses `tree-sitter` to parse source files and extract symbols (functions, classes, methods, imports, exports). It stores them in an SQLite database at `~/.cn2/repo_map/<repo_hash>.db`.

Supported languages: Python, TypeScript/JavaScript, Rust, Go, C/C++, Java, and more.

### 2. Mention Resolution

When CN2 sees `@file:path`, `@folder:path`, or `@git:ref` in a message, this skill resolves them:

- `@file:path` → injects file content (capped at 50KB)
- `@folder:path` → injects directory tree + key files (README, package.json, etc.)
- `@git:ref` → injects git diff/log for commit/branch/PR

### 3. Incremental Updates

File system watcher detects changes and updates only affected symbols. Debounced to avoid thrashing.

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 repo-map build` | Build full index |
| `cn2 repo-map stats` | Show coverage stats |
| `cn2 repo-map query <term>` | Search symbols |
| `cn2 repo-map watch` | Watch for changes |

## Verification

1. Run `cn2 repo-map build` in a test repository
2. Verify `cn2 repo-map stats` shows symbols indexed
3. Test `@file:path` mention in composer injects content
4. Test `@folder:path` injects directory tree
5. Test `@git:main` injects git log

## Pitfalls

- Large repos (>100K files) may take several minutes to index initially
- Binary files are skipped automatically
- Git submodules are indexed separately
- Index is per-repository (hash-based), not global

## References

- [tree-sitter documentation](https://tree-sitter.github.io/tree-sitter/)
- [OpenCode repo-map implementation](https://github.com/sst/opencode/blob/main/packages/opencode/src/repo-map.ts)