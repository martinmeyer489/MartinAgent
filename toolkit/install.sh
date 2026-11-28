#!/usr/bin/env bash
# Agent toolkit installer — one shared setup for every coding agent on this host.
#
#   toolkit/install.sh            install/refresh everything (idempotent, seconds)
#   toolkit/install.sh --tools    also (re)build the Playwright + Graphify images
#   toolkit/install.sh --check    verify the installation, change nothing
#
# Wires the same rules, skills, hooks and tools into Claude Code, Antigravity (agy),
# OpenCode and Devin (+ the generic ~/.agents/skills location):
#
#   ~/.agent-toolkit          -> this directory (symlink: edits in the repo are live)
#   ~/.local/bin              playwright, graphify, graphify-python, agent-brief,
#                             agent-secret, tavily-search, elevenlabs-tts
#   ~/.config/agent-secrets   shared API-key store (700; values only via agent-secret set)
#   skills/*                  -> each agent's skills dir (copied)
#   AGENTS.md (host rules)    Claude: @import in ~/.claude/CLAUDE.md
#                             OpenCode: managed block in ~/.config/opencode/AGENTS.md
#                             Antigravity: ~/.gemini/config/rules/agent-toolkit.md
#   hooks/agent_hook.py       Claude: PreToolUse(Bash) guard + SessionStart brief
#                             Antigravity: SessionStart brief (~/.gemini/config/hooks.json)
#                             OpenCode: plugin ~/.config/opencode/plugins/agent-toolkit.js
set -euo pipefail
TK="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
LINK="$HOME/.agent-toolkit"
BIN="$HOME/.local/bin"
SKILL_DIRS=("$HOME/.claude/skills" "$HOME/.config/opencode/skills" "$HOME/.config/devin/skills"
            "$HOME/.gemini/config/skills" "$HOME/.agents/skills")
SECRETS="${AGENT_SECRETS_DIR:-$HOME/.config/agent-secrets}"
MODE="${1:-install}"

check() {
  local ok=0 f
  t() { if eval "$2" >/dev/null 2>&1; then echo "  ok    $1"; else echo "  FAIL  $1"; ok=1; fi; }
  echo "agent toolkit check:"
  t "~/.agent-toolkit -> $TK"                 "[ \"\$(readlink -f '$LINK')\" = '$TK' ]"
  for f in playwright graphify graphify-python agent-brief agent-secret tavily-search elevenlabs-tts; do t "command $f on PATH" "command -v $f"; done
  t "secret store private (700)"              "[ \"\$(stat -c %a '$SECRETS')\" = 700 ]"
  t "Claude cannot Read the secret store"     "grep -q 'Read(~/.config/agent-secrets/\*\*)' '$HOME/.claude/settings.json'"
  t "secrets tests"                           "python3 '$TK/tests/test_secrets.py'"
  t "playwright-server running"               "[ \"\$(docker inspect -f '{{.State.Status}}' playwright-server)\" = running ]"
  t "graphify image"                          "docker image inspect graphify-runtime:0.9.113"
  for d in "${SKILL_DIRS[@]}"; do t "skills in ${d/#$HOME/~}" "[ -f '$d/browser-check/SKILL.md' ] && [ -f '$d/multi-agent-coordination/SKILL.md' ]"; done
  t "Claude rules import"                     "grep -q '@~/.agent-toolkit/AGENTS.md' '$HOME/.claude/CLAUDE.md'"
  t "Claude hooks (guard + brief)"            "grep -q 'guard --format claude' '$HOME/.claude/settings.json' && grep -q 'brief --format claude' '$HOME/.claude/settings.json'"
  t "OpenCode rules block"                    "grep -q 'agent-toolkit:start' '$HOME/.config/opencode/AGENTS.md'"
  t "OpenCode guard plugin"                   "[ -f '$HOME/.config/opencode/plugins/agent-toolkit.js' ]"
  t "Antigravity rule"                        "[ -f '$HOME/.gemini/config/rules/agent-toolkit.md' ]"
  t "Antigravity SessionStart hook"           "grep -q agent_hook.py '$HOME/.gemini/config/hooks.json'"
  t "hook tests"                              "python3 '$TK/tests/test_agent_hook.py'"
  return $ok
}
[ "$MODE" = "--check" ] && { check; exit $?; }

echo "==> root link ~/.agent-toolkit"
ln -sfn "$TK" "$LINK"

echo "==> commands in ~/.local/bin"
mkdir -p "$BIN"
install -m 755 "$TK/tools/playwright/playwright" "$BIN/playwright"
install -m 755 "$TK/tools/graphify/graphify-python" "$BIN/graphify-python"
printf '#!%s\n%s\n' "$BIN/graphify-python" "# Shared Graphify CLI (Docker-backed) — docs: ~/GRAPHIFY.md
import sys
from graphify.__main__ import main
if __name__ == '__main__':
    sys.argv[0] = 'graphify'
    sys.exit(main())" > "$BIN/graphify"
