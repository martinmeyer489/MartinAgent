---
name: multi-agent-coordination
description: How to work safely when other coding agents (Claude Code, Antigravity, Devin, OpenCode, Paperclip agents) may be active on the same host or repo — detect concurrent work, claim a task, hand off cleanly, pick the right agent. Use at session start, before large edits, and when handing work to another agent.
---

# Multi-agent coordination

Several agents work on this host, often at the same time and sometimes in the same repo
(e.g. Devin committed to a repo while Claude was editing it; another agent's build filled
the disk mid-session). The model is **conventions + git**, not a central orchestrator
(see `~/.agent-toolkit/ORCHESTRATION.md` for why and when that changes).

## 1. Look before you edit
`agent-brief` (automatic for Claude Code/Antigravity) shows uncommitted files and recent
commits by others. If a repo is dirty and the changes aren't yours: **don't commit them,
don't revert them** — ask the user or work on a branch/worktree.

## 2. Claim and isolate
- Small fixes: `git pull --rebase` first, commit small, push soon.
- Bigger tasks: branch `agent/<agent>/<topic>` (e.g. `agent/claude/heatmap`) or a
  `git worktree`; merge via PR or fast-forward when done.
- Long-running shared work: add a line to "Open items" in `docs/OPERATIONS.md`:
  `- [in progress, <agent>, <date>] <task>` and remove it when done.

## 3. Hand off
A handoff is a commit + an "Open items" entry that a fresh agent can act on without
the chat: what is done, what is next, exact commands, what is blocked on the user.

## 4. Route the task (default roster)
| Task | Best fit |
|---|---|
| Interactive build/debug, UI checks with screenshots, infra on this host | Claude Code |
| Parallel fan-out / swarm over many files or variants | Antigravity (`native_swarm`, `run-workflow`) |
| Long autonomous ticket → PR in the background | Devin |
| Quick cheap edits, second opinion with a different model | OpenCode (Kimi) |
| Recurring autonomous "company" roles, schedules | Paperclip agents |

Same toolkit everywhere: `playwright`, `graphify`, `agent-brief`, skills in `~/.agent-toolkit/skills`.
