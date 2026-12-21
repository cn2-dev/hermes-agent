# Checkpoint Tool Skill

**Name:** Checkpoint  
**Description:** Per-turn git checkpoints with automatic snapshots and one-click rollback.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** version-control  
**Tags:** [git, checkpoint, rollback, version-control, undo]

## When to Use

- Automatic lightweight git snapshot before any mutating turn
- `/checkpoint list` — shows turn ID, message preview, files changed
- `/checkpoint restore <turn-id>` — one-click revert to clean state
- `/undo` — reverts last turn (alias for restore previous)

## Prerequisites

- Git repository
- Python 3.11+
- CN2 session persistence

## How to Run

Checkpoints are created automatically before any turn that uses write tools (patch, write_file, terminal with writes). Manual commands:

```bash
# List checkpoints
cn2 checkpoint list

# Restore to a specific turn
cn2 checkpoint restore <turn-id>

# Undo last turn
cn2 undo

# Show checkpoint details
cn2 checkpoint show <turn-id>

# Clean old checkpoints
cn2 checkpoint prune --keep 50
```

## Procedure

### 1. Automatic Checkpoint Creation

Before each turn that may mutate files:
1. CN2 detects write tools in the planned tool calls
2. Creates a git commit with message: `cn2:turn:<turn_id>:<first_50_chars_of_user_message>`
3. Stores checkpoint metadata in `.cn2/checkpoints/<turn_id>.json`
4. Links checkpoint to session turn in persistence layer

### 2. Checkpoint Storage

Checkpoints stored in `.cn2/checkpoints/`:
- Git commits on a dedicated `cn2/checkpoints` branch (or worktrees)
- Metadata JSON with turn info, files changed, diff summary
- Automatic cleanup: keep last N checkpoints (configurable)

### 3. Restoration

`/checkpoint restore <turn-id>`:
1. Validates checkpoint exists
2. Shows preview of changes to be reverted
3. On confirmation: `git restore --source=<checkpoint_commit> -- .`
4. Updates session state to reflect restored files

## Quick Reference

| Command | Description |
|---------|-------------|
| `/checkpoint list` | List all checkpoints with previews |
| `/checkpoint restore <id>` | Restore to checkpoint |
| `/checkpoint show <id>` | Show full diff for checkpoint |
| `/undo` | Restore previous checkpoint |
| `/checkpoint prune` | Clean old checkpoints |

## Verification

1. Start CN2 in a git repo
2. Make a file edit via CN2
3. Verify checkpoint created: `cn2 checkpoint list`
4. Make another edit
5. Run `cn2 undo` → verify first edit reverted
6. Run `cn2 checkpoint restore <first_id>` → verify both reverted

## Pitfalls

- Only works in git repositories
- Uncommitted changes not in checkpoint are preserved during restore
- Large repos: checkpoint creation adds ~100-500ms per turn
- Checkpoints don't capture untracked files by default (configurable)

## References

- [OpenCode checkpoint implementation](https://github.com/sst/opencode/blob/main/packages/opencode/src/checkpoint.ts)
- [Cline timeline](https://github.com/cline/cline/blob/main/src/core/timeline.ts)