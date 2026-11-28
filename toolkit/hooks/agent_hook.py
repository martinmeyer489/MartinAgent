#!/usr/bin/env python3
"""Shared lifecycle hooks for every coding agent on this host (stdlib only).

    agent_hook.py guard --format claude|opencode|text   # before a shell command runs
    agent_hook.py brief --format claude|agy|text        # once at session start

The rules are agent-agnostic; only the input/output adapters differ:

  * Claude Code  PreToolUse (Bash)  stdin {"tool_name","tool_input":{"command"},"cwd"}
                 SessionStart        stdout {"hookSpecificOutput":{"additionalContext"}}
  * Antigravity  SessionStart        stdout {"injectSteps":[{"systemMessage":…}]}
                 (no PreToolUse guard: its contract has no "no opinion" answer and
                 "allow" would auto-approve every command, bypassing the user)
  * OpenCode     plugin hooks/opencode/agent-toolkit.js -> guard --format opencode
  * any agent    `agent-brief` (text) — Devin and others run it by hand

Guard decisions: "deny" (never do this, use X instead), "ask" (needs the user's
OK). Prefix a command with AGENT_GUARD_OK=1 once the user has agreed to an "ask".
The hook fails open: any internal error lets the command through.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
MIN_FREE_GB = float(os.environ.get("AGENT_GUARD_MIN_FREE_GB", "1.5"))

# ---------------------------------------------------------------- guard rules

_SEP = r"[^\n;&|]*"  # stay inside one simple command
DENY_RULES = [
    (re.compile(
        rf"\b(?:pip3?|pipx|uv\s+(?:tool|pip))\s+install\b{_SEP}\bplaywright\b"
        rf"|\bnpm\s+(?:i|install|add)\b{_SEP}\bplaywright\b"
        rf"|\bnpx\s+(?:-y\s+)?playwright(?:@\S+)?\s+install\b"
        rf"|(?:^|[;&|]\s*)playwright\s+install\b"),
     "Playwright + Chromium are already installed for every agent on this host "
     "(shared Docker setup). Use `playwright screenshot URL out.png`, "
     "`playwright python script.py` or ws://127.0.0.1:3001/ — see ~/PLAYWRIGHT.md "
     "and the browser-check skill. Do not install another copy (small disk and RAM)."),
    (re.compile(r"\.config/agent-secrets\b|\$\{?AGENT_SECRETS_DIR\b"),
     "Never read, list or copy the secret store directly. Use the tool CLIs that read keys "
     "themselves (tavily-search, elevenlabs-tts), `agent-secret exec NAME -- cmd` to pass a key "
     "to one command, and `agent-secret list` for names. Skill: secrets."),
    (re.compile(rf"\b(?:echo|printf|print)\b{_SEP}\$\{{?[A-Z0-9_]*(?:API_KEY|TOKEN|SECRET|PASSWORD)\b"),
     "Don't print secret values: they end up in transcripts and logs. Pass them to the program "
     "that needs them (`agent-secret exec NAME -- cmd`) without echoing. Skill: secrets."),
    (re.compile(r"(?:^|[;&|]|--)\s*(?:printenv|env)\s*(?:$|[;&|])|\bprintenv\s+[A-Z0-9_]*(?:KEY|TOKEN|SECRET)"),
     "Dumping the environment can print API keys into the transcript. Check one variable's "
     "presence with `[ -n \"$NAME\" ] && echo set` or `agent-secret has NAME`. Skill: secrets."),
    (re.compile(rf"\b(?:pip3?|pipx|uv\s+(?:tool|pip))\s+install\b{_SEP}\bgraphifyy?\b"),
     "Graphify is already installed for every agent (Docker-backed `graphify` "
     "command). See ~/GRAPHIFY.md and the code-graph skill; do not pip/uv-install it."),
]

ASK_RULES = [
    (lambda c: "paperclip" in c and re.search(r"\bdocker\b.*\b(?:stop|down|kill|rm|restart)\b", c),
     "This stops or changes Paperclip, the owner's main platform (it also serves "
     "several public sites through the tunnel). Ask the user first."),
    (lambda c: re.search(r"\bdocker\s+(?:system|image|volume|builder|container)\s+prune\b", c),
     "Pruning Docker data can delete other projects' images, volumes or build "
     "cache. Ask the user first."),
    (lambda c: re.search(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(?:~|\$HOME|/home/[^/\s]+)/?(?:\s|$)", c),
     "Recursive delete of a home directory. Ask the user first."),
]

HEAVY = re.compile(
    r"\bdocker\s+(?:build|pull)\b|\bgit\s+clone\b|\bwget\b|\bcurl\b[^|;&]*\s-[a-zA-Z]*[oO]\b"
    r"|\bnpm\s+(?:i|install|ci)\b|\bpip3?\s+install\b|\buv\s+(?:sync|pip\s+install|tool\s+install)\b")


def free_gb(path: Path = HOME) -> float:
    return shutil.disk_usage(path).free / 1e9


def guard(command: str) -> tuple[str | None, str]:
    """Return (decision, reason); decision None = no opinion."""
    cmd = command.strip()
    if not cmd:
        return None, ""
    for rx, reason in DENY_RULES:
        if rx.search(cmd):
            return "deny", reason
    if re.match(r"^\s*AGENT_GUARD_OK=1\b", cmd):
        return None, ""
    for test, reason in ASK_RULES:
        if test(cmd):
            return "ask", reason + " After they agree, rerun with AGENT_GUARD_OK=1 in front."
    if HEAVY.search(cmd):
        gb = free_gb()
        if gb < MIN_FREE_GB:
            return "ask", (f"Only {gb:.1f} GB disk free (< {MIN_FREE_GB} GB). This download/build "
                           "can fill the disk and break other services. Free space or ask the user "
                           "first; rerun with AGENT_GUARD_OK=1 once agreed.")
    return None, ""


# ----------------------------------------------------------------- the brief

def _run(args: list[str], cwd: str | None = None, timeout: float = 4) -> str:
    try:
        r = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def mem_available_gb() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return None


def brief(cwd: str) -> str:
    lines = ["Host brief (agent toolkit — ~/.agent-toolkit, rules in ~/.agent-toolkit/AGENTS.md):"]
    mem, disk = mem_available_gb(), free_gb()
    warn = []
    if mem is not None and mem < 0.8:
        warn.append("LOW RAM: avoid browsers/builds")
    if disk < MIN_FREE_GB:
        warn.append("LOW DISK: no big downloads/builds")
    lines.append(f"- resources: {mem:.1f} GB RAM available, {disk:.1f} GB disk free"
                 + (f"  ⚠ {'; '.join(warn)}" if warn else ""))

    pw = _run(["docker", "inspect", "-f", "{{.State.Status}}", "playwright-server"])
    gf = bool(_run(["docker", "image", "inspect", "-f", "{{.Id}}", "graphify-runtime:0.9.113"]))
    lines.append(f"- shared tools: playwright ({'server ' + pw if pw else 'server not running'}; "
                 f"`playwright …`), graphify ({'ready' if gf else 'image missing'}; `graphify …`)")

    top = _run(["git", "rev-parse", "--show-toplevel"], cwd=cwd)
    if top:
        repo = Path(top)
        notes = []
        if (repo / "AGENTS.md").exists() or (repo / "CLAUDE.md").exists():
            notes.append("read AGENTS.md (project memory)")
        ops = repo / "docs" / "OPERATIONS.md"
        if ops.exists():
            notes.append("ops/open items in docs/OPERATIONS.md")
        graph = repo / "graphify-out" / "graph.json"
        last_commit = _run(["git", "log", "-1", "--format=%ct"], cwd=top)
        if graph.exists():
            stale = last_commit and graph.stat().st_mtime + 60 < int(last_commit)
            notes.append("code graph " + ("STALE → `graphify update .`" if stale
                                          else "fresh → `graphify query \"…\"`"))
        else:
            notes.append("no code graph yet → `graphify update .`")
        lines.append(f"- repo {repo.name}: " + "; ".join(notes))

        dirty = [l for l in _run(["git", "status", "--porcelain"], cwd=top).splitlines() if l]
        recent = _run(["git", "log", "--since=3.hours", "--format=%an|%ar|%s"], cwd=top).splitlines()
        me = _run(["git", "config", "user.name"], cwd=top)
        others = [r for r in recent if r and r.split("|", 1)[0] != me]
        if dirty or recent:
            parts = []
            if dirty:
                parts.append(f"{len(dirty)} uncommitted file(s) — maybe another agent's work in progress, "
                             "check `git status` before editing")
            if recent:
                parts.append(f"{len(recent)} commit(s) in the last 3 h"
                             + (f", latest by others: {others[0].split('|')[0]} ({others[0].split('|')[1]})"
                                if others else ""))
            lines.append("- coordination: " + "; ".join(parts))
    return "\n".join(lines)


# ------------------------------------------------------------------ adapters

def _read_stdin() -> dict:
    try:
        data = sys.stdin.read() if not sys.stdin.isatty() else ""
        return json.loads(data) if data.strip() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in ("guard", "brief"):
        print(__doc__)
        return 2
    mode = argv[1]
    fmt = argv[argv.index("--format") + 1] if "--format" in argv else "text"
    payload = _read_stdin()
    cwd = payload.get("cwd") or (payload.get("workspacePaths") or [None])[0] or os.getcwd()

    if mode == "guard":
        if fmt == "claude":
            if payload.get("tool_name") != "Bash":
                return 0
            command = (payload.get("tool_input") or {}).get("command", "")
        elif fmt == "text":
            command = " ".join(a for a in argv[2:] if a not in ("--format", "text")) or payload.get("command", "")
        else:  # opencode
            command = payload.get("command", "")
        decision, reason = guard(command)
        if fmt == "claude":
            if decision:
                print(json.dumps({"hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": f"[agent-guard] {reason}"}}))
        else:
            print(json.dumps({"decision": decision or "none", "reason": reason}))
        return 0

    text = brief(cwd)
    if fmt == "claude":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart",
                                                 "additionalContext": text}}))
    elif fmt == "agy":
        print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": text}}]}))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except Exception as exc:  # fail open: a broken hook must never block an agent
        print(f"[agent-hook] internal error, ignored: {exc}", file=sys.stderr)
        sys.exit(0)
