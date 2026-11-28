---
name: repo-memory
description: Where project knowledge lives so every agent shares it — AGENTS.md (conventions, decisions, don'ts), docs/OPERATIONS.md (infra state, open items, runbook). Use when starting work in a repo, after learning something non-obvious, after infra changes, and before ending a session.
---

# Repo memory (shared by every agent)

The owner wants memory **in the repo, committed** — not only in one agent's
private memory — so Claude, Antigravity, Devin and OpenCode all see the same facts.

| File | Holds |
|---|---|
| `AGENTS.md` (+ `CLAUDE.md` containing `@AGENTS.md`) | what the project is, conventions, decisions *with reasons*, don'ts |
| `docs/OPERATIONS.md` | where things run, current infra state, **open items**, host constraints, runbook |
| `deploy/` | how to (re)create services |

## Rules
- **Start**: read both files; trust them over assumptions; verify facts that may have aged.
- **During**: when you learn something non-obvious (a quirk, a decision, a trap),
  add one line to the right file. Code structure and git history do not belong there.
- **End**: update "Open items" in OPERATIONS.md with what is unfinished and who is waiting
  on whom; commit with the code.
- Private repo check before writing infra details (`curl -s -o /dev/null -w '%{http_code}'
  https://api.github.com/repos/OWNER/REPO` → 404 without auth = private). Never write secrets.
- Agent-private memory (e.g. Claude's memory dir) only points to these files.
