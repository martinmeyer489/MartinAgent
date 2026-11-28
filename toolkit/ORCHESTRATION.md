# Do we need an orchestrator?

**Short answer: not a new one — yet.** Today the right layer is *shared conventions +
shared tools + git* (this toolkit). A real orchestrator becomes worth it at a specific
trigger point, and the pieces for it already exist (Paperclip, Antigravity swarms).

## What we have (2026-11)

| Layer | What runs | Coordination today |
|---|---|---|
| Interactive CLI agents | Claude Code, Antigravity, Devin, OpenCode/Kimi | human picks the agent; toolkit gives them the same rules, tools, hooks |
| In-agent parallelism | Claude subagents, Antigravity `native_swarm` / `run-workflow` | inside one agent's session |
| Autonomous agents | Paperclip (agent "company" with roles, issues, heartbeats) | Paperclip's own scheduler + issue tracker |
| Shared state | git repos, `AGENTS.md`, `docs/OPERATIONS.md`, Cloudflare D1 | conventions (skill `multi-agent-coordination`) |

## What actually went wrong (evidence from real sessions)
1. **Resource contention**: another agent's Docker build filled the disk twice while a
   different agent was working → 100 MB free. *Fixed by*: session brief + low-disk guard.
2. **Concurrent edits**: Devin restructured a repo while Claude was preparing changes to it.
   *Fixed by*: brief shows foreign uncommitted/recent commits; pull-before-edit rule.
3. **Duplicate tooling**: each agent installing its own Playwright/Chromium on a 38 GB disk.
   *Fixed by*: shared tools + guard that denies reinstalls.
4. **Lost context between agents**: knowledge stuck in one agent's private memory.
   *Fixed by*: repo-memory convention (`AGENTS.md`, `OPERATIONS.md`).
5. **Infra stopped by someone, unnoticed**: Paperclip stopped → three sites 502.
   *Mitigated by*: "ask before stopping Paperclip" guard; detection still manual.

None of these needed a scheduler — they needed shared *awareness* and *guardrails*.
That is what the toolkit adds, and it costs nothing when agents are idle.

## When to add orchestration (trigger points)
Build or adopt an orchestrator when **any** of these becomes routine:
- **≥ 2 autonomous agents work on the same repo at the same time** without a human
  in the loop → need task claiming/locking and merge ordering.
- **Recurring multi-step pipelines across agents** (e.g. Devin implements → Claude
  reviews in a browser → OpenCode writes docs) → need a queue with handoff states.
- **Cost/quota routing** matters (send cheap tasks to Kimi, hard ones to Claude) → need
  a router that sees budgets.

## How it would look (no new platform)
1. **Paperclip as the control plane** — it already has agents, issues, heartbeats and a
   DB. Model each CLI agent as a Paperclip "employee" that is invoked headlessly
   (`claude -p`, `agy -p`, `devin`, `opencode run`), with the issue as the task contract.
2. **Git worktree per task** (`agent/<agent>/<task>`), merge via PR → no shared working
   copy, no concurrent edits.
3. **Toolkit hooks as the policy layer** (already in place): same guard + brief for every
   agent, plus a `Stop` hook that writes the handoff entry automatically.
4. **One status board**: Open items in `docs/OPERATIONS.md` → later a D1 table that
   Paperclip and a small dashboard read.

## Next small steps (cheap, useful now)
- [ ] `Stop`/`SessionEnd` hook that appends an "Open items" draft when a session ends
      with uncommitted work.
- [ ] Health watch: a tiny cron that checks disk < 1.5 GB / stopped core containers and
      notifies (would have caught both incidents without an agent being present).
- [ ] Headless smoke test per agent (`claude -p`, `agy -p`, `opencode run`) that confirms
      each one loads the toolkit rules and hooks.
