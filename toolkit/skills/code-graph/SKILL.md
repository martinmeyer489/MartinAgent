---
name: code-graph
description: Navigate a codebase through its Graphify knowledge graph instead of grepping — architecture overview, "how does X work", "what calls Y", "how are A and B connected", impact of a change. Use at the start of work in any repo and before broad searches. Graphify is installed for every agent on this host.
---

# Code graph (shared Graphify)

`graphify` is installed once for all agents (Docker-backed, code parsed locally
with tree-sitter — no LLM, nothing leaves the machine). Never pip/uv-install it.

## Workflow

1. **Build or refresh** (seconds for normal repos):
   `graphify update .` → `graphify-out/` (graph.json, GRAPH_REPORT.md, graph.html).
   The session brief says whether the graph is missing or STALE.
2. **Orient**: read `graphify-out/GRAPH_REPORT.md` (god nodes, communities).
3. **Ask focused questions** instead of grepping:
   - `graphify query "how is the D1 sync batched?"` → scoped subgraph with file:line
   - `graphify explain "build_statements"` → a node and its connections
   - `graphify path "scrape.py" "sync_d1.py" --undirected` → how two things connect
   Ambiguous names list the candidates: pick one and repeat.
4. Open only the files/lines the graph points to.

## Keep it fresh automatically

`graphify hook install` adds git hooks (rebuild after commit/checkout/merge/rebase).
Add `graphify-out/` to `.gitignore` and put data/vendor dirs in `.graphifyignore`.

## Notes

- Code only by default (`GRAPHIFY_BACKEND=none`). Docs/PDF/image extraction needs an
  LLM backend, so only opt in when the user agrees (it sends content to a provider).
- `/graphify .` (the upstream skill) does the full pipeline incl. semantic pass.
- Each call starts a container (~1 s): batch questions instead of looping.
