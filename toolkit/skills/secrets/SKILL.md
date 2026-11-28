---
name: secrets
description: How to use API keys (Tavily, ElevenLabs, any other) on this host without leaking them — the shared agent-secret store, tool CLIs that read keys themselves, and what never to do (print, paste into chat, commit). Use whenever a task needs an API key or token, or a command fails because one is missing.
---

# Secrets (shared store for every agent)

Keys live in one store outside all repos: `~/.config/agent-secrets/<NAME>` (dir 700,
files 600), managed with `agent-secret`. Every agent on this host uses the same store.

## Using a key
1. **Prefer a tool CLI that reads the key itself**, so the value never passes through you:
   `tavily-search` (skill `web-search`), `elevenlabs-tts` (skill `text-to-speech`).
2. Otherwise pass it to **one** command:
   `agent-secret exec TAVILY_API_KEY -- python3 my_script.py`
   (the script reads `os.environ["TAVILY_API_KEY"]`; several: `agent-secret exec A,B -- cmd`).
3. Check presence: `agent-secret has NAME` / `agent-secret list` (names only).

## When a key is missing
Tell the user the exact name and ask them to run **in their own terminal**:
`agent-secret set NAME` (hidden prompt). **Never ask them to paste a key into the chat**:
chat transcripts are stored and may be synced.

## Never
- print a value (`echo $X_API_KEY`, `env`, `printenv`, `cat` of the store): the guard blocks these
- write a key into a repo, config committed to git, command line argument, log or memory file
- copy the store elsewhere or embed a key in a Docker image (pass it at runtime with `-e NAME`
  from inside `agent-secret exec`)

## Adding a new API tool
Write a small CLI in the MartinAgent repo `toolkit/bin/` that reads its key with the same
`secret(NAME)` helper as `tavily-search` (env first, then the store, clear error naming
`agent-secret set NAME`), redacts the key from error output, add a skill, run
`toolkit/install.sh`.

Limit: all agents run as one Unix user, so the store prevents *accidental* leaks, not a
deliberately hostile agent. That would need a separate user or a secrets proxy.
