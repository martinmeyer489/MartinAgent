# Agent toolkit

One shared, versioned setup for **every coding agent on the host**: Claude Code,
Antigravity, Devin and OpenCode get the same rules, skills, hooks and tools,
whatever project they work in.

```sh
toolkit/install.sh            # install/refresh (idempotent, seconds)
toolkit/install.sh --tools    # also (re)build the Playwright + Graphify images
toolkit/install.sh --check    # verify everything
python3 toolkit/tests/test_agent_hook.py
```

## What's inside

| Path | What | Used by |
|---|---|---|
| `AGENTS.md` | host rules (shared tools, safety, coordination) | Claude (`@import`), OpenCode (managed block), Antigravity (always-on rule) |
| `skills/browser-check` | real-browser checks: desktop/mobile/dark screenshots, console + network errors (`scripts/page_check.py`) | all agents |
| `skills/code-graph` | navigate code through the Graphify knowledge graph instead of grepping | all agents |
| `skills/host-hygiene` | shared-VPS rules: resources, Docker quirks, what never to touch | all agents |
| `skills/repo-memory` | project memory in the repo (`AGENTS.md`, `docs/OPERATIONS.md`) | all agents |
| `skills/multi-agent-coordination` | detect concurrent work, claim, hand off, route tasks | all agents |
| `hooks/agent_hook.py` | **guard** (before shell commands) + **brief** (session start), one script with per-agent adapters | Claude: both · Antigravity: brief · OpenCode: guard (plugin) · others: `agent-brief` |
| `skills/secrets` · `bin/agent-secret` | shared API-key store: `set` (hidden prompt, run by the human), `list`/`has` (names only), `exec NAME -- cmd` (inject into one command); no command prints a value | all agents |
| `skills/web-search` · `bin/tavily-search` | Tavily search + page extraction; reads `TAVILY_API_KEY` itself | all agents |
| `skills/text-to-speech` · `bin/elevenlabs-tts` | ElevenLabs TTS to MP3; reads `ELEVENLABS_API_KEY` itself | all agents |
| `tools/playwright` | Playwright 1.65.2 + Chromium in Docker: `playwright` command + ws://127.0.0.1:3001 | all agents |
| `tools/graphify` | Graphify 0.9.113 in Docker: `graphify` command, upstream skill for every agent, git-hook support | all agents |
| `ORCHESTRATION.md` | do we need an orchestrator? evidence, trigger points, design | humans |

Everything is installed at the **root of the home directory** (`~/.agent-toolkit` →
this folder, commands in `~/.local/bin`, skills in each agent's global skills dir), so it
applies to every project without per-repo setup.

## The guard

| Decision | When | Example |
|---|---|---|
| deny | reinstalling shared tools | `pip install playwright`, `npx playwright install`, `uv tool install graphifyy` |
| ask | infra other people depend on | stopping Paperclip, `docker … prune`, `rm -rf ~` |
| ask | heavy download/build while disk < 1.5 GB | `docker build`, `git clone`, `npm install` |

| deny | touching the secret store directly, printing secret variables, dumping the environment | `cat` of a key file, `echo $TAVILY_API_KEY`, `env`, `printenv` |

After the user agrees to an "ask", the agent reruns the command prefixed with
`AGENT_GUARD_OK=1`. The hook fails open: an internal error never blocks an agent.
Antigravity gets only the brief, because its PreToolUse contract has no
"no opinion" answer and `allow` would auto-approve every command.

## API keys: one store, layered protection

```sh
agent-secret set TAVILY_API_KEY       # the HUMAN runs this in a terminal (hidden prompt)
agent-secret set ELEVENLABS_API_KEY
tavily-search "query"                 # agents: tools read their key themselves
agent-secret exec NAME -- cmd         # or inject into exactly one command
```

| Layer | Protects against |
|---|---|
| store outside all repos, dir 700 / files 600, atomic writes | keys in git, other Unix users |
| keys entered via hidden prompt by the human, never in chat | keys in chat transcripts |
| tool CLIs read keys themselves; errors redact the key | keys in agent context, command lines, logs |
| guard: deny store access, `echo $…_KEY`, `env`/`printenv` dumps | accidental printing by any agent with a shell guard |
| Claude permission deny `Read/Edit/Write(~/.config/agent-secrets/**)` | Claude's file tools (not shell commands, so the guard can't see them) |
| OpenCode plugin blocks read/edit/write on the store | OpenCode's file tools |

**Limit:** every agent runs as the same Unix user, so this stops *accidental* leaks, not a
deliberately hostile agent. Real isolation needs a separate user or a secrets proxy service.
Antigravity and Devin rely on the rules + skills (no shell guard for them, see above).

## The brief

Injected at session start (Claude Code, Antigravity) or via `agent-brief`:

```
Host brief (agent toolkit — ~/.agent-toolkit, rules in ~/.agent-toolkit/AGENTS.md):
- resources: 2.0 GB RAM available, 1.9 GB disk free
- shared tools: playwright (server running; `playwright …`), graphify (ready; `graphify …`)
- repo berlin-gewerbe-map: read AGENTS.md (project memory); ops/open items in docs/OPERATIONS.md; code graph fresh → `graphify query "…"`
- coordination: 2 uncommitted file(s) — maybe another agent's work in progress, check `git status` before editing
```

## Verification status

| Agent | Rules | Skills | Hooks | Verified |
|---|---|---|---|---|
| Claude Code | ✅ | ✅ | guard + brief | live: rules loaded, skills listed, guard blocked `pip install playwright` |
| Antigravity | ✅ | ✅ | brief | files per documented contract; headless run not yet tested |
| OpenCode | ✅ | ✅ | guard plugin | plugin syntax-checked; guard logic covered by tests |
| Devin | — | ✅ | — (`agent-brief`) | skills installed; no documented global rules/hooks location |
