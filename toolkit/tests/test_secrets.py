#!/usr/bin/env python3
"""Tests for the shared secret store + API CLIs: python3 toolkit/tests/test_secrets.py
No network: only the store mechanics and the missing-key paths are exercised."""
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TK / "hooks"))
import agent_hook as ah  # noqa: E402

FAKE = "tvly-THIS-IS-A-FAKE-TEST-VALUE-123"
STORE = "~/.config/" + "agent-secrets"  # split so this file is greppable without tripping guards


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / "store"
        self.env = {**os.environ, "AGENT_SECRETS_DIR": str(self.dir)}
        for k in ("TAVILY_API_KEY", "ELEVENLABS_API_KEY"):
            self.env.pop(k, None)

    def tearDown(self):
        self.tmp.cleanup()

    def sec(self, *args, stdin=None):
        return subprocess.run([str(TK / "bin/agent-secret"), *args], input=stdin, env=self.env,
                              capture_output=True, text=True, timeout=20)

    def test_roundtrip_and_permissions(self):
        r = self.sec("set", "TAVILY_API_KEY", stdin=FAKE + "\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(FAKE, r.stdout + r.stderr)
        self.assertEqual(stat.S_IMODE(self.dir.stat().st_mode), 0o700)
        f = self.dir / "TAVILY_API_KEY"
        self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600)
        self.assertEqual(f.read_text(), FAKE)
        lst = self.sec("list").stdout
        self.assertIn("TAVILY_API_KEY", lst)
        self.assertNotIn(FAKE, lst)
        self.assertEqual(self.sec("has", "TAVILY_API_KEY").returncode, 0)
        self.assertNotEqual(self.sec("has", "ELEVENLABS_API_KEY").returncode, 0)
        r = self.sec("exec", "TAVILY_API_KEY", "--", "sh", "-c",
                     'test "$TAVILY_API_KEY" = "' + FAKE + '" && echo injected')
        self.assertEqual(r.stdout.strip(), "injected")
        self.sec("rm", "TAVILY_API_KEY")
        self.assertFalse(f.exists())

    def test_rejects_bad_names_and_empty(self):
        self.assertNotEqual(self.sec("set", "lower_case", stdin="x\n").returncode, 0)
        self.assertNotEqual(self.sec("set", "../ESCAPE", stdin="x\n").returncode, 0)
        self.assertNotEqual(self.sec("set", "EMPTY_ONE", stdin="\n").returncode, 0)
        r = self.sec("exec", "NOT_SET_KEY", "--", "true")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("agent-secret set NOT_SET_KEY", r.stderr)

    def test_cli_missing_key_message(self):
        for cli, name in (("tavily-search", "TAVILY_API_KEY"), ("elevenlabs-tts", "ELEVENLABS_API_KEY")):
            r = subprocess.run([sys.executable, str(TK / "bin" / cli), "hello"], env=self.env,
                               capture_output=True, text=True, timeout=20)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn(f"agent-secret set {name}", r.stderr)


class GuardSecretRules(unittest.TestCase):
    def d(self, cmd):
        with mock.patch.object(ah, "free_gb", return_value=50.0):
            return ah.guard(cmd)[0]

    def test_store_access_denied(self):
        for c in (f"cat {STORE}/TAVILY_API_KEY", f"ls -la {STORE}", f"cp -r {STORE} /tmp/x",
                  f"grep -r tvly {STORE}/", 'cat "$AGENT_SECRETS_DIR/X"'):
            self.assertEqual(self.d(c), "deny", c)

    def test_printing_and_env_dumps_denied(self):
        for c in ("echo $TAVILY_API_KEY", 'printf "%s" "${ELEVENLABS_API_KEY}"', "env", "printenv",
                  "env | grep KEY", "printenv GITHUB_TOKEN", "agent-secret exec TAVILY_API_KEY -- env"):
            self.assertEqual(self.d(c), "deny", c)

    def test_sanctioned_use_allowed(self):
        for c in ("agent-secret list", "agent-secret has TAVILY_API_KEY", 'tavily-search "berlin ladenflächen"',
                  "elevenlabs-tts hallo --out a.mp3",
                  'agent-secret exec TAVILY_API_KEY -- curl -s -H "Authorization: Bearer $TAVILY_API_KEY" https://api.tavily.com',
                  "env FOO=1 python3 x.py", 'echo "done"', "echo $HOME"):
            self.assertIsNone(self.d(c), c)


if __name__ == "__main__":
    unittest.main()
