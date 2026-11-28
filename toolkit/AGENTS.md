# Host rules for every coding agent (agent toolkit)

You share this VPS with other coding agents (Claude Code, Antigravity, Devin, OpenCode)
and with running services. These rules apply in every project. Source:
`~/.agent-toolkit` → MartinAgent repo `toolkit/`.

## Start of every task
- Read the **session brief** (injected automatically for Claude Code and Antigravity;
  everyone else runs `agent-brief`). It shows RAM/disk, shared-tool status, the code-graph
  state of the repo and whether other agents have uncommitted/recent work there.
- In a repo: read `AGENTS.md` and `docs/OPERATIONS.md` if present (skill `repo-memory`).

## Shared tools — use them, never install copies
- **Browser**: `playwright …` / `playwright python script.py` / ws://127.0.0.1:3001/
  (skill `browser-check`). Look at UI changes in a real browser before calling them done.
- **Code graph**: `graphify update .`, then `graphify query|explain|path` before grepping
  (skill `code-graph`).
- Installing Playwright/Graphify again is blocked by the agent guard.

## API keys (skill `secrets`)
- Shared store for all agents: `agent-secret list|has|exec`. Tools that read their key
  themselves: `tavily-search` (skill `web-search`), `elevenlabs-tts` (skill `text-to-speech`).
- Missing key → ask the user to run `agent-secret set NAME` **in their terminal**; never ask
  for a key in chat, never print, commit or log one.

## Safety on a shared host (skill `host-hygiene`)
- Check resources before builds, downloads and browsers; cap containers (`--memory`).
- Ask the user before stopping Paperclip, pruning Docker data, deleting what you didn't
  create, or changing tunnels/DNS. The guard enforces this with an "ask"; after the user
  agrees, rerun the command prefixed with `AGENT_GUARD_OK=1`.
- Docker bridge has no DNS here: `--network host`. Never write secrets into repos.

## Working alongside other agents (skill `multi-agent-coordination`)
- Don't commit or revert changes you didn't make. Pull before editing, commit small.
- Larger work: branch `agent/<agent>/<topic>` or a worktree. Leave a handoff in
  `docs/OPERATIONS.md` → "Open items" before you stop.
- Project memory lives **in the repo** (AGENTS.md, docs/OPERATIONS.md), committed.
