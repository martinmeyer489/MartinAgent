# Antigravity (AGY) Config

**Platform**: Google Antigravity CLI

**Config files**:
- `~/.gemini/config/config.json` — main settings
- `~/.gemini/config/mcp_config.json` — MCP servers (currently empty)

| Setting | Value |
|---|---|
| Swarm plugin | enabled |
| Remote control host | `<shared-linux-vps>` |
| MCP servers | none configured |

## Builtin Skills

See `skills/` for SKILL.md snapshots:

- `agy-customizations` — Guide to skills, rules, plugins, hooks, MCP servers
- `antigravity_guide` — Full AGY platform reference (CLI, IDE, 2.0, SDK)
- `run-workflow` — Dynamic multi-agent workflow orchestration
- `native_swarm` — Parallel swarm of agents on a shared message board
- `swarm_monitor` — Stall detector for swarms
- `plugin` — Plugin packaging guide
- `automation` — Automation workflows

## Permission Grants (global)

Commands pre-approved without prompt:
`ls`, `mkdir`, `find`, `head`, `echo`, `cat`

## Role on Martin's team

Main agentic assistant and orchestrator. Coordinates swarms, runs multi-agent workflows, does codebase research, and delegates to Claude/Devin/OpenCode as needed.
