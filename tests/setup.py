"""Regression checks for partial setups and preserving existing config."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
import re
import shutil
import time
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
        self.assertEqual(config["defaultModelSelection"]["instanceId"], "claude_pro")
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

    def test_providers_migrate_managed_neon_medium_and_keep_custom_routes(self):
        path = self.home / ".config/agent-usage/providers.json"
        path.parent.mkdir(parents=True)
        sibling = {"name": "antigravity-claude", "t3": {
            "instanceId": "antigravity", "model": "claude-opus-5-5", "options": {"thought_level": "high"}}}

        def migrate(t3):
            path.write_text(json.dumps({"providers": [{"name": "antigravity", "t3": t3}, sibling]}))
            for _ in range(2):  # install.sh runs setup twice; the migration must stay idempotent
                self.run_setup("providers", str(self.home / "rules.json"), "antigravity")
            return json.loads(path.read_text())["providers"]

        managed = migrate({"instanceId": "antigravity", "model": "gemini-4-neon",
                           "options": {"thought_level": "medium"}})
        self.assertEqual(managed[0]["t3"], {"instanceId": "antigravity", "model": "gemini-4-hydrogen",
                                            "options": {"thought_level": "medium"}})
        self.assertEqual(managed[1]["t3"], sibling["t3"])  # an ordinary sibling is left alone
        for custom in ({"instanceId": "antigravity", "model": "gemini-4-neon", "options": {"thought_level": "high"}},
                       {"instanceId": "antigravity", "model": "gemini-4-carbon"}):
            with self.subTest(model=custom["model"], options=custom.get("options")):
                kept = migrate(custom)
                self.assertEqual(kept[0]["t3"], custom)  # only the previous managed default migrates
                self.assertEqual(kept[1]["t3"], sibling["t3"])
        path.unlink()
        self.run_setup("providers", str(self.home / "rules.json"), "antigravity")
        self.assertEqual(json.loads(path.read_text())["providers"][0]["t3"], managed[0]["t3"])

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

    def test_claude_profiles_get_opus_advisor_but_keep_custom_one(self):
        for directory in (".claude", ".claude-max", ".claude-pro"):
            self.run_setup("claude", directory)
            self.assertEqual(json.loads((self.home / directory / "settings.json").read_text())["advisorModel"], "opus")
        path = self.home / ".claude-pro/settings.json"
        path.write_text(json.dumps({"advisorModel": "sonnet"}))
        self.run_setup("claude", ".claude-pro", "agent-usage")
        config = json.loads(path.read_text())
        self.assertEqual(config["advisorModel"], "sonnet")
        # Advisor is a built-in setting: setup adds no extra hooks for it.
        self.assertEqual(len(config["hooks"]["PostToolUse"]), 1)

    def test_t3_prefers_claude_sonnet_medium_with_codex_fallback(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        sonnet = {"model": "claude-sonnet-5-5", "options": [{"id": "effort", "value": "medium"}]}
        luna = {"instanceId": "codex", "model": "gpt-5.6-luna", "options": [{"id": "reasoningEffort", "value": "low"}]}
        self.run_setup("t3", "write", str(base), "codex", "claude-max")
        self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], {"instanceId": "claudeAgent", **sonnet})
        self.assertNotIn("claudeDefaultModelSelection", json.loads(path.read_text()))
        path.unlink()
        self.run_setup("t3", "write", str(base), "codex")  # Claude not selected
        self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], luna)
        # Earlier managed Luna defaults move to Claude once it is selected; other choices stay.
        self.run_setup("t3", "write", str(base), "codex", "claude-max")
        self.assertEqual(json.loads(path.read_text())["defaultModelSelection"]["instanceId"], "claudeAgent")
        for keep in ({"instanceId": "codex", "model": "gpt-5.6-luna", "options": [{"id": "reasoningEffort", "value": "high"}]},
                     {"instanceId": "codex", "model": "gpt-6.2-sol"},
                     {"instanceId": "claudeAgent", "model": "claude-opus-5-5"}):
            config = json.loads(path.read_text())
            config["defaultModelSelection"] = keep
            path.write_text(json.dumps(config))
            self.run_setup("t3", "write", str(base), "codex", "claude-max")
            self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], keep)

    def test_t3_disabled_claude_uses_enabled_pro_then_codex(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        sonnet = {"model": "claude-sonnet-5-5", "options": [{"id": "effort", "value": "medium"}]}
        luna = {"instanceId": "codex", "model": "gpt-5.6-luna", "options": [{"id": "reasoningEffort", "value": "low"}]}
        self.run_setup("t3", "write", str(base), "claude-max", "claude-pro", "codex")
        config = json.loads(path.read_text())
        self.assertEqual(config["defaultModelSelection"], {"instanceId": "claudeAgent", **sonnet})
        config["providerInstances"]["claudeAgent"]["enabled"] = False
        path.write_text(json.dumps(config))
        self.run_setup("t3", "write", str(base), "claude-max", "codex")
        self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], {"instanceId": "claude_pro", **sonnet})
        config = json.loads(path.read_text())
        config["providerInstances"]["claude_pro"]["enabled"] = False
        path.write_text(json.dumps(config))
        self.run_setup("t3", "write", str(base), "claude-max", "codex")
        self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], luna)

    def test_t3_null_or_invalid_default_and_unrelated_parts(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        path.parent.mkdir(parents=True)
        for value in (None, "claude-sonnet-5-5"):
            path.write_text(json.dumps({"defaultModelSelection": value}))
            self.run_setup("t3", "write", str(base), "serena")
            self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], value)
            self.run_setup("t3", "write", str(base), "codex")
            self.assertEqual(json.loads(path.read_text())["defaultModelSelection"], {
                "instanceId": "codex", "model": "gpt-5.6-luna",
                "options": [{"id": "reasoningEffort", "value": "low"}],
            })

    def test_t3_partial_install_sets_default_only_for_selected_models(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        self.run_setup("t3", "write", str(base), "antigravity", "serena")
        self.assertNotIn("defaultModelSelection", json.loads(path.read_text()))
        self.run_setup("t3", "write", str(base), "claude-pro")
        selection = json.loads(path.read_text())["defaultModelSelection"]
        self.assertEqual(selection, {
            "instanceId": "claude_pro", "model": "claude-sonnet-5-5",
            "options": [{"id": "effort", "value": "medium"}],
        })
        self.run_setup("t3", "probe", str(base), "antigravity", "claude-pro", "serena")


class TmpCleanTest(unittest.TestCase):
    CONF = Path(__file__).resolve().parents[1] / "config/t3-tmp-clean.conf"

    def test_rules_and_cleaning_in_temporary_root(self):
        rules = [l.split() for l in self.CONF.read_text().splitlines() if l and not l.startswith("#")]
        self.assertEqual({r[1]: r[5] for r in rules}, {
            "/tmp/node-compile-cache": "1d", "/tmp/tsx-*": "1d", "/tmp/opencode": "3d",
            "/tmp/.pnpm-store": "3d", "/tmp/claude-*/": "3d"})
        self.assertTrue(all(r[0] == "e" for r in rules))
        if not shutil.which("systemd-tmpfiles"):
            self.skipTest("systemd-tmpfiles missing")
        with tempfile.TemporaryDirectory() as root:
            tmp = Path(root) / "tmp"
            old = ["node-compile-cache/f", "tsx-1/f", "opencode/f", ".pnpm-store/f", "claude-a/s/f", "rr-1/f"]
            for rel in old:
                (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
                (tmp / rel).touch()
            time.sleep(2)
            (tmp / "tsx-1/new").touch()
            conf = Path(root) / "t.conf"  # copy of the real rules with ages shortened to seconds
            conf.write_text(re.sub(r"\b\d+d$", "2s", self.CONF.read_text(), flags=re.M))
            subprocess.run(["systemd-tmpfiles", "--clean", f"--root={root}", conf], check=True)
            left = sorted(str(p.relative_to(tmp)) for p in tmp.rglob("*") if p.is_file())
            self.assertEqual(left, ["rr-1/f", "tsx-1/new"])


if __name__ == "__main__":
    unittest.main()
