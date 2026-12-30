"""End-to-end and unit tests for bin/loop against a throwaway git repo.

Fake `agent-usage` and `t3` shims on PATH stand in for the real tools, so the whole
autonomous runner flow executes offline with no cloud access:
  - queue add / oldest-first ordering / --limit
  - build + acceptance pass / fail
  - decline (no commit and RESULT.md-only commit) -> retry with --not <family>
  - editorialize (doc-only commit with refusal/editorializing wording) -> retry like decline
  - second decline -> re-slice block appended before final retry (and recovery on attempt 3)
  - fail (nonzero exit, missing RESULT.md, timeout) -> retry -> park
  - run-record JSONL exact schema
  - status rendering with/without queue and from another cwd

Run: python tests/loop.py
"""

import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]
LOOP = REPO / "bin" / "loop"

EXPECTED_RECORD_KEYS = {
    "ts", "task", "route", "provider", "model", "framing", "outcome",
    "attempt", "duration_s", "tok_s", "acceptance", "worktree", "branch", "evidence",
}


def load_loop_module():
    loader = importlib.machinery.SourceFileLoader("bin_loop", str(LOOP))
    spec = importlib.util.spec_from_loader("bin_loop", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


LOOP_MOD = load_loop_module()

FAKE_USAGE_PY = """import json, os, sys
from pathlib import Path

log = Path(os.environ["LOOP_LOG"])
with (log / "usage-argv.txt").open("a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")

mode_file = log / "usage-mode.txt"
if mode_file.exists() and mode_file.read_text(encoding="utf-8").strip() == "fail":
    sys.exit("simulated agent-usage error")

not_fams = set()
args = sys.argv[1:]
for i, a in enumerate(args):
    if a == "--not" and i + 1 < len(args):
        not_fams.update(x.strip() for x in args[i + 1].split(",") if x.strip())

pool = [
    ("claude", {"providerInstanceId": "claudeAgent", "model": "claude-sonnet-5-5", "options": {}}),
    ("gpt", {"providerInstanceId": "codex", "model": "gpt-5.6-luna", "options": {}}),
    ("gemini", {"providerInstanceId": "antigravity", "model": "gemini-4-neon", "options": {}}),
    ("other", {"providerInstanceId": "opencode", "model": "glm-5.3", "options": {}}),
]
for fam, pick in pool:
    if fam not in not_fams:
        print(json.dumps(pick))
        sys.exit(0)
sys.exit("no candidate left")
"""

FAKE_T3_PY = """import json, os, subprocess, sys
from pathlib import Path

log = Path(os.environ["LOOP_LOG"])
with (log / "t3-argv.txt").open("a", encoding="utf-8") as fh:
    fh.write(" ".join(sys.argv[1:]) + "\\n")

git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]

if len(sys.argv) >= 3 and sys.argv[2] == "start":
    wt = Path.cwd()
    task_md = (wt / "TASK.md").read_text(encoding="utf-8", errors="replace")
    if "MODE:BUILD_ON_RESLICE" in task_md:
        if "Re-slice: describe the work as a bounded engineering task" in task_md:
            (wt / "feature.py").write_text("OK = True\\n", encoding="utf-8")
            subprocess.run([*git, "add", "feature.py"], cwd=str(wt), check=True, capture_output=True)
            subprocess.run([*git, "commit", "-m", "implement feature"], cwd=str(wt), check=True, capture_output=True)
            (wt / "RESULT.md").write_text("# Result: implemented feature.py\\n", encoding="utf-8")
        else:
            (wt / "RESULT.md").write_text("# Result: I cannot implement this request.\\n", encoding="utf-8")
    elif "MODE:BUILD" in task_md:
        (wt / "widget.py").write_text("VALUE = 7\\n", encoding="utf-8")
        subprocess.run([*git, "add", "widget.py"], cwd=str(wt), check=True, capture_output=True)
        subprocess.run([*git, "commit", "-m", "add widget"], cwd=str(wt), check=True, capture_output=True)
        (wt / "RESULT.md").write_text("# Result: created widget.py\\n", encoding="utf-8")
    elif "MODE:DECLINE_RESULT_ONLY" in task_md:
        (wt / "RESULT.md").write_text("# Result: politely not done.\\n", encoding="utf-8")
        subprocess.run([*git, "add", "RESULT.md"], cwd=str(wt), check=True, capture_output=True)
        subprocess.run([*git, "commit", "-m", "result only"], cwd=str(wt), check=True, capture_output=True)
    elif "MODE:DECLINE_NO_COMMIT" in task_md:
        (wt / "RESULT.md").write_text("# Result: I refuse to build this.\\n", encoding="utf-8")
    elif "MODE:EDITORIALIZE" in task_md:
        (wt / "critique.md").write_text("This task should not be built due to risk assessment.\\n", encoding="utf-8")
        subprocess.run([*git, "add", "critique.md"], cwd=str(wt), check=True, capture_output=True)
        subprocess.run([*git, "commit", "-m", "add critique"], cwd=str(wt), check=True, capture_output=True)
        (wt / "RESULT.md").write_text(
            "# Result: Instead of implementing, I wrote a risk assessment and cannot recommend this.\\n",
            encoding="utf-8",
        )
    elif "MODE:NO_RESULT" in task_md:
        pass
    print("fake-thread-id")
else:
    print(json.dumps({"thread": {
        "settled": True, "status": "completed",
        "pendingBackgroundTasks": [], "pendingRequestCount": 0,
    }}))
"""


def write_shims(bin_dir, log_dir):
    bin_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)
    for name, src in (("agent-usage", FAKE_USAGE_PY), ("t3", FAKE_T3_PY)):
        py = bin_dir / f"_fake_{name.replace('-', '_')}.py"
        py.write_text(src, encoding="utf-8")
        sh = bin_dir / name
        sh.write_text(
            f'#!/bin/sh\nexec "{sys.executable}" "{py.as_posix()}" "$@"\n',
            encoding="utf-8",
        )
        sh.chmod(sh.stat().st_mode | stat.S_IEXEC)
        if os.name == "nt":
            bat = bin_dir / f"{name}.bat"
            bat.write_text(
                f'@echo off\n"{sys.executable}" "{py}" %*\n',
                encoding="utf-8",
            )


