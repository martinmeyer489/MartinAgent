---
name: host-hygiene
description: Operating rules for this shared VPS that several coding agents use at once — check RAM/disk before builds, downloads or browsers; Docker networking quirks; what never to stop or delete; how to clean up after yourself. Use before any docker build/pull, large download, long-running process, or cleanup.
---

# Host hygiene (shared VPS, many agents)

The box is small (~3.8 GB RAM, no swap, 38 GB disk that is often > 90 % full) and
**several agents and services run at the same time**. Others' work can fill it
while you work.

## Before heavy work
- `agent-brief` → RAM/disk. Below **1.5 GB disk** or **0.8 GB RAM**: stop and tell the user.
  The agent guard asks before downloads/builds when disk is low.
- Cap containers: `docker run --memory 1g …`. Prefer `--rm`.

## Docker on this host
- Default bridge network has **no DNS** → `docker build --network host`,
  `docker run --network host` when the container needs the internet.
- No node/pip/uv on the host, and installing binaries straight onto the host is
  blocked by the agent permission policy → wrap tools in Docker (see
  `~/.agent-toolkit/tools/` for the pattern: image + wrapper in `~/.local/bin`).
- Files created by containers as root can't be deleted by you: run containers with
  `-u "$(id -u):$(id -g)"`.

## Never without the user's explicit OK
- Stopping/restarting **Paperclip** (`~/paperclip`): main platform, serves several sites.
- `docker system|image|volume|builder prune`, deleting images/volumes you didn't create
  (stopped Paperclip ⇒ its DB volume looks "unused" — it is not).
- Changing tunnel routes / DNS, other projects' containers.

## Clean up after yourself
- Rebuilding an image leaves the old one dangling: `docker image prune -f` only removes
  dangling images; check `docker images -f dangling=true` first.
- Remove your temp containers, scratch clones and screenshots when done.
