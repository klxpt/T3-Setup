"""CLI checks for `agent-usage --route` reviews, run against a temporary HOME and config (no live providers)."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BIN = Path(__file__).resolve().parents[1] / "bin/agent-usage"


def provider(name, instance, model, app=None, **extra):
    return {"name": name, "app": app or name, "usage": {"type": "none"},
            "t3": {"instanceId": instance, "model": model}, **extra}


# The two Antigravity pools have distinct T3 instance ids but are one app, as on the VPS.
PROVIDERS = [
    provider("claude", "claudeAgent", "claude-sonnet-5-5"),
    provider("claude-legacy", "claudeAgent", "claude-opus-5-5", enabled=False),
    provider("codex", "codex", "gpt-5.6-luna"),
    provider("codex-legacy", "codex", "openai/gpt-6-luna"),  # blocked model, still a known author
    provider("antigravity", "antigravity-gemini", "gemini-4-neon", app="Antigravity"),
    provider("antigravity-claude", "antigravity-claude", "claude-opus-5-5", app="Antigravity"),
    provider("opencode-free", "opencode", "opencode/deepseek-v4.1-flash-free", last_resort=True),
    provider("opencode", "opencode", "opencode-go/glm-5.3", last_resort=True),
]


class RouteCli(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cfg = Path(tmp.name) / "p.json"
        self.home = tmp.name
        self.write(PROVIDERS)

    def write(self, providers):
        self.cfg.write_text(json.dumps({"providers": providers}))

    def cli(self, *args):
        env = {"PATH": os.environ["PATH"], "HOME": self.home, "AGENT_USAGE_CONFIG": str(self.cfg)}
        return subprocess.run([sys.executable, "-I", BIN, *args], capture_output=True, text=True, env=env)

    def review(self, skip, fam, task="review"):
        return self.cli("--route", task, "--skip", skip, "--not", fam)

    def test_required_and_unknown_args_fail(self):
        for args in (("--route", "review"), ("--route", "review", "--not", "claude"), ("--route", "second-review", "--skip", "claude")):
            self.assertTrue(self.cli(*args).returncode)
        for skip, fam in (("nope", "claude"), ("claudeANY", "claude"), ("claude", "gptx"), ("claude,", "claude")):
            self.assertTrue(self.review(skip, fam).returncode, (skip, fam))

    def test_instance_alias_and_two_authors(self):
        ok = json.loads(self.review("claudeAgent", "claude").stdout)
        self.assertNotEqual(ok["provider"], "claude")
        both = json.loads(self.review("claude,codex", "claude,gpt").stdout)
        self.assertEqual(both["provider"], "antigravity")

    def test_cross_pool_authors_are_excluded(self):
        # antigravity-claude wrote it: Antigravity's Gemini shares its driver, so only Codex is left
        r = json.loads(self.review("antigravity-claude", "claude").stdout)
        self.assertEqual(r["provider"], "codex")
        self.assertTrue(self.review("antigravity-claude,codex", "claude,gpt").returncode)
        # opencode-free wrote it: Go OpenCode is the same driver (never a review route here, second-review checks it)
        sr = json.loads(self.review("opencode-free", "other", "second-review").stdout)
        self.assertNotIn(sr["provider"], ("opencode", "opencode-free"))

    def test_no_slot_left_fails(self):
        self.assertTrue(self.review("claude,codex,antigravity,antigravity-claude", "claude,gpt,gemini").returncode)
        self.assertTrue(self.review("codex", "claude,gemini").returncode)  # no soft family fallback

    def test_disabled_or_blocked_author_still_excludes_its_driver(self):
        # an author since disabled (claude-legacy) must still keep Claude out of the reviewer pool
        self.assertEqual(json.loads(self.review("claude-legacy", "claude").stdout)["provider"], "codex")
        # a blocked-model author (codex-legacy) must still keep Codex out; either independent fallback is fine
        self.assertIn(json.loads(self.review("codex-legacy", "gpt").stdout)["provider"], ("claude", "antigravity"))

    def test_other_route_skip_is_validated(self):
        for bad in ("nope", "claudeANY", "claude,"):
            self.assertTrue(self.cli("--route", "build", "--skip", bad).returncode, bad)
        self.assertNotEqual(json.loads(self.cli("--route", "build", "--skip", "claude").stdout)["provider"], "claude")
        # an instance id or Claude alias skips the whole driver; an unknown name never silently passes
        self.assertNotEqual(json.loads(self.cli("--route", "build", "--skip", "claudeAgent").stdout)["provider"], "claude")

    def test_duplicate_or_dangling_args_fail(self):
        for args in (("--route", "build", "--skip"),
                     ("--route", "build", "--bogus", "x"),
                     ("--route", "review", "--skip", "claude", "--skip", "codex", "--not", "claude,gpt"),
                     ("--route", "review", "--skip", "claude", "--not", "claude", "--me", "codex"),
                     ("--route", "second-review", "--skip", "claude", "--not", "claude", "--me", "codex")):
            self.assertTrue(self.cli(*args).returncode, args)

    def test_plan_and_review_use_sol(self):
        self.assertEqual(json.loads(self.cli("--route", "plan").stdout)["model"], "gpt-6.2-sol")
        self.assertEqual(json.loads(self.review("claude", "claude").stdout)["model"], "gpt-6.2-sol")

    def test_other_routes_and_help(self):
        self.assertEqual(self.cli("--route", "build-hardest").returncode, 0)
        self.assertIn(json.loads(self.cli("--route", "build", "--me", "claude").stdout)["model"], ("gpt-5.6-luna", "gemini-4-hydrogen"))
        self.assertIn("build-hardest", self.cli("--help").stdout + self.cli("--help").stderr)


if __name__ == "__main__":
    unittest.main()