chmod 755 "$BIN/graphify"
for c in agent-brief agent-secret tavily-search elevenlabs-tts; do ln -sfn "$LINK/bin/$c" "$BIN/$c"; done
mkdir -p "$SECRETS" && chmod 700 "$SECRETS"   # shared secret store (agent-secret set NAME)
cp "$TK/tools/playwright/README.md" "$HOME/PLAYWRIGHT.md"
cp "$TK/tools/graphify/README.md" "$HOME/GRAPHIFY.md"

if [ "$MODE" = "--tools" ]; then
  echo "==> (re)building shared tools"
  "$TK/tools/playwright/install.sh"
  "$TK/tools/graphify/install.sh"
fi

echo "==> skills -> every agent"
for d in "${SKILL_DIRS[@]}"; do
  mkdir -p "$d"
  for s in "$TK"/skills/*/; do
    n=$(basename "$s"); rm -rf "${d:?}/$n"; cp -r "$s" "$d/$n"
  done
done

echo "==> rules + hooks"
python3 - "$TK" <<'PY'
import json, re, sys
from pathlib import Path
tk = Path(sys.argv[1]); home = Path.home()
rules = (tk / "AGENTS.md").read_text()
START, END = "<!-- agent-toolkit:start (managed by MartinAgent toolkit/install.sh) -->", "<!-- agent-toolkit:end -->"

def managed_block(path: Path, body: str, drop_headings=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    s = path.read_text() if path.exists() else ""
    s = re.sub(re.escape(START) + r".*?" + re.escape(END) + r"\n?", "", s, flags=re.S)
    for h in drop_headings:  # pointer sections written by earlier one-off installs
        s = re.sub(rf"\n*^## {re.escape(h)}\n.*?(?=^#|\Z)", "\n", s, flags=re.S | re.M)
    s = s.rstrip() + ("\n\n" if s.strip() else "") + f"{START}\n{body.rstrip()}\n{END}\n"
    path.write_text(s)

old = ("Browser automation", "Code knowledge graph")
# Claude Code: import the canonical file (stays live with the repo)
managed_block(home / ".claude/CLAUDE.md", "@~/.agent-toolkit/AGENTS.md", old)
# OpenCode: no imports in AGENTS.md -> inline copy
managed_block(home / ".config/opencode/AGENTS.md", rules, old)
# Antigravity: always-on global rule
agy = home / ".gemini/config/rules/agent-toolkit.md"
agy.parent.mkdir(parents=True, exist_ok=True)
agy.write_text("---\ntrigger: always_on\ndescription: Host rules for every coding agent (MartinAgent toolkit)\n---\n\n" + rules)

hook = "python3 \"$HOME/.agent-toolkit/hooks/agent_hook.py\""
# Claude Code settings.json: replace our entries, keep everything else
sp = home / ".claude/settings.json"
st = json.loads(sp.read_text()) if sp.exists() else {}
hooks = st.setdefault("hooks", {})
def put(event, entry):
    lst = [e for e in hooks.get(event, []) if "agent_hook.py" not in json.dumps(e)]
    hooks[event] = lst + [entry]
put("PreToolUse", {"matcher": "Bash", "hooks": [{"type": "command", "command": f"{hook} guard --format claude", "timeout": 10}]})
put("SessionStart", {"hooks": [{"type": "command", "command": f"{hook} brief --format claude", "timeout": 15}]})
# Claude's Read/Edit/Write tools are not shell commands, so the guard can't see them:
# keep them out of the secret store with permission deny rules
perms = st.setdefault("permissions", {})
deny = [r for r in perms.get("deny", []) if "agent-secrets" not in r]
perms["deny"] = deny + [f"{t}(~/.config/agent-secrets/**)" for t in ("Read", "Edit", "Write")]
sp.write_text(json.dumps(st, indent=2) + "\n")

# Antigravity hooks.json: SessionStart brief only (see agent_hook.py for why no guard)
hp = home / ".gemini/config/hooks.json"
hj = json.loads(hp.read_text()) if hp.exists() else {}
hj["agent-toolkit"] = {"SessionStart": [{"type": "command", "command": f"{hook} brief --format agy", "timeout": 15}]}
hp.write_text(json.dumps(hj, indent=2) + "\n")
PY
mkdir -p "$HOME/.config/opencode/plugins"
cp "$TK/hooks/opencode/agent-toolkit.js" "$HOME/.config/opencode/plugins/agent-toolkit.js"

echo
check
