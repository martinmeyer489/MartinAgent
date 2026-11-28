<div align="center">

# 🤖 MartinAgent — Multi-Agent Engineering Harness

**Deterministic guardrails, AST code-knowledge graphs, zero-leakage secret execution, and shared browser verification for running 4 heterogeneous AI coding agents on one production Linux host.**

[![CI](https://img.shields.io/github/actions/workflow/status/martinmeyer489/MartinAgent/ci.yml?style=for-the-badge&label=Toolkit_Tests)](https://github.com/martinmeyer489/MartinAgent/actions)
[![Python 3.10+](https://img.shields.io/badge/Hooks_%26_CLI-Python_Stdlib-10b981?style=for-the-badge&logo=python&logoColor=white)](#architecture)
[![Agents](https://img.shields.io/badge/Agents-Claude_%C2%B7_Antigravity_%C2%B7_Devin_%C2%B7_OpenCode-6366f1?style=for-the-badge)](#agent-roster)
[![License: MIT](https://img.shields.io/badge/License-MIT-94a3b8?style=for-the-badge)](LICENSE)

</div>

---

## Problem & Design Philosophy

Running multiple autonomous coding agents (**Claude Code**, **Google Antigravity**, **Cognition Devin**, and **OpenCode / Kimi**) concurrently on a constrained VPS (`3.8 GB RAM`, `38 GB disk`, zero swap) surfaces failure modes that single-agent demos never hit:
- **Resource & State Collisions:** One agent's Docker build fills the disk or OOMs another service; agents overwrite uncommitted edits made by peers.
- **Duplicate Heavy Runtimes:** Each agent tries to `pip install playwright` or rebuild AST indexes from scratch.
- **Context & Secret Drift:** Agents store learnings in private session memory (invisible to other agents) or risk printing raw API keys into persisted transcripts.

**MartinAgent (`toolkit/`)** solves these with **deterministic OS/hook-level enforcement rather than prompt wishful thinking**:

```mermaid
flowchart LR
  subgraph agents["Coding Agents"]
    C["Claude Code"]
    A["Antigravity (AGY)"]
    D["Devin"]
    O["OpenCode / Kimi"]
  end
  subgraph tk["~/.agent-toolkit (toolkit/)"]
    R["AGENTS.md<br/>Unified Host Policy"]
    S["Shared Skills<br/>browser-check · code-graph · host-hygiene<br/>repo-memory · multi-agent-coordination · secrets"]
    H["hooks/agent_hook.py<br/>PreToolUse Guard + Session Brief"]
    Sec["bin/agent-secret<br/>Zero-Leakage Capability Store"]
  end
  subgraph tools["Shared Dockerized Runtimes"]
    P["Playwright + Chromium<br/>ws://127.0.0.1:3001"]
    G["Graphify<br/>Tree-Sitter Code Graph"]
  end
  subgraph repos["Every Project Repository"]
    M["AGENTS.md + docs/OPERATIONS.md<br/>Committed Shared Memory"]
    GO["graphify-out/<br/>Auto-Rebuilt via Git Hooks"]
  end
  C & A & D & O --> R & S
  C -- "PreToolUse + SessionStart" --> H
  A -- "SessionStart" --> H
  O -- "Plugin" --> H
  S --> P & G & Sec
  G --> GO
  C & A & D & O <--> M
```

---

## Core Engineering Primitives

| Layer | Implementation | Engineering Guarantee |
|---|---|---|
| **Deterministic Guard Hook** (`toolkit/hooks/agent_hook.py`) | Intercepts shell/tool invocations before execution | Blocks redundant Playwright/Graphify installs; blocks direct secret-store reads (`cat`/`env`); requires human confirmation (`AGENT_GUARD_OK=1`) before `docker prune`, service stops, or builds when free disk `< 1.5 GB`. |
| **Session Telemetry Brief** (`toolkit/bin/agent-brief`) | Injected at `SessionStart` across agents | Reports live free RAM/disk, shared-service health, code-graph freshness, and **concurrent uncommitted or recent commits by other agents** in the active repo. |
| **Zero-Leakage Secret Execution** (`toolkit/bin/agent-secret`) | Mode-`600` key store + wrapper CLIs (`tavily-search`, `elevenlabs-tts`) | Tools read their own credentials at execution time (`agent-secret exec NAME -- cmd`) and scrub token substrings from stderr, keeping raw keys out of LLM context windows and transcripts. |
| **Shared AST Code Graph** (`toolkit/tools/graphify/`) | Dockerized local tree-sitter graph (`GRAPHIFY_BACKEND=none`) | Rebuilds `graphify-out/` via git hooks in seconds with zero external LLM calls; agents query call paths and god-nodes (`graphify query/path/explain`) instead of blind grepping. |
| **Shared Real-Browser QA** (`toolkit/tools/playwright/`) | Persistent Chromium container + `page_check.py` | Captures desktop, mobile (iPhone 13), and dark-mode screenshots while asserting zero console/page/HTTP ≥ 400 errors. |
| **Repo-Committed Memory** (`repo-memory` skill) | `AGENTS.md` + `docs/OPERATIONS.md` in git | Architectural decisions, host constraints, and handoffs live in version control where every agent reads and updates them. |

Install or verify idempotently in one command:
```bash
./toolkit/install.sh
./toolkit/install.sh --check
python3 -m unittest discover -s toolkit/tests -v
```

---

## Case Study: Shipping [Berlin Gewerbe Map](https://github.com/martinmeyer489/berlin-gewerbe-map)

Built and maintained across agents using this harness: ~1,270 commercial real-estate listings enriched with OpenStreetMap POIs, official Berlin WFS 2.0 zoning polygons, a 5-pillar Café lease decision engine, Cloudflare D1 sync, and a **Next.js 15 + shadcn/ui** explorer.

<p>
<img src="docs/showcase/gewerbe-map-heatmap.png" width="68%" alt="Berlin Gewerbe Map — Next.js + shadcn/ui with median €/m² hexagon heatmap">
<img src="docs/showcase/gewerbe-map-mobile.png" width="22%" alt="Berlin Gewerbe Map on mobile">
</p>

**Bugs caught specifically by this harness (missed by unit tests):**
- `browser-check` caught a basemap provider silently introducing an API-key gate, a z-index collision between Radix dialogs and Leaflet panes, and mobile legend overlap.
- `agent-brief` flagged disk dropping toward 100 MB mid-build before running databases were impacted.

---

## When to Add a Central Orchestrator?

**Not prematurely.** Empirical finding on single-team multi-agent setups: most real failures stem from *resource contention, concurrent blind edits, duplicate runtimes, and lost context* — all solved more reliably by shared policy hooks and git worktrees than by a heavy central scheduler. Exact trigger thresholds and architecture for scaling to autonomous multi-worktree dispatch are documented in [`toolkit/ORCHESTRATION.md`](toolkit/ORCHESTRATION.md).

---

## Agent Roster

| Agent | Platform | Primary Strength in Workflow |
|---|---|---|
| **Antigravity (AGY)** | Google Antigravity CLI | Parallel multi-file execution, swarm/workflow coordination, full-stack upgrades |
| **Claude Code** | Anthropic Claude Code | Interactive debugging, deep architectural review, visual browser verification |
| **Devin** | Cognition Devin | Asynchronous ticket-to-PR autonomous background execution |
| **OpenCode / Kimi** | OpenCode (`kimi-k3-1-pro` via Verda) | Fast, cost-efficient targeted edits and independent model second opinions |

---

## Repository Structure

```text
toolkit/
├── AGENTS.md                 # Canonical host rules imported by all agents
├── bin/                      # agent-brief, agent-secret, tavily-search, elevenlabs-tts
├── hooks/                    # agent_hook.py (guard + brief) + OpenCode plugin
├── skills/                   # Portable SKILL.md modules (browser-check, code-graph, secrets, ...)
├── tools/                    # Dockerized Playwright + Graphify runtimes & wrappers
├── tests/                    # Offline unittest suite for guard policy & secret redaction
├── install.sh                # Idempotent symlink & hook installer (--check)
└── ORCHESTRATION.md          # Multi-agent coordination & worktree design notes
agents/                       # Sanitized configuration & skill snapshots per agent platform
docs/showcase/                # Real-browser verification screenshots
```

---

## License

MIT — see [LICENSE](LICENSE).
