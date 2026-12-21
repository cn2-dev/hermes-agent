# Diff Tool Skill

**Name:** Diff Tool  
**Description:** Unified and side-by-side diff rendering with Approve/Reject gates and configurable permission policies.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** code-editing  
**Tags:** [diff, approve, reject, permissions, code-review]

## When to Use

- Rendering clean diff cards in chat for file edits
- Enforcing approval policies before applying changes
- Supporting both unified and side-by-side diff views
- Configurable permission patterns (auto/ask/deny/pin)

## Prerequisites

- Python 3.11+
- `difflib` (stdlib)
- CN2 approval framework (`tools/approval.py`)

## How to Run

The diff tool integrates automatically with CN2's file editing flow. When CN2 proposes a file edit, the diff is rendered with approval controls.

### Permission Policies

Configure in `config.yaml`:

```yaml
permissions:
  default_mode: ask          # auto | ask | deny
  tier1_auto: true           # Read-only operations always auto
  tier2_mode: ask            # Write operations: ask (default) | auto | deny
  tier3_mode: deny           # Destructive: deny (default) | ask | pin
  patterns:
    "*.test.ts": auto        # Test files: auto-approve
    "*.md": ask              # Markdown: ask
    ".github/workflows/*": deny  # CI: hard block
    "package.json": pin      # Package manifest: PIN required
  pin:
    enabled: true
    length: 6
    attempts: 3
    lockout: 300s
```

## Procedure

### 1. Diff Generation

When CN2 calls the `patch` tool, the diff tool:
1. Reads the current file content
2. Computes unified diff against proposed content
3. Renders diff card with Approve/Reject/Edit controls

### 2. Approval Flow

Based on permission policy:
- **auto**: Apply immediately, log decision
- **ask**: Present diff card with buttons, wait for user
- **deny**: Block with explanation
- **pin**: Require PIN entry before showing approve button

### 3. Diff Rendering

Two modes:
- **Unified** (default): Single column with +/- lines
- **Side-by-side**: Two columns, old vs new

Syntax highlighting via tree-sitter.

## Quick Reference

| Action | Key | Description |
|--------|-----|-------------|
| Approve | `A` / Click | Accept the change |
| Reject | `R` / Click | Reject the change |
| Edit | `E` / Click | Open in editor before deciding |
| Toggle view | `V` | Switch unified/side-by-side |
| Next diff | `N` | Next file in batch |
| Prev diff | `P` | Previous file in batch |

## Verification

1. Configure `default_mode: ask`
2. Ask CN2 to edit a file
3. Verify diff card appears with Approve/Reject buttons
4. Click Approve → verify file updated
5. Click Reject → verify file unchanged
6. Test pattern rules (test file auto, workflow deny)
7. Test PIN mode on package.json

## Pitfalls

- Large diffs (>500 lines) are truncated with "show more"
- Binary files show only metadata diff
- Approval state is per-file, not per-hunk
- PIN lockout applies after failed attempts

## References

- [OpenCode diff implementation](https://github.com/sst/opencode/blob/main/packages/opencode/src/diff.ts)
- [Cline approval flow](https://github.com/cline/cline/blob/main/src/core/approval.ts)