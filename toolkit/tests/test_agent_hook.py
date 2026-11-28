#!/usr/bin/env python3
"""Tests for hooks/agent_hook.py: python3 toolkit/tests/test_agent_hook.py"""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

HOOK = Path(__file__).resolve().parents[1] / "hooks" / "agent_hook.py"
sys.path.insert(0, str(HOOK.parent))
import agent_hook as ah  # noqa: E402


def run(mode, fmt, payload):
    r = subprocess.run([sys.executable, str(HOOK), mode, "--format", fmt],
                       input=json.dumps(payload), capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


class GuardRules(unittest.TestCase):
    def d(self, cmd):
        with mock.patch.object(ah, "free_gb", return_value=50.0):
            return ah.guard(cmd)[0]

    def test_duplicate_installs_denied(self):
        for c in ("pip install playwright", "pip3 install -q playwright==1.49",
                  "npx playwright install chromium", "npx -y playwright@1.49 install --with-deps",
                  "npm i -D playwright", "uv tool install graphifyy", "pipx install graphifyy",
                  "cd x && playwright install"):
            self.assertEqual(self.d(c), "deny", c)

    def test_normal_use_allowed(self):
        for c in ("playwright screenshot http://127.0.0.1:8095 a.png", "playwright python check.py",
                  "graphify update .", "graphify query 'x'", "pip install requests",
                  "git status", "grep -r playwright docs/", "docker ps"):
            self.assertIsNone(self.d(c), c)

    def test_risky_infra_asks(self):
        for c in ("cd ~/paperclip && docker compose stop", "docker stop paperclip-paperclip-1",
                  "docker system prune -af", "docker builder prune", "rm -rf ~", "rm -rf /home/martin/"):
            self.assertEqual(self.d(c), "ask", c)
        self.assertIsNone(self.d("AGENT_GUARD_OK=1 docker builder prune"))
        self.assertIsNone(self.d("rm -rf ~/tmp/build"))

    def test_override_never_unlocks_deny(self):
        self.assertEqual(self.d("AGENT_GUARD_OK=1 pip install playwright"), "deny")

    def test_low_disk_asks_for_heavy_only(self):
        with mock.patch.object(ah, "free_gb", return_value=0.4):
            self.assertEqual(ah.guard("docker build -t x .")[0], "ask")
            self.assertEqual(ah.guard("git clone https://example.com/r.git")[0], "ask")
            self.assertIsNone(ah.guard("ls -la")[0])


class Adapters(unittest.TestCase):
    def test_claude_guard_deny_json(self):
        out = json.loads(run("guard", "claude", {"tool_name": "Bash",
                                                 "tool_input": {"command": "pip install playwright"}}))
        h = out["hookSpecificOutput"]
        self.assertEqual((h["hookEventName"], h["permissionDecision"]), ("PreToolUse", "deny"))

    def test_claude_guard_silent_when_fine(self):
        self.assertEqual(run("guard", "claude", {"tool_name": "Bash", "tool_input": {"command": "ls"}}), "")
        self.assertEqual(run("guard", "claude", {"tool_name": "Read", "tool_input": {}}), "")

    def test_opencode_guard(self):
        self.assertEqual(json.loads(run("guard", "opencode", {"command": "uv tool install graphifyy"}))["decision"], "deny")
        self.assertEqual(json.loads(run("guard", "opencode", {"command": "ls"}))["decision"], "none")

    def test_briefs(self):
        c = json.loads(run("brief", "claude", {"cwd": str(HOOK.parents[2])}))
        self.assertIn("Host brief", c["hookSpecificOutput"]["additionalContext"])
        a = json.loads(run("brief", "agy", {"workspacePaths": [str(HOOK.parents[2])]}))
        self.assertIn("resources:", a["injectSteps"][0]["systemMessage"]["systemMessage"])

    def test_fail_open_on_garbage(self):
        r = subprocess.run([sys.executable, str(HOOK), "guard", "--format", "claude"],
                           input="{not json", capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
