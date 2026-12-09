"""Regression checks for partial setups and preserving existing config."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import unittest

SETUP = Path(__file__).resolve().parents[1] / "config/setup.py"


class SetupTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.env = {
            "HOME": str(self.home),
            "PATH": os.environ["PATH"],
        }

    def run_setup(self, *args):
        return subprocess.run([sys.executable, "-I", SETUP, *args], env=self.env, check=True)

    def test_t3_partial_setup_keeps_manually_configured_mcp(self):
        path = self.home / ".t3/userdata/settings.json"
        path.parent.mkdir(parents=True)
        existing = {"transport": {"headers": [{"name": "local", "value": "fixture"}]}}
        path.write_text(json.dumps({"mcpServers": {"context7": existing}}))

        for _ in range(2):
            self.run_setup("t3", "write", str(self.home / ".t3"), "claude-pro")
        config = json.loads(path.read_text())
        self.assertEqual(config["mcpServers"], {"context7": existing})
        self.assertEqual(list(config["providerInstances"]), ["claude_pro"])
        self.assertNotIn("defaultModelSelection", config)
        self.assertEqual(config["providerInstances"]["claude_pro"]["config"]["homePath"], "~/.claude-pro")
        self.run_setup("t3", "probe", str(self.home / ".t3"), "claude-pro")

    def test_existing_claude_settings_and_hooks_survive(self):
        path = self.home / ".claude-pro/settings.json"
        path.parent.mkdir()
        user_hook = {"hooks": [{"type": "command", "command": "custom-hook"}]}
        path.write_text(json.dumps({"env": {"CUSTOM": "local"}, "hooks": {"PostToolUse": [user_hook]}}))

        for _ in range(2):
            self.run_setup("claude", ".claude-pro", "agent-usage")
        config = json.loads(path.read_text())
        self.assertEqual(config["env"], {"CUSTOM": "local"})
        self.assertEqual(config["advisorModel"], "opus")
        hooks = config["hooks"]["PostToolUse"]
        self.assertEqual(len(hooks), 2)
        self.assertEqual(hooks[0], user_hook)
        self.assertIn("agent-usage --hook claude", hooks[1]["hooks"][0]["command"])

    def test_pro_only_rotation_without_teamclaude(self):
        self.run_setup("providers", str(self.home / "rules.json"), "claude-pro", "agent-usage")
        config = json.loads((self.home / ".config/agent-usage/providers.json").read_text())
        claude, = config["providers"]
        self.assertEqual(claude["t3"]["instanceId"], "claude_pro")
        self.assertEqual(claude["usage"], {"type": "none"})

    def test_codex_defaults_on_clean_home(self):
        self.run_setup("codex-defaults", "write")
        path = self.home / ".codex/config.toml"
        self.assertEqual(tomllib.loads(path.read_text()), {
            "model": "gpt-5.6-luna",
            "model_reasoning_effort": "low",
            "service_tier": "default",
        })
        self.run_setup("codex-defaults", "probe")

    def test_codex_defaults_preserve_existing_toml_and_custom_home(self):
        path = self.home / "custom-codex/config.toml"
        self.env["CODEX_HOME"] = str(path.parent)
        path.parent.mkdir()
        existing = '# Keep these settings\n"service_tier" = "fast"\nmodel = "gpt-6.2-astra"\n[features]\nfast_mode = true\n'
        path.write_text(existing)
        for _ in range(2):
            self.run_setup("codex-defaults", "write")
        self.assertEqual(path.read_text(), 'model_reasoning_effort = "low"\n\n' + existing)
        self.run_setup("codex-defaults", "probe")

    def test_codex_migrates_retired_default_but_keeps_gpt56_luna(self):
        path = self.home / ".codex/config.toml"
        path.parent.mkdir()
        old = 'model = "gpt-6-luna" # old default\nmodel_reasoning_effort = "low"\nservice_tier = "default"\n'
        path.write_text(old)
        self.run_setup("codex-defaults", "write")
        self.assertEqual(path.read_text(), old.replace("gpt-6-luna", "gpt-5.6-luna"))
        for model in ("gpt-6.2-sol", "gpt-6.2-astra"):  # explicit other choices stay
            path.write_text(old.replace("gpt-6-luna", model))
            self.run_setup("codex-defaults", "write")
            self.assertEqual(path.read_text(), old.replace("gpt-6-luna", model))
        path.write_text(old.replace("gpt-6-luna", "gpt-5.6-luna"))
        self.run_setup("codex-defaults", "write")
        self.assertEqual(path.read_text(), old.replace("gpt-6-luna", "gpt-5.6-luna"))

    def test_t3_replaces_gpt6_luna_and_preserves_explicit_choices(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        self.run_setup("t3", "write", str(base), "codex")
        config = json.loads(path.read_text())
        self.assertEqual(config["defaultModelSelection"], {
            "instanceId": "codex", "model": "gpt-5.6-luna",
            "options": [{"id": "reasoningEffort", "value": "low"}],
        })
        self.assertEqual(config["providerModelPreferences"]["codex"]["hiddenModels"], ["gpt-6-luna"])
        old = {**config, "defaultModelSelection": {"instanceId": "codex", "model": "gpt-6-luna"}}
        old["favorites"] = [*config["favorites"], {"provider": "codex", "model": "gpt-6-luna"}]
        path.write_text(json.dumps(old))
        self.run_setup("t3", "write", str(base), "codex")
        self.assertEqual(json.loads(path.read_text()), config)
        config["defaultModelSelection"] = {"instanceId": "codex", "model": "gpt-6.2-sol"}
        path.write_text(json.dumps(config))
        self.run_setup("t3", "write", str(base), "codex")
        self.assertEqual(json.loads(path.read_text()), config)


if __name__ == "__main__":
    unittest.main()
