# Subagent Delegation Skill

**Name:** Subagent Delegation  
**Description:** Parallel subagent spawning with @general / @explore mentions, isolated session queues, non-blocking streaming, and result aggregation.  
**Version:** 1.0.0  
**Author:** CN2  
**License:** MIT  
**Platforms:** [linux, macos, windows]  
**Category:** orchestration  
**Tags:** [subagent, delegation, parallel, orchestration, mentions]

## When to Use

- `@general` — Broad research, multi-file analysis, synthesis tasks
- `@explore` — Fast codebase navigation, symbol lookup, dependency tracing
- Fan-out/fan-in parallel execution with result aggregation
- Isolated session queues with non-blocking streaming

## Prerequisites

- CN2 delegation system (`agent/subagents/`, `tools/delegate_task_tool.py`)
- Python 3.11+

## How to Run

Subagent delegation is triggered automatically via mentions in user messages:

```
User: @general Please analyze the codebase architecture and suggest improvements
User: @explore Find all usages of the UserService class
User: @general Research best practices for authentication in React apps
```

Or via explicit command:
```bash
cn2 delegate @general "Analyze the codebase architecture"
cn2 delegate @explore "Find UserService usages"
```

## Procedure

### 1. Mention Parsing

When CN2 sees `@general` or `@explore` in a message:
1. Parses the mention and extracts the task
2. Determines subagent type based on mention
3. Spawns isolated subagent with appropriate toolset

### 2. Subagent Types

| Type | Description | Toolset | Use Case |
|------|-------------|---------|----------|
| `@general` | Broad research, synthesis | Full toolset (web, terminal, file, etc.) | Multi-file analysis, research, planning |
| `@explore` | Fast navigation, lookup | Read-only (search, read, grep, repo-map) | Symbol lookup, dependency tracing, code navigation |

### 3. Execution Model

- Subagents run in isolated session queues (non-blocking)
- Parent turn continues immediately (streams subagent progress)
- Results aggregated when all subagents complete
- Full traceability: subagent logs visible in parent timeline

### 4. Result Aggregation

- `@general`: Returns synthesized report with citations
- `@explore`: Returns structured findings (files, symbols, references)
- Multiple subagents: Results merged with source attribution

## Quick Reference

| Mention | Command | Description |
|---------|---------|-------------|
| `@general <task>` | `cn2 delegate @general "<task>"` | Broad research task |
| `@explore <query>` | `cn2 delegate @explore "<query>"` | Fast codebase lookup |

## Verification

1. Send `@general Analyze the codebase architecture` in CN2 chat
2. Verify subagent spawns with separate session
3. Verify parent turn shows progress stream
4. Verify result aggregated with citations
5. Test `@explore Find all API endpoints` for fast lookup

## Pitfalls

- Subagents inherit parent approval policy
- Max concurrent subagents limited (configurable)
- Subagent tokens count toward parent budget
- Nested subagents limited to depth 1

## References

- [CN2 delegation system](agent/subagents/)
- [OpenCode subagents](https://github.com/sst/opencode/blob/main/packages/opencode/src/subagent.ts)
- [Antigravity parallel agents](https://github.com/antigravity-ai/antigravity)