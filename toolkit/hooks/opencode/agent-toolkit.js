// Agent toolkit guard for OpenCode: runs the shared hooks/agent_hook.py before
// every shell command and blocks "deny"/"ask" decisions by throwing (OpenCode's
// documented way to stop a tool call). Fails open on any error.
// Source of truth: MartinAgent repo, toolkit/hooks/ (installed by toolkit/install.sh).
import { spawnSync } from "node:child_process";
import { homedir } from "node:os";
import { join } from "node:path";

const HOOK = join(homedir(), ".agent-toolkit", "hooks", "agent_hook.py");

// the shared secret store is off limits for direct reads (use the tool CLIs)
function checkPath(path) {
  if (typeof path === "string" && path.includes(".config/agent-secrets")) {
    throw new Error("[agent-guard] Never read the secret store directly; use tavily-search, " +
      "elevenlabs-tts or `agent-secret exec NAME -- cmd` (skill: secrets).");
  }
}

function check(command, cwd) {
  if (typeof command !== "string" || !command.trim()) return;
  let res;
  try {
    const r = spawnSync("python3", [HOOK, "guard", "--format", "opencode"], {
      input: JSON.stringify({ command, cwd }), encoding: "utf8", timeout: 10000,
    });
    if (r.status !== 0 || !r.stdout) return;
    res = JSON.parse(r.stdout);
  } catch {
    return; // fail open
  }
  if (res.decision === "deny" || res.decision === "ask") {
    throw new Error(`[agent-guard] ${res.reason}`);
  }
}

export default {
  id: "agent-toolkit-guard",

  // newer plugin API
  async setup(ctx) {
    await ctx.tool.hook("execute.before", (event) => {
      if (event.tool === "read" || event.tool === "edit" || event.tool === "write") checkPath(event.input?.filePath ?? event.input?.path);
      if (event.tool !== "shell") return;
      check(event.input?.command, ctx.location?.directory);
    });
  },

  // classic plugin API
  async server({ directory }) {
    return {
      "tool.execute.before": async (input, output) => {
        if (input.tool === "read" || input.tool === "edit" || input.tool === "write") checkPath(output.args?.filePath ?? output.args?.path);
        if (input.tool !== "bash") return;
        check(output.args?.command, directory);
      },
    };
  },
};
