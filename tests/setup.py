"""Regression checks for partial setups and preserving existing config."""

import importlib.machinery
import importlib.util
import io
import json
import os
from pathlib import Path, PosixPath
import shutil
import subprocess
import sys
import tempfile
import tomllib
import types
import unittest
from unittest import mock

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
        existing = '# Keep these settings\n"service_tier" = "fast"\nmodel = "gpt-6.3-astra"\n[features]\nfast_mode = true\n'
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
        for model in ("gpt-6.2-sol", "gpt-6.3-astra"):  # explicit other choices stay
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

    def _t3_setup(self):
        loader = importlib.machinery.SourceFileLoader("t3_setup_paths", str(SETUP))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        setup = importlib.util.module_from_spec(spec)
        loader.exec_module(setup)
        setup.HOME = self.home
        setup.CONFIG = self.home / ".config"
        return setup

    def _run_t3(self, setup, base, parts, found):
        with mock.patch.object(setup.shutil, "which", side_effect=lambda name: found.get(name)):
            setup.t3("write", str(base), parts)

    def _probe_t3(self, setup, base, parts, found):
        with mock.patch.object(setup.shutil, "which", side_effect=lambda name: found.get(name)):
            with self.assertRaises(SystemExit) as raised:
                setup.t3("probe", str(base), parts)
        self.assertEqual(raised.exception.code, 0)

    def test_t3_missing_binary_path_omitted_and_fresh_found(self):
        setup = self._t3_setup()
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        self._run_t3(setup, base, ["opencode", "grok"], {})
        first = path.read_text()
        self._run_t3(setup, base, ["opencode", "grok"], {})
        self.assertEqual(path.read_text(), first)
        self.assertNotIn('"binaryPath": null', first)
        config = json.loads(first)
        self.assertTrue(config["providerInstances"]["opencode"]["enabled"])
        self.assertNotIn("binaryPath", config["providerInstances"]["opencode"]["config"])
        self.assertFalse(config["providerInstances"]["cursor"]["enabled"])
        self.assertNotIn("binaryPath", config["providerInstances"]["cursor"]["config"])
        self._probe_t3(setup, base, ["opencode", "grok"], {})

        path.unlink()
        found = {"opencode": "/tools/opencode", "grok": "/tools/grok"}
        self._run_t3(setup, base, ["opencode", "grok"], found)
        config = json.loads(path.read_text())
        self.assertEqual(config["providerInstances"]["opencode"]["config"],
                         {"binaryPath": "/tools/opencode"})
        self.assertEqual(config["providerInstances"]["cursor"]["config"],
                         {"binaryPath": "/tools/grok"})

    def test_t3_reinstall_repairs_null_and_when_missing_omits_key(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({
            "providerInstances": {
                "opencode": {"driver": "opencode", "displayName": "Mine", "enabled": False,
                             "config": {"binaryPath": None, "model": "custom"},
                             "usageAccess": "blocked"},
                "cursor": {"driver": "cursor", "enabled": False,
                           "config": {"binaryPath": None}},
                "claudeAgent": {"driver": "claudeAgent", "enabled": True},
            },
            "unrelated": {"keep": True},
        }))
        setup = self._t3_setup()
        found = {"opencode": "/tools/opencode", "grok": "/tools/grok"}
        for _ in range(2):
            self._run_t3(setup, base, ["opencode", "grok"], found)
        self._probe_t3(setup, base, ["opencode", "grok"], found)
        config = json.loads(path.read_text())
        self.assertEqual(config["providerInstances"]["opencode"], {
            "driver": "opencode", "displayName": "Mine", "enabled": False,
            "config": {"binaryPath": "/tools/opencode", "model": "custom"},
            "usageAccess": "blocked",
        })
        self.assertEqual(config["providerInstances"]["cursor"], {
            "driver": "cursor", "enabled": False,
            "config": {"binaryPath": "/tools/grok"},
        })
        self.assertEqual(config["providerInstances"]["claudeAgent"],
                         {"driver": "claudeAgent", "enabled": True})
        self.assertEqual(config["unrelated"], {"keep": True})

        config["providerInstances"]["opencode"]["config"]["binaryPath"] = None
        path.write_text(json.dumps(config))
        self._run_t3(setup, base, ["opencode"], {})
        self._run_t3(setup, base, ["opencode"], {})
        self._probe_t3(setup, base, ["opencode"], {})
        config = json.loads(path.read_text())
        self.assertEqual(config["providerInstances"]["opencode"]["config"], {"model": "custom"})
        self.assertFalse(config["providerInstances"]["opencode"]["enabled"])
        self.assertEqual(config["unrelated"], {"keep": True})

    def test_t3_preserves_custom_binary_paths(self):
        base = self.home / ".t3"
        path = base / "userdata/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({
            "providerInstances": {
                "opencode": {"driver": "opencode", "enabled": True,
                             "config": {"binaryPath": "/custom/bin/opencode"}},
                "cursor": {"driver": "cursor", "enabled": False,
                           "config": {"binaryPath": "C:\\tools\\grok.exe"}},
            },
            "favorites": [{"provider": "codex", "model": "gpt-5.6-luna"}],
        }))
        setup = self._t3_setup()
        found = {"opencode": "/tools/opencode", "grok": "/tools/grok"}
        for _ in range(2):
            self._run_t3(setup, base, ["opencode", "grok"], found)
        self._probe_t3(setup, base, ["opencode", "grok"], found)
        config = json.loads(path.read_text())
        self.assertEqual(config["providerInstances"]["opencode"]["config"],
                         {"binaryPath": "/custom/bin/opencode"})
        self.assertEqual(config["providerInstances"]["cursor"]["config"],
                         {"binaryPath": "C:\\tools\\grok.exe"})
        self.assertFalse(config["providerInstances"]["cursor"]["enabled"])
        self.assertEqual(config["favorites"], [{"provider": "codex", "model": "gpt-5.6-luna"}])


