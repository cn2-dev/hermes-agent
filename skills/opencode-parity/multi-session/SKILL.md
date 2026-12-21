# Multi-Session Skill

**Name:** Multi-Session  
**Description:** Zero-lag concurrent multi-session execution with isolated session queues, non-blocking streaming, and smooth switching.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** orchestration  
**Tags:** [multi-session, concurrent, isolation, streaming, switching]

## When to Use

- Running multiple CN2 sessions simultaneously
- Isolated session queues per conversation
- Non-blocking streaming across all sessions
- Smooth switching (instant context restore, no re-computation)
- Shared symbol index / repo-map across sessions (read-only)

## Prerequisites

- CN2 gateway multiplexing (`gateway/`, `tui_gateway/`)
- Profile isolation (`hermes_constants.py`, `agent/secret_scope.py`)
- Python 3.11+

## How to Run

```bash
# List active sessions
cn2 session list

# Switch to session
cn2 session switch <session-id>

# Create new session
cn2 session new [--name <name>]

# Show session info
cn2 session info <session-id>

# Close session
cn2 session close <session-id>
```

## Procedure

### 1. Session Isolation

Each session has:
- Independent conversation history
- Independent tool state
- Independent approval context
- Shared read-only resources (symbol index, config)

### 2. Concurrent Execution

- Gateway multiplexes sessions in single process
- Each session gets fair CPU time
- Streaming responses interleaved without blocking
- Session switching < 100ms

### 3. Shared Resources

- Symbol index (repo-map) shared read-only
- LSP diagnostics shared per project
- Configuration shared per profile
- Credentials isolated per profile

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 session list` | List all sessions |
| `cn2 session switch <id>` | Switch active session |
| `cn2 session new` | Create new session |
| `cn2 session info <id>` | Show session details |
| `cn2 session close <id>` | Close session |

## Verification

1. Start 3 CN2 sessions with different tasks
2. Verify all 3 stream responses concurrently
3. Switch between sessions → verify <100ms switch
4. Verify session isolation (no cross-contamination)
5. Verify shared symbol index works across sessions

## Pitfalls

- Memory usage scales with active sessions
- Token budgets tracked per-session
- Max concurrent sessions configurable
- Profile switching requires gateway support

## References

- [CN2 gateway multiplexing](gateway/AGENTS.md)
- [OpenCode multi-session](https://github.com/sst/opencode/blob/main/packages/opencode/src/session.ts)
- [Cline session management](https://github.com/cline/cline/blob/main/src/core/session.ts)