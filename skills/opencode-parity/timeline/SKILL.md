# Timeline Skill

**Name:** Timeline  
**Description:** Collapsible execution timeline with per-turn tool/step cards, durations, and status.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** observability  
**Tags:** [timeline, execution, tool-calls, observability, debugging]

## When to Use

- Visualize tool execution per turn with collapsible cards
- Show tool name, args (truncated), duration, status (✓/✗/⟳)
- Expand to see full args, result, logs, nested steps
- Filter by: errors only, tools only, current turn, all

## Prerequisites

- CN2 activity tracking (`agent/activity_tracking.py`)
- Python 3.11+

## How to Run

Timeline integrates automatically with CN2's activity tracking. When CN2 executes tools, timeline events are recorded.

```bash
# Show timeline for current session
cn2 timeline show

# Show timeline for specific turn
cn2 timeline show --turn <turn-id>

# Filter errors only
cn2 timeline show --errors-only

# Export timeline
cn2 timeline export --format json
```

## Procedure

### 1. Event Collection

ActivityTrackingMixin emits events:
- `turn_started`: New user turn begins
- `tool_started`: Tool execution begins
- `tool_completed`: Tool execution ends (success/error)
- `tool_failed`: Tool execution failed
- `subagent_started`: Subagent spawned
- `subagent_completed`: Subagent finished

### 2. Timeline Rendering

Events aggregated into per-turn cards:
- Turn header: user message preview, timestamp, total duration
- Tool cards: name, truncated args, duration, status icon
- Expandable: full args, result preview, logs, nested steps
- Subagent cards: nested timeline

### 3. Filtering & Navigation

- `--errors-only`: Show only failed tools
- `--tools-only`: Hide turn headers, show only tools
- `--turn <id>`: Focus on specific turn
- Keyboard: `j/k` navigate, `Enter` expand, `q` quit

## Quick Reference

| Command | Description |
|---------|-------------|
| `cn2 timeline show` | Show full timeline |
| `cn2 timeline show --errors-only` | Show only errors |
| `cn2 timeline show --turn <id>` | Show specific turn |
| `cn2 timeline export` | Export to JSON/HTML |

## Verification

1. Run CN2 with a multi-tool task
2. Run `cn2 timeline show`
3. Verify turn cards with tool sub-cards
4. Expand a tool card → verify full args/result
5. Test `--errors-only` filter
6. Test turn navigation

## Pitfalls

- Timeline data stored in session persistence (SQLite)
- Large sessions: timeline can grow large (pruning needed)
- Subagent timelines nested under parent turn
- Real-time updates require WebSocket/polling in UI

## References

- [Cline TaskTimeline](https://github.com/cline/cline/blob/main/src/core/timeline.ts)
- [OpenCode execution timeline](https://github.com/sst/opencode/blob/main/packages/opencode/src/timeline.ts)
- [CN2 activity tracking](agent/activity_tracking.py)