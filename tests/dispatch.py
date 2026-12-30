"""End-to-end checks for bin/dispatch against a throwaway git repo.

Fake `agent-usage` and `t3` shims on PATH stand in for the real tools, so the whole
flow runs without T3 Code: worktree creation, TASK.md contract, spawn arguments,
the poll/exit condition and the RESULT.md print.

Run: python3 -I tests/dispatch.py
"""

import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
DISPATCH = REPO / "bin" / "dispatch"

PICK = {"providerInstanceId": "fake", "model": "fake-model", "options": {"reasoningEffort": "low"}}
# A finished run whose `settled` never flipped (the real-world case dispatch must survive).
SETTLED_FALSE = {"thread": {"settled": False, "status": "completed",
                            "pendingBackgroundTasks": [], "pendingRequestCount": 0}}

T3_SH = """#!/bin/sh
echo "$*" >> "$DISPATCH_LOG/t3-argv.txt"
if [ "$2" = start ]; then
  printf '# Result: fake ok\\n' > "$PWD/RESULT.md"
  echo fake-thread-id
else
  cat "$DISPATCH_LOG/show.json"
fi
"""

T3_CMD = """@echo off
>>"%DISPATCH_LOG%\\t3-argv.txt" echo %*
if "%2"=="start" (
  > "%CD%\\RESULT.md" echo # Result: fake ok
  echo fake-thread-id
) else (
  type "%DISPATCH_LOG%\\show.json"
)
"""

USAGE_CMD = """@echo off
>>"%DISPATCH_LOG%\\usage-argv.txt" echo %*
type "%DISPATCH_LOG%\\pick.json"
"""


USAGE_SH = '#!/bin/sh\necho "$*" >> "$DISPATCH_LOG/usage-argv.txt"\ncat "$DISPATCH_LOG/pick.json"\n'


def write_shims(bin_dir, log):
    bin_dir.mkdir(parents=True, exist_ok=True)
    log.mkdir(parents=True, exist_ok=True)
    (log / "pick.json").write_text(json.dumps(PICK))
    (log / "show.json").write_text(json.dumps(SETTLED_FALSE))
    for name, script in (("t3", T3_SH), ("agent-usage", USAGE_SH)):
        sh = bin_dir / name
        sh.write_text(script, encoding="utf-8")
        sh.chmod(sh.stat().st_mode | stat.S_IEXEC)
    if os.name == "nt":
        (bin_dir / "t3.cmd").write_text(T3_CMD, encoding="utf-8")
        (bin_dir / "agent-usage.cmd").write_text(USAGE_CMD, encoding="utf-8")


class DispatchTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        repo = self.root / "repo"
        repo.mkdir()
        (repo / "seed.txt").write_text("seed\n")
        git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]
        for args in (["init", "-b", "main"], ["add", "."], ["commit", "-m", "seed"]):
            subprocess.run([*git, *args], cwd=repo, check=True, capture_output=True)
        self.log = self.root / "log"
        write_shims(self.root / "bin", self.log)
        self.task = self.root / "task.md"
        self.task.write_text("Build the widget.\n")
        self.env = {**os.environ, "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}",
                    "DISPATCH_LOG": str(self.log), "DISPATCH_POLL_S": "0"}

    def run_dispatch(self, *args, **kw):
        return subprocess.run([sys.executable, str(DISPATCH), *args], cwd=self.repo,
                              capture_output=True, text=True, env=self.env,
                              stdin=subprocess.DEVNULL, **kw)

    @property
    def repo(self):
        return self.root / "repo"

    @property
    def worktree(self):
        found = list((self.repo / ".dispatch").glob("build-*")) if (self.repo / ".dispatch").exists() else []
        return found[0] if found else None

    def t3_argv(self):
        return (self.log / "t3-argv.txt").read_text() if (self.log / "t3-argv.txt").exists() else ""

    def usage_argv(self):
        return (self.log / "usage-argv.txt").read_text() if (self.log / "usage-argv.txt").exists() else ""

    def test_happy_path(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("thread fake-thread-id", res.stdout)
        self.assertIn("# Result: fake ok", res.stdout)  # RESULT.md is printed back
        # worktree + branch created
        self.assertIsNotNone(self.worktree, "no .dispatch worktree was created")
        branch = subprocess.run(["git", "branch", "--list", "dispatch/build-*"], cwd=self.repo,
                                capture_output=True, text=True).stdout
        self.assertIn("dispatch/build-", branch)
        # TASK.md: task text + contract pinning the worktree directory
        task_md = (self.worktree / "TASK.md").read_text(encoding="utf-8")
        self.assertIn("Build the widget.", task_md)
        wt = os.path.normpath(str(self.worktree))
        self.assertIn(wt, task_md)
        self.assertIn(f'cd "{wt}"', task_md)
        self.assertIn("RESULT.md", task_md)
        # spawn used the routed provider/model/option and the worktree path
        spawn = [l for l in self.t3_argv().splitlines() if " start " in l or l.startswith("thread start")][0]
        self.assertIn("--provider fake", spawn)
        self.assertIn("--model fake-model", spawn)
        self.assertIn("--option reasoningEffort=low", spawn)
        self.assertIn(str(self.worktree), spawn)

    def test_finishes_when_settled_stays_false(self):
        # show.json is settled:false + completed (setUp default); the run above already
        # proves it, this asserts the timeout message does NOT appear.
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--timeout", "60")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertNotIn("timeout", res.stdout)

    def test_dry_run_creates_nothing(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--dry-run")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("git worktree add", res.stdout)
        self.assertIn("--provider fake", res.stdout)
        self.assertFalse((self.repo / ".dispatch").exists(), "dry run created a worktree")
        self.assertEqual(self.t3_argv(), "")

    def test_passthrough_reaches_agent_usage(self):
        self.run_dispatch("--route", "review", "--file", str(self.task), "--", "--me", "alice", "--skip", "codex")
        self.assertIn("--me alice --skip codex", self.usage_argv())
        self.assertIn("--route review", self.usage_argv())

    def test_missing_task_errors(self):
        res = self.run_dispatch("--route", "build")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no task", res.stderr)

    def test_missing_route_errors(self):
        res = self.run_dispatch("--file", str(self.task))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("--route", res.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)