class TmpCleanTest(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]

    def test_units_use_own_cleaner_hourly_with_catch_up(self):
        timer = (self.ROOT / "systemd/t3-tmp-clean.timer").read_text()
        service = (self.ROOT / "systemd/t3-tmp-clean.service").read_text()
        self.assertIn("OnCalendar=hourly\n", timer)
        self.assertIn("Persistent=true\n", timer)
        self.assertNotIn("OnUnitActiveSec", timer)
        self.assertIn("ExecStart=%h/.local/bin/mem-watchdog --clean-tmp\n", service)
        self.assertNotIn("tmpfiles", service)

    def test_watchdog_self_test(self):
        run = subprocess.run([sys.executable, "-I", self.ROOT / "bin/mem-watchdog", "--self-test"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])


class WindowsPortTest(unittest.TestCase):
    ROOT = Path(__file__).resolve().parents[1]

    def _load(self, name, rel):
        path = str(self.ROOT / rel)
        loader = importlib.machinery.SourceFileLoader(name, path)
        spec = importlib.util.spec_from_loader(name, loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        return mod

    def test_windows_setup_quoting_and_statusline_guard(self):
        with tempfile.TemporaryDirectory(prefix="t3 win ") as d:
            home = Path(d)
            setup = self._load("t3_setup_win", "config/setup.py")
            def fake_write(path, contents):
                p = os.path.join(d, *path.relative_to(home).parts)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as fh:
                    fh.write(contents)
            with mock.patch.object(setup, "HOME", home), \
                 mock.patch.object(setup, "AGENT", home / ".local/bin/agent-usage.cmd"), \
                 mock.patch.object(setup, "Path", PosixPath), \
                 mock.patch.object(setup, "write", side_effect=fake_write), \
                 mock.patch("os.name", "nt"), \
                 mock.patch.object(shutil, "which", return_value=None):
                setup.claude(".claude-max", ["agent-usage", "ponytail"])
                cfg = json.loads((home / ".claude-max/settings.json").read_text())
                cmd = cfg["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
                self.assertIn('agent-usage.cmd" --hook claude', cmd)
                self.assertNotIn("'", cmd)
                self.assertTrue(cmd.startswith('"'))
                self.assertNotIn("statusLine", cfg)

                setup.codex()
                codex_cfg = json.loads((home / ".codex/hooks.json").read_text())
                codex_cmd = codex_cfg["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
                self.assertIn('agent-usage.cmd" --hook codex', codex_cmd)
                self.assertNotIn("'", codex_cmd)

            with mock.patch.object(setup, "HOME", home), \
                 mock.patch.object(setup, "AGENT", home / ".local/bin/agent-usage.cmd"), \
                 mock.patch.object(setup, "Path", PosixPath), \
                 mock.patch.object(setup, "write", side_effect=fake_write), \
                 mock.patch("os.name", "nt"), \
                 mock.patch.object(shutil, "which", return_value="C:\\Git\\bin\\bash.exe"):
                setup.claude(".claude-max", ["ponytail"])
                cfg = json.loads((home / ".claude-max/settings.json").read_text())
                self.assertIn("statusLine", cfg)
                self.assertNotIn("'", cfg["statusLine"]["command"])

    def test_windows_hook_is_not_duplicated_on_reinstall(self):
        with tempfile.TemporaryDirectory(prefix="t3 win ") as d:
            home = Path(d)
            setup = self._load("t3_setup_win_hook", "config/setup.py")
            def fake_write(path, contents):
                p = os.path.join(d, *path.relative_to(home).parts)
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w") as fh:
                    fh.write(contents)
            with mock.patch.object(setup, "HOME", home), \
                 mock.patch.object(setup, "AGENT", home / ".local/bin/agent-usage.cmd"), \
                 mock.patch.object(setup, "Path", PosixPath), \
                 mock.patch.object(setup, "write", side_effect=fake_write), \
                 mock.patch("os.name", "nt"):
                for _ in range(2):
                    setup.claude(".claude-max", ["agent-usage"])
                    setup.codex()
                for rel, name in ((".claude-max/settings.json", "claude"), (".codex/hooks.json", "codex")):
                    entries = json.loads((home / rel).read_text())["hooks"]["PostToolUse"]
                    commands = [item["command"] for entry in entries for item in entry["hooks"]
                                if "agent-usage" in item["command"]]
                    self.assertEqual(len(commands), 1, rel)
                    self.assertIn(f'agent-usage.cmd" --hook {name}', commands[0])

    def test_windows_agent_usage_t3_running_and_lock(self):
        au = self._load("t3_agent_usage_win", "bin/agent-usage")
        with mock.patch("os.name", "nt"):
            with mock.patch.object(subprocess, "run", return_value=types.SimpleNamespace(
                    returncode=0, stdout='"T3 Code.exe","42","Console","1","50,000 K"\n')):
                self.assertTrue(au.t3_running())
            with mock.patch.object(subprocess, "run", return_value=types.SimpleNamespace(
                    returncode=0, stdout='"notepad.exe","42","Console","1","5,000 K"\n')):
                self.assertFalse(au.t3_running())
                with mock.patch.object(au, "read_watch_state", side_effect=AssertionError("should exit early")):
                    au.watchdog(if_t3_running=True)

        locks = []
        fake_msvcrt = types.SimpleNamespace(
            LK_LOCK=1, LK_NBLCK=2,
            locking=lambda fd, mode, nbytes: locks.append((fd, mode, nbytes)),
        )
        with tempfile.TemporaryFile("w+") as fh, \
             mock.patch.object(au, "fcntl", None), \
             mock.patch.object(au, "msvcrt", fake_msvcrt):
            au._lock_file(fh, nonblocking=True)
            self.assertEqual(locks, [(fh.fileno(), 2, 1)])

    def test_windows_task_scratch_exits_cleanly(self):
        with mock.patch.dict(sys.modules, {"fcntl": None}):
            ts = self._load("t3_task_scratch_win", "bin/task-scratch")
        self.assertIsNone(ts.fcntl)
        err = io.StringIO()
        with mock.patch("os.name", "nt"), \
             mock.patch.object(sys, "argv", ["task-scratch", "clean", "abc"]), \
             mock.patch.object(sys, "stderr", err):
            rc = ts.main()
        self.assertEqual(rc, 1)
        self.assertIn("Linux-only", err.getvalue())


if __name__ == "__main__":
    unittest.main()