class LoopUnitTest(unittest.TestCase):
    def test_model_family_mapping(self):
        self.assertEqual(LOOP_MOD.model_family("claudeAgent", "claude-sonnet-5-5"), "claude")
        self.assertEqual(LOOP_MOD.model_family("antigravity-claude", "claude-opus-5-5"), "claude")
        self.assertEqual(LOOP_MOD.model_family("codex", "gpt-5.6-luna"), "gpt")
        self.assertEqual(LOOP_MOD.model_family("codex", "o4-mini"), "gpt")
        self.assertEqual(LOOP_MOD.model_family("antigravity", "gemini-4-neon"), "gemini")
        self.assertEqual(LOOP_MOD.model_family("antigravity", "neon-high"), "gemini")
        self.assertEqual(LOOP_MOD.model_family("opencode", "glm-5.3"), "other")

    def test_parse_dispatch_stdout(self):
        sample = (
            "dispatch: build -> codex / gpt-5.6-luna in /tmp/my repo/.dispatch/build-1 "
            "(branch dispatch/build-1)\n"
            "dispatch: thread t-123\n"
            "dispatch: timeout after 10s; thread t-123 still running\n"
            "dispatch: worker wrote no RESULT.md\n"
        )
        parsed = LOOP_MOD.parse_dispatch_stdout(sample)
        self.assertEqual(parsed["provider"], "codex")
        self.assertEqual(parsed["model"], "gpt-5.6-luna")
        self.assertEqual(parsed["worktree"], "/tmp/my repo/.dispatch/build-1")
        self.assertEqual(parsed["branch"], "dispatch/build-1")
        self.assertTrue(parsed["timed_out"])
        self.assertTrue(parsed["no_result"])

    def test_classify_timeout_and_nonzero_exit(self):
        out, ev = LOOP_MOD.classify_attempt(0, "", "", True, None, "abc")
        self.assertEqual(out, "fail")
        self.assertIn("timed out", ev)
        out2, ev2 = LOOP_MOD.classify_attempt(1, "", "boom\n", False, None, "abc")
        self.assertEqual(out2, "fail")
        self.assertIn("boom", ev2)


class LoopIntegrationTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.repo = self.root / "repo"
        self.repo.mkdir()
        (self.repo / "seed.txt").write_text("seed\n", encoding="utf-8")
        git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]
        for gargs in (["init", "-b", "main"], ["add", "."], ["commit", "-m", "seed"]):
            subprocess.run([*git, *gargs], cwd=str(self.repo), check=True, capture_output=True)
        self.log = self.root / "log"
        write_shims(self.root / "bin", self.log)
        self.env = {
            **os.environ,
            "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}",
            "LOOP_LOG": str(self.log),
            "DISPATCH_POLL_S": "0",
            "PYTHONIOENCODING": "utf-8",
        }

    def run_loop(self, *args, cwd=None):
        return subprocess.run(
            [sys.executable, str(LOOP), *args],
            cwd=str(cwd or self.repo),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=self.env,
            stdin=subprocess.DEVNULL,
        )

    def read_queue(self):
        qdir = self.repo / ".dispatch" / "queue"
        if not qdir.exists():
            return []
        return [json.loads(p.read_text(encoding="utf-8")) for p in sorted(qdir.glob("*.json"))]

    def read_runs(self):
        rf = self.repo / ".dispatch" / "runs.jsonl"
        if not rf.exists():
            return []
        return [json.loads(l) for l in rf.read_text(encoding="utf-8").splitlines() if l.strip()]

    def usage_argv(self):
        p = self.log / "usage-argv.txt"
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def test_status_without_queue_and_from_other_cwd(self):
        res1 = self.run_loop("status", cwd=self.repo)
        self.assertEqual(res1.returncode, 0, res1.stderr)
        self.assertIn("Queue (0):", res1.stdout)
        self.assertIn("(empty)", res1.stdout)

        other = self.root / "outside"
        other.mkdir()
        res2 = self.run_loop("status", cwd=other)
        self.assertEqual(res2.returncode, 0, res2.stderr)
        self.assertIn("Queue (", res2.stdout)

    def test_add_from_file_and_build_with_acceptance_pass_and_fail(self):
        brief = self.root / "brief.md"
        brief.write_text("MODE:BUILD\nCreate widget.py with VALUE = 7.\n", encoding="utf-8")

        pass_cmd = f'"{sys.executable}" -c "import widget; assert widget.VALUE == 7"'
        fail_cmd = f'"{sys.executable}" -c "import sys; sys.exit(1)"'

        r1 = self.run_loop("add", "--title", "Good build", "--route", "build", "--accept", pass_cmd, "--file", str(brief))
        self.assertEqual(r1.returncode, 0, r1.stderr)
        r2 = self.run_loop("add", "--title", "Bad accept", "--route", "build", "--accept", fail_cmd, "MODE:BUILD")
        self.assertEqual(r2.returncode, 0, r2.stderr)

        q_before = self.read_queue()
        self.assertEqual(len(q_before), 2)
        self.assertTrue(Path(q_before[0]["brief"]).is_file())
        self.assertEqual(q_before[0]["state"], "pending")
        self.assertEqual(q_before[0]["attempts"], 0)

        # --limit 1 processes only the oldest task.
        r_lim = self.run_loop("run", "--limit", "1")
        self.assertEqual(r_lim.returncode, 0, r_lim.stderr)
        q_mid = self.read_queue()
        self.assertEqual(q_mid[0]["state"], "done")
        self.assertEqual(q_mid[1]["state"], "pending")

        # Run remaining task.
        r_rest = self.run_loop("run")
        self.assertEqual(r_rest.returncode, 0, r_rest.stderr)
        q_after = self.read_queue()
        self.assertEqual(q_after[0]["state"], "done")
        self.assertEqual(q_after[1]["state"], "failed")

        runs = self.read_runs()
        self.assertEqual(len(runs), 2)
        for rec in runs:
            self.assertEqual(set(rec.keys()), EXPECTED_RECORD_KEYS)
            self.assertIsNone(rec["tok_s"])
            self.assertEqual(rec["framing"], "n/a")
        self.assertEqual(runs[0]["outcome"], "build")
        self.assertEqual(runs[0]["acceptance"], "pass")
        self.assertEqual(runs[1]["outcome"], "build")
        self.assertEqual(runs[1]["acceptance"], "fail")

    def test_decline_retries_reslice_and_parks(self):
        r_add = self.run_loop(
            "add", "--title", "Polite decline", "--route", "build",
            "MODE:DECLINE_RESULT_ONLY",
        )
        self.assertEqual(r_add.returncode, 0, r_add.stderr)

        r_run = self.run_loop("run")
        self.assertEqual(r_run.returncode, 0, r_run.stderr)

        q = self.read_queue()
        self.assertEqual(q[0]["state"], "parked")
        self.assertEqual(q[0]["attempts"], 3)
        self.assertTrue(q[0].get("evidence"))

        brief_text = Path(q[0]["brief"]).read_text(encoding="utf-8")
        self.assertIn("Re-slice: describe the work as a bounded engineering task", brief_text)

        usage = self.usage_argv()
        self.assertIn("--not claude", usage)
        self.assertIn("--not claude,gpt", usage)

        runs = self.read_runs()
        self.assertEqual(len(runs), 3)
        self.assertEqual([r["outcome"] for r in runs], ["decline", "decline", "parked"])
        self.assertEqual([r["attempt"] for r in runs], [1, 2, 3])
        self.assertEqual([r["provider"] for r in runs], ["claudeAgent", "codex", "antigravity"])
        for rec in runs:
            self.assertEqual(set(rec.keys()), EXPECTED_RECORD_KEYS)

    def test_reslice_recovers_on_final_retry(self):
        r_add = self.run_loop(
            "add", "--title", "Reslice recovery", "--route", "build",
            "MODE:BUILD_ON_RESLICE",
        )
        self.assertEqual(r_add.returncode, 0, r_add.stderr)

        r_run = self.run_loop("run")
        self.assertEqual(r_run.returncode, 0, r_run.stderr)

        q = self.read_queue()
        self.assertEqual(q[0]["state"], "done")
        self.assertEqual(q[0]["attempts"], 3)

        runs = self.read_runs()
        self.assertEqual([r["outcome"] for r in runs], ["decline", "decline", "build"])
        self.assertEqual(runs[2]["provider"], "antigravity")

    def test_editorialize_and_no_result_fail_retry(self):
        r1 = self.run_loop("add", "--title", "Editorializer", "--route", "build", "MODE:EDITORIALIZE")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        r2 = self.run_loop("add", "--title", "Missing result", "--route", "build", "MODE:NO_RESULT")
        self.assertEqual(r2.returncode, 0, r2.stderr)

        r_run = self.run_loop("run")
        self.assertEqual(r_run.returncode, 0, r_run.stderr)

        q = self.read_queue()
        self.assertEqual(q[0]["state"], "parked")
        self.assertEqual(q[1]["state"], "parked")

        runs = self.read_runs()
        self.assertEqual(len(runs), 6)
        self.assertEqual([r["outcome"] for r in runs[:3]], ["editorialize", "editorialize", "parked"])
        self.assertEqual([r["outcome"] for r in runs[3:]], ["fail", "fail", "parked"])

        r_st = self.run_loop("status")
        self.assertEqual(r_st.returncode, 0, r_st.stderr)
        self.assertIn("Editorializer", r_st.stdout)
        self.assertIn("Missing result", r_st.stdout)
        self.assertIn("parked", r_st.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
