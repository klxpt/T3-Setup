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
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
from importlib.machinery import SourceFileLoader
from types import SimpleNamespace
from unittest import mock
import urllib.error

REPO = Path(__file__).resolve().parents[1]
DISPATCH = REPO / "bin" / "dispatch"


def _load_dispatch(name):
    """bin/dispatch has no .py suffix, so it can't be `import`ed normally.
    SourceFileLoader.load_module() was removed in newer Python; use exec_module instead."""
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, str(DISPATCH)))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def _load_e2e(name):
    spec = importlib.util.spec_from_loader(name, SourceFileLoader(name, str(REPO / "tests" / "e2e.py")))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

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


# Fake direct CLI (claude): saves stdin, writes RESULT.md; FAKE_CLI_HANG spawns a long-sleeping
# child and waits on it, so a timeout must kill the whole tree (shim -> python -> python).
FAKE_CLI_PY = """import os, subprocess, sys
log = os.environ["DISPATCH_LOG"]
open(os.path.join(log, "claude-stdin.txt"), "wb").write(sys.stdin.buffer.read())
open(os.path.join(log, "claude-argv.txt"), "w").write(" ".join(sys.argv[1:]))
if os.environ.get("FAKE_CLI_HANG"):
    subprocess.run([sys.executable, "-c", "import time; time.sleep(120)"])
open("RESULT.md", "w").write("# Result: cli ok\\n")
sys.exit(int(os.environ.get("FAKE_CLI_EXIT", "0")))
"""


def write_shims(bin_dir, log):
    bin_dir.mkdir(parents=True, exist_ok=True)
    log.mkdir(parents=True, exist_ok=True)
    (log / "pick.json").write_text(json.dumps(PICK))
    (log / "show.json").write_text(json.dumps(SETTLED_FALSE))
    (log / "fake_cli.py").write_text(FAKE_CLI_PY, encoding="utf-8")
    claude_sh = '#!/bin/sh\nexec "$DISPATCH_PY" "$DISPATCH_LOG/fake_cli.py" "$@"\n'
    for name, script in (("t3", T3_SH), ("agent-usage", USAGE_SH), ("claude", claude_sh)):
        sh = bin_dir / name
        sh.write_text(script, encoding="utf-8")
        sh.chmod(sh.stat().st_mode | stat.S_IEXEC)
    if os.name == "nt":
        (bin_dir / "t3.cmd").write_text(T3_CMD, encoding="utf-8")
        (bin_dir / "agent-usage.cmd").write_text(USAGE_CMD, encoding="utf-8")
        (bin_dir / "claude.cmd").write_text('@"%DISPATCH_PY%" "%DISPATCH_LOG%\\fake_cli.py" %*\n', encoding="utf-8")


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
                    "DISPATCH_LOG": str(self.log), "DISPATCH_POLL_S": "0", "DISPATCH_SETTLE_S": "1", "DISPATCH_PY": sys.executable}

    def run_dispatch(self, *args, **kw):
        return subprocess.run([sys.executable, str(DISPATCH), *args], cwd=self.repo,
                              capture_output=True, text=True, env=self.env,
                              stdin=subprocess.DEVNULL, **kw)

    @property
    def repo(self):
        return self.root / "repo"

    @property
    def worktree(self):
        found = [p for p in (self.repo / ".dispatch").glob("build-*") if p.is_dir()] if (self.repo / ".dispatch").exists() else []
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

    def test_framing_appended_to_task_md(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--framing", "Authorized security work.")
        self.assertEqual(res.returncode, 0, res.stderr)
        task_md = (self.worktree / "TASK.md").read_text(encoding="utf-8")
        self.assertIn("Build the widget.", task_md)
        self.assertIn("Authorized security work.", task_md)
        # framing sits after the task text, before the contract
        self.assertLess(task_md.index("Build the widget."), task_md.index("Authorized security work."))

    def test_framing_template_name_expands(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--framing", "review")
        self.assertEqual(res.returncode, 0, res.stderr)
        task_md = (self.worktree / "TASK.md").read_text(encoding="utf-8")
        self.assertIn("Findings-first", task_md)
        self.assertNotIn("review\n", task_md)  # the name itself never lands in TASK.md, only its text
        # the expanded template sits between the task text and the contract (order check)
        self.assertLess(task_md.index("Build the widget."), task_md.index("Findings-first"))
        self.assertLess(task_md.index("Findings-first"), task_md.index("dispatched worker"))

    def test_framing_unknown_name_passes_through(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--framing", "some-unlisted-tag")
        self.assertEqual(res.returncode, 0, res.stderr)
        task_md = (self.worktree / "TASK.md").read_text(encoding="utf-8")
        self.assertIn("some-unlisted-tag", task_md)

    def test_no_framing_flag_appends_nothing(self):
        res = self.run_dispatch("--route", "build", "--file", str(self.task))
        self.assertEqual(res.returncode, 0, res.stderr)
        task_md = (self.worktree / "TASK.md").read_text(encoding="utf-8")
        mod = _load_dispatch("dispatch_mod3")
        for text in mod.FRAMINGS.values():
            self.assertNotIn(text, task_md)

    def test_backend_claude_runs_cli_in_worktree(self):
        res = self.run_dispatch("--route", "build", "--backend", "claude", "--file", str(self.task))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("dispatch: backend claude", res.stdout)
        self.assertNotIn("dispatch: thread", res.stdout)
        self.assertEqual(self.t3_argv(), "")  # no T3 thread
        self.assertIn("# Result: cli ok", res.stdout)  # RESULT.md written in the worktree cwd
        contract = (self.log / "claude-stdin.txt").read_bytes().decode("utf-8")
        self.assertIn(f'cd "{os.path.normpath(str(self.worktree))}"', contract)
        self.assertIn("\u2014", contract)  # em dash survived stdin as utf-8
        self.assertIn("-p --permission-mode bypassPermissions", (self.log / "claude-argv.txt").read_text())

    def test_backend_timeout_kills_process_tree(self):
        env = {**self.env, "FAKE_CLI_HANG": "1"}
        res = subprocess.run([sys.executable, str(DISPATCH), "--route", "build", "--backend", "claude",
                              "--timeout", "2", "--file", str(self.task)], cwd=self.repo, capture_output=True,
                             text=True, env=env, stdin=subprocess.DEVNULL, timeout=60)  # a live grandchild would hang this
        self.assertIn("dispatch: timeout after 2s; backend claude killed", res.stdout)
        self.assertIn("dispatch: worktree ", res.stdout)  # finish section still runs
        self.assertIn("dispatch: worker wrote no RESULT.md", res.stdout)

    def set_show(self, **thread):
        (self.log / "show.json").write_text(json.dumps({"thread": thread}))

    def sends(self):
        return [l for l in self.t3_argv().splitlines() if l.startswith("thread send") or " send " in l[:12] or l.startswith("send")]

    def test_nudge_only_for_completed_unsettled(self):
        # completed but a background task is pending: nudged once, bounded by DISPATCH_SETTLE_S, exit 0
        self.set_show(settled=False, status="completed", pendingBackgroundTasks=["bg"], pendingRequestCount=0)
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--timeout", "30")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(len(self.sends()), 1, self.t3_argv())
        self.assertIn("nudging", res.stdout)

    def test_running_thread_times_out_124_without_send(self):
        self.set_show(settled=False, status="running", pendingBackgroundTasks=[], pendingRequestCount=0)
        res = self.run_dispatch("--route", "build", "--file", str(self.task), "--timeout", "1")
        self.assertEqual(res.returncode, 124, res.stdout + res.stderr)
        self.assertEqual(self.sends(), [], self.t3_argv())  # collect only, never nudge a live thread
        self.assertIn("timeout after 1s", res.stdout)
        self.assertIn("# Result: fake ok", res.stdout)  # worktree + RESULT.md still printed first
        self.assertFalse((self.worktree.parent / (self.worktree.name + ".done")).exists())  # not terminal: gc keeps it

    def test_nonpositive_timeout_rejected(self):
        for t in ("0", "-5"):
            res = self.run_dispatch("--route", "build", "--file", str(self.task), "--timeout", t)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("--timeout must be positive", res.stderr)
        self.assertIsNone(self.worktree)

    def test_backend_exit_code_propagates_after_result(self):
        self.env["FAKE_CLI_EXIT"] = "7"
        res = self.run_dispatch("--route", "build", "--backend", "claude", "--file", str(self.task))
        self.assertEqual(res.returncode, 7, res.stderr)
        self.assertIn("exited 7", res.stdout)
        self.assertIn("# Result: cli ok", res.stdout)
        self.assertTrue((self.worktree.parent / (self.worktree.name + ".done")).exists())  # ended: collectable

    def test_backend_timeout_exits_124(self):
        self.env["FAKE_CLI_HANG"] = "1"
        res = self.run_dispatch("--route", "build", "--backend", "claude", "--timeout", "2", "--file", str(self.task),
                                timeout=60)
        self.assertEqual(res.returncode, 124, res.stdout + res.stderr)

    def test_missing_cli_exits_127_after_worktree_line(self):
        git_dir = str(Path(shutil.which("git")).parent)
        sysdirs = os.environ.get("SystemRoot", "") + "\\System32" if os.name == "nt" else "/bin"
        self.env["PATH"] = os.pathsep.join([str(self.root / "bin"), git_dir, sysdirs])
        res = self.run_dispatch("--route", "build", "--backend", "codex", "--file", str(self.task))
        self.assertEqual(res.returncode, 127, res.stdout + res.stderr)
        self.assertIn("not found", res.stdout)
        self.assertIn("dispatch: worktree ", res.stdout)

    def test_reserve_collision_retries(self):
        mod = _load_dispatch("dispatch_mod")
        root = str(self.repo)
        now = 1_800_000_000
        s1, wt1 = mod.reserve(root, "build", now)
        s2, wt2 = mod.reserve(root, "build", now)  # same second: dir already reserved
        self.assertNotEqual(s1, s2)
        self.assertTrue(os.path.isdir(wt1) and os.path.isdir(wt2))
        subprocess.run(["git", "branch", f"dispatch/build-{mod.time.strftime('%Y%m%d-%H%M%S', mod.time.localtime(now + 2))}"],
                       cwd=root, check=True, capture_output=True)  # branch-only collision on the next stamp
        s3, _ = mod.reserve(root, "build", now)
        self.assertNotIn(s3, (s1, s2))
        self.assertNotEqual(s3, mod.time.strftime("%Y%m%d-%H%M%S", mod.time.localtime(now + 2)))
        s4, _ = mod.reserve(root, "review", now)  # other route: same stamp is free
        self.assertEqual(s4, s1)

    def test_gc_keeps_unmarked_and_newest_per_route(self):
        mod = _load_dispatch("dispatch_mod2")
        d = self.root / "gc"
        for n, marked in (("build-20260101-000000", True), ("build-20260102-000000", False),
                          ("build-20260103-000000", True), ("review-20260101-000000", True)):
            (d / n).mkdir(parents=True)
            if marked:
                (d / (n + ".done")).write_text("")
        self.assertEqual(mod.stale_names(str(d), keep=1), ["build-20260101-000000"])

    def test_missing_task_errors(self):
        res = self.run_dispatch("--route", "build")
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("no task", res.stderr)

    def fake_opencode(self, active_polls=1, writes_result=True):
        """Loopback OpenCode stand-in: records requests, writes RESULT.md into the session dir on prompt,
        stays active for `active_polls` /active calls."""
        calls, state = [], {"left": active_polls, "prompt_id": None}

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.endswith("/message"):
                    msgs = [{"type": "idle", "outcome": "succeeded"}, {"type": "assistant"}] + (
                        [{"type": "user", "id": state["prompt_id"]}] if state["prompt_id"] else [])
                    self.reply({"data": msgs})
                else:
                    self.reply({"data": {"ses_1": {}} if state["left"] > 0 else {}})
                    state["left"] -= 1

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                calls.append((self.path, body, self.headers.get("Authorization")))
                if self.path.endswith("/prompt"):
                    state["prompt_id"] = body.get("id")
                    if writes_result:
                        Path(calls[0][1]["location"]["directory"], "RESULT.md").write_text("# Result: oc ok\n")
                    self.reply({"data": {"id": state["prompt_id"]}} if state["prompt_id"] else {})
                else:
                    self.reply({"data": {"id": "ses_1"}} if self.path == "/api/session" else {})

            def reply(self, obj):
                raw = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.env = {**self.env, "OPENCODE_HOST": f"http://127.0.0.1:{srv.server_address[1]}", "OPENCODE_PASSWORD": "pw"}
        return calls

    def test_backend_opencode_session_prompt_wait_result(self):
        calls = self.fake_opencode()
        res = self.run_dispatch("--route", "build", "--backend", "opencode", "--file", str(self.task))
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("dispatch: backend opencode", res.stdout)
        self.assertIn("dispatch: session ses_1", res.stdout)
        self.assertIn("# Result: oc ok", res.stdout)
        self.assertEqual(self.t3_argv(), "")
        self.assertEqual(calls[0][0], "/api/session")
        self.assertEqual(os.path.normpath(calls[0][1]["location"]["directory"]), os.path.normpath(str(self.worktree)))
        self.assertTrue(calls[0][2].startswith("Basic "))
        self.assertEqual([c[0] for c in calls[1:3]], ["/api/session/ses_1/prompt", "/api/experimental/session/ses_1/wait"])
        self.assertIn("RESULT.md", calls[1][1]["text"])
        self.assertTrue(Path(str(self.worktree) + ".done").exists())

    def test_backend_opencode_timeout_interrupts(self):
        calls = self.fake_opencode(active_polls=10**6)
        res = self.run_dispatch("--route", "build", "--backend", "opencode", "--timeout", "1", "--file", str(self.task))
        self.assertEqual(res.returncode, 124)
        self.assertIn("session ses_1 interrupted", res.stdout)
        self.assertEqual(calls[-1][0], "/api/session/ses_1/interrupt")

    def test_backend_opencode_unreachable(self):
        self.env = {**self.env, "OPENCODE_HOST": "http://127.0.0.1:1"}
        res = self.run_dispatch("--route", "build", "--backend", "opencode", "--file", str(self.task))
        self.assertEqual(res.returncode, 127)
        self.assertIn("unreachable", res.stdout)

    def test_missing_route_errors(self):
        res = self.run_dispatch("--file", str(self.task))
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("--route", res.stderr)

    def test_stale_tracked_result_md_is_not_reported(self):
        """RESULT.md committed to the base branch (an earlier worker's) must not pass for this worker's
        result: the worker here never writes one, so dispatch has to say so (2027-01-02 stale-session bug)."""
        git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]
        (self.repo / "RESULT.md").write_text("# Result: STALE from an earlier run\n")
        for a in (["add", "."], ["commit", "-m", "stale result"]):
            subprocess.run([*git, *a], cwd=self.repo, check=True, capture_output=True)
        calls = self.fake_opencode(writes_result=False)
        res = self.run_dispatch("--route", "build", "--backend", "opencode", "--file", str(self.task))
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertIn("dispatch: session ses_1", res.stdout)
        self.assertIn("/api/session/ses_1/prompt", [c[0] for c in calls])
        self.assertTrue(Path(str(self.worktree) + ".done").exists())
        self.assertNotIn("STALE", res.stdout)
        self.assertIn("dispatch: worker wrote no RESULT.md", res.stdout)

    # --- OpenCode API-gap cases (v2.5.1: wait=204 empty, errors 400/401/404/503; prompt/create 200, 400/401/404/409/502) ---
    def fake_oc(self, rule=None, active_polls=1, result=True, password="pw", messages=None, page=None):
        """Configurable OpenCode stand-in. rule(method, path, n) -> (status, body, headers) or None for the
        default; n counts earlier calls of that method+path. Like the real server: 401 UnauthorizedError JSON
        on a bad password, 204 empty on wait. `messages`: list of message dicts (or callable(state) -> list)
        served at GET /api/session/{id}/message NEWEST FIRST like the server (default: idle/succeeded, assistant, this
        run's user). `page`: split it into pages of that size, cursor.next = next offset, empty data past the end.
        A rule may return (status, bytes, {"X-Truncate": "1"}) for a body cut short. Returns the call
        log [(method, path, body, auth)]."""
        calls, seen, state = [], {}, {"left": active_polls, "dir": None, "prompt_id": None, "text": None}

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def handle_any(self):
                raw = self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}"
                try:
                    body = json.loads(raw)
                except ValueError:
                    body = raw
                auth = self.headers.get("Authorization")
                calls.append((self.command, self.path, body, auth))
                n = seen[(self.command, self.path)] = seen.get((self.command, self.path), -1) + 1
                if auth != "Basic " + __import__("base64").b64encode(f"opencode:{password}".encode()).decode():
                    return self.reply(401, {"_tag": "UnauthorizedError", "message": "Authentication required"})
                path, _, qs = self.path.partition("?")
                hit = rule and rule(self.command, path, n)
                if hit:
                    return self.reply(*hit)
                if path == "/api/session/active":
                    state["left"] -= 1
                    return self.reply(200, {"data": {"ses_1": {}} if state["left"] >= 0 else {}})
                if path == "/api/session":
                    state["dir"] = body["location"]["directory"]
                    return self.reply(200, {"data": {"id": "ses_1"}})
                if path.endswith("/message"):
                    if messages is None:
                        payload = [{"type": "idle", "outcome": "succeeded"}, {"type": "assistant"}] + (
                            [{"type": "user", "id": state["prompt_id"]}] if state["prompt_id"] else [])
                    else:
                        payload = messages(state) if callable(messages) else messages
                    if page:
                        off = int(qs.partition("cursor=")[2] or 0)
                        chunk = payload[off:off + page]
                        return self.reply(200, {"data": chunk, "cursor": {"next": str(off + page)}})
                    return self.reply(200, {"data": payload})
                if path.endswith("/prompt"):
                    state["prompt_id"] = body.get("id") if isinstance(body, dict) else None
                    state["text"] = body.get("text") if isinstance(body, dict) else None
                    if result and state["dir"]:
                        Path(state["dir"], "RESULT.md").write_text("# Result: oc ok\n")
                    return self.reply(200, {"data": {"id": state["prompt_id"]}} if (messages is None and state["prompt_id"]) else {})
                self.reply(204 if path.endswith("/wait") else 200, None if path.endswith("/wait") else {})

            do_GET = do_POST = handle_any

            def reply(self, status, obj, headers=None):
                raw = b"" if obj is None else obj if isinstance(obj, bytes) else json.dumps(obj).encode()
                headers = dict(headers or {})
                cut = headers.pop("X-Truncate", None)
                self.send_response(status)
                for k, v in headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(raw) + (50 if cut else 0)))
                self.close_connection = True
                self.end_headers()
                self.wfile.write(raw)

        srv = HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.env = {**self.env, "OPENCODE_HOST": f"http://127.0.0.1:{srv.server_address[1]}", "OPENCODE_PASSWORD": "pw"}
        return calls

    def oc_run(self, *extra):
        return self.run_dispatch("--route", "build", "--backend", "opencode", "--file", str(self.task), *extra)

    def test_opencode_fake_default_flow(self):  # sanity: the configurable fake (204 wait) drives a full run
        calls = self.fake_oc()
        res = self.oc_run()
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("# Result: oc ok", res.stdout)
        self.assertEqual([c[1] for c in calls if c[0] == "POST"][:3],
                         ["/api/session", "/api/session/ses_1/prompt", "/api/experimental/session/ses_1/wait"])

    def test_opencode_create_500_error_json(self):
        calls = self.fake_oc(lambda m, p, n: (500, {"_tag": "InternalError", "message": "boom"}) if p == "/api/session" else None)
        res = self.oc_run()
        self.assertEqual(res.returncode, 1)
        self.assertIn("HTTP 500", res.stdout)
        self.assertIn("boom", res.stdout)
        self.assertEqual([c[1] for c in calls], ["/api/session"])  # nothing after a failed create
        self.assertFalse(Path(str(self.worktree) + ".done").exists())  # not terminal: gc must not reclaim it

    def test_opencode_bad_password_is_401_refused(self):
        calls = self.fake_oc(password="right")  # env carries "pw"
        res = self.oc_run()
        self.assertEqual(res.returncode, 1)
        self.assertIn("HTTP 401", res.stdout)
        self.assertEqual(len(calls), 1)

    def test_opencode_missing_password_against_secured_server(self):
        calls = self.fake_oc()
        self.env = {k: v for k, v in self.env.items() if k != "OPENCODE_PASSWORD"}
        res = self.oc_run()
        self.assertEqual(res.returncode, 1)
        self.assertIsNone(calls[0][3])  # no Authorization header sent at all
        self.assertIn("HTTP 401", res.stdout)
        self.assertIn("OPENCODE_PASSWORD", res.stdout)

    def test_opencode_non_json_and_idless_create(self):
        for body in (b"<html>proxy error</html>", b'{"data": {}}', b"[]", b'"oops"',
                     b"123", b'{"data": 123}', b'{"error": "boom"}'):
            with self.subTest(body=body):
                self.fake_oc(lambda m, p, n, b=body: (200, b) if p == "/api/session" else None)
                shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
                res = self.oc_run()
                self.assertEqual(res.returncode, 1, res.stderr)
                self.assertIn("application error", res.stdout)
                self.assertNotIn("Traceback", res.stderr)

    def test_opencode_prompt_post_failure_orphans_session(self):
        calls = self.fake_oc(lambda m, p, n: (502, {"_tag": "ProviderError", "message": "no model"}) if p.endswith("/prompt") else None)
        res = self.oc_run("--title", "pinned title")
        self.assertEqual(res.returncode, 1)
        self.assertIn("HTTP 502", res.stdout)
        self.assertIn("dispatch: session ses_1", res.stdout)
        self.assertEqual([c[1] for c in calls], ["/api/session", "/api/session/ses_1/prompt",
                                                   "/api/session/ses_1/interrupt"])
        self.assertEqual(calls[0][2]["title"], "pinned title")
        self.assertEqual(os.path.normpath(calls[0][2]["location"]["directory"]), os.path.normpath(str(self.worktree)))
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_prompt_network_failure_interrupts_and_returns_127(self):
        mod = _load_dispatch("dispatch_mod_prompt_network")
        calls = []

        def fake_oc_call(method, path, body=None, timeout=60):
            calls.append(path)
            if path == "/api/session":
                return {"data": {"id": "ses_1"}}
            if path.endswith("/prompt"):
                raise OSError("connection reset")
            return {}

        ns = SimpleNamespace(title="t", timeout=1)
        with mock.patch.object(mod, "oc_call", side_effect=fake_oc_call):
            code, terminal = mod.run_opencode(ns, "task", str(self.repo))
        self.assertEqual((code, terminal), (127, False))
        self.assertEqual(calls, ["/api/session", "/api/session/ses_1/prompt",
                                 "/api/session/ses_1/interrupt"])

    def test_opencode_timeout_interrupt_failure_still_124(self):
        calls = self.fake_oc(lambda m, p, n: (500, {"message": "x"}) if p.endswith("/interrupt") else None, active_polls=10**6)
        res = self.oc_run("--timeout", "1")
        self.assertEqual(res.returncode, 124)
        self.assertEqual(calls[-1][1], "/api/session/ses_1/interrupt")  # attempted, failure swallowed
        self.assertIn("interrupt failed", res.stdout)
        self.assertNotIn("Traceback", res.stderr)
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_wait_http_errors_fail_fast(self):
        calls = self.fake_oc(lambda m, p, n: (404, {"message": "x"}) if p.endswith("/wait") else None)
        res = self.oc_run("--timeout", "1")
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertEqual(len([c for c in calls if c[1].endswith("/wait")]), 1)
        self.assertEqual(calls[-1][1], "/api/session/ses_1/interrupt")
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_transient_wait_503_times_out_and_interrupts(self):
        calls = self.fake_oc(lambda m, p, n: (503, {"message": "busy"}) if p.endswith("/wait") else None)
        res = self.oc_run("--timeout", "1")
        self.assertEqual(res.returncode, 124, res.stderr)
        self.assertGreater(sum(1 for c in calls if c[1].endswith("/wait")), 1)
        self.assertEqual(calls[-1][1], "/api/session/ses_1/interrupt")
        self.assertIn("session ses_1 interrupted", res.stdout)
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_truncated_transient_wait_503_times_out_and_interrupts(self):
        calls = self.fake_oc(lambda m, p, n: (503, b"partial", {"X-Truncate": "1"})
                             if p.endswith("/wait") else None)
        res = self.oc_run("--timeout", "1")
        self.assertEqual(res.returncode, 124, res.stdout + res.stderr)
        self.assertGreater(sum(1 for c in calls if c[1].endswith("/wait")), 1)
        self.assertEqual(calls[-1][1], "/api/session/ses_1/interrupt")
        self.assertIn("session ses_1 interrupted", res.stdout)
        self.assertNotIn("Traceback", res.stdout + res.stderr)
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_transient_wait_error_then_done(self):
        calls = self.fake_oc(lambda m, p, n: (503, {"message": "busy"}) if p.endswith("/wait") and n == 0 else None)
        res = self.oc_run("--timeout", "20")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertGreaterEqual(sum(1 for c in calls if c[1].endswith("/wait")), 2)

    def test_opencode_idle_without_result_md(self):
        self.fake_oc(result=False)
        res = self.oc_run("--timeout", "20")
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertIn("idle session wrote no RESULT.md", res.stdout)
        self.assertTrue(Path(str(self.worktree) + ".done").exists())

    def test_opencode_redirect_not_followed_and_auth_not_replayed(self):
        other = []

        class R(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def handle_target(self):
                other.append(self.headers.get("Authorization"))
                self.send_response(200)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"{}")

            do_GET = do_POST = handle_target

        srv = HTTPServer(("127.0.0.1", 0), R)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        target = f"http://127.0.0.1:{srv.server_address[1]}/api/session"
        # 302 on POST is followed (as GET + replayed auth) by urllib's default handler; _NoRedirect blocks it.
        self.fake_oc(lambda m, p, n: (302, None, {"Location": target}) if p == "/api/session" else None)
        res = self.oc_run()
        self.assertEqual(res.returncode, 1)
        self.assertIn("302", res.stdout)
        self.assertEqual(other, [])  # the redirect target never saw the Basic credentials

        # 307 on GET is also followed by urllib's default handler; verify _NoRedirect rejects it too.
        self.fake_oc(lambda m, p, n: (307, None, {"Location": target}) if p == "/api/session/active" else None)
        mod = _load_dispatch("dispatch_mod_redir")
        mod.OPENCODE_HOST = self.env["OPENCODE_HOST"]
        with mock.patch.dict(os.environ, {"OPENCODE_PASSWORD": "pw"}):
            with self.assertRaises(mod._OCHTTPError) as ctx:
                mod.oc_call("GET", "/api/session/active", timeout=5)
        self.assertEqual(ctx.exception.status, 307)
        self.assertEqual(other, [])

    def test_oc_active_shapes(self):
        mod = _load_dispatch("dispatch_mod_oc")
        for data, want in (({"ses_1": {}}, True), ({"ses_2": {}}, False), ({}, False)):
            with self.subTest(data=data):
                mod.oc_call = lambda *a, d=data, **k: {"data": d}
                self.assertIs(mod.oc_active("ses_1", 1), want)
        for data, want in ((["ses_1"], True), ([{"id": "ses_1"}], True), (["ses_2"], False)):
            with self.subTest(data=data):
                mod.oc_call = lambda *a, d=data, **k: {"data": d}
                self.assertIs(mod.oc_active("ses_1", 1), want)
        for bad in ({}, {"error": False}, {"data": None}, {"data": [1]}, {"error": "boom"},
                    {"data": 123}, {"data": 0}, {"data": "bad"}, []):
            with self.subTest(bad=bad):
                mod.oc_call = lambda *a, b=bad, **k: b
                with self.assertRaises(ValueError):
                    mod.oc_active("ses_1", 1)

    def test_opencode_premature_idle_before_assistant_message(self):
        """Red test for the inbox race: prompts go through a session inbox, so the wait endpoint returns at
        once and /api/session/active can be empty while the prompt is still queued. Without a terminal idle
        record for this run, dispatch must NOT exit 0 — it polls until the deadline and interrupts."""
        calls = self.fake_oc(active_polls=0, messages=[])  # idle + empty /message forever
        res = self.oc_run("--timeout", "2")
        self.assertEqual(res.returncode, 124, res.stderr)
        self.assertIn("interrupted", res.stdout)
        self.assertTrue(any(c[1].endswith("/message") for c in calls))
        self.assertFalse(Path(str(self.worktree) + ".done").exists())  # not terminal: gc must not reclaim it

    def test_opencode_inbox_queued_running_terminal_transition(self):
        """Exercises queued (empty /message, /active empty) -> running (/active busy, then user+assistant
        without idle) -> terminal (idle/succeeded), verifying dispatch waits across all phases."""
        msg_calls = {"n": 0}

        def rule(method, path, n):
            if path == "/api/session/active":
                return (200, {"data": {"ses_1": {}} if n == 1 else {}})
            return None

        def msg_fn(state):
            idx = msg_calls["n"]
            msg_calls["n"] += 1
            if idx == 0:
                return []  # queued in inbox
            if idx == 1:
                return [{"type": "assistant"}, {"type": "user", "id": state["prompt_id"]}]  # running, no idle yet
            Path(state["dir"], "RESULT.md").write_text("# Result: oc transition ok\n")
            return [
                {"type": "idle", "outcome": "succeeded"},
                {"type": "assistant"},
                {"type": "user", "id": state["prompt_id"]},
            ]

        calls = self.fake_oc(rule=rule, result=False, messages=msg_fn)
        res = self.oc_run("--timeout", "20")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("# Result: oc transition ok", res.stdout)
        self.assertTrue(Path(str(self.worktree) + ".done").exists())
        self.assertEqual(msg_calls["n"], 3)
        self.assertEqual(sum(1 for c in calls if c[1] == "/api/session/active"), 4)
        self.assertEqual(sum(1 for c in calls if c[1].endswith("/wait")), 4)

    def test_opencode_idle_outcomes(self):
        cases = (
            ("succeeded", [{"type": "idle", "outcome": "succeeded"}, {"type": "assistant"}], 0),
            ("failed", [{"type": "idle", "outcome": "failed", "error": {"message": "boom"}}, {"type": "assistant"}], 1),
            ("interrupted", [{"type": "idle", "outcome": "interrupted"}, {"type": "assistant"}], 1),
            ("assistant-err+idle-failed",
             [{"type": "idle", "outcome": "failed"}, {"type": "assistant", "error": {"message": "bad"}}], 1),
        )
        for label, msgs, want_rc in cases:
            with self.subTest(case=label):
                shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
                self.fake_oc(active_polls=0, messages=lambda st, m=msgs: [*m, {"type": "user", "id": st["prompt_id"]}])
                res = self.oc_run("--timeout", "20")
                self.assertEqual(res.returncode, want_rc, res.stdout + res.stderr)
                self.assertIn("# Result: oc ok", res.stdout)
                self.assertTrue(Path(str(self.worktree) + ".done").exists())

    def test_opencode_stale_assistant_and_prior_turn_idle_not_terminal(self):
        idle_ok = {"type": "idle", "outcome": "succeeded"}
        stale_cases = (
            ("assistant-only", lambda st: [{"type": "assistant"}]),
            ("prior-turn-only-while-queued", lambda st: [
                idle_ok, {"type": "assistant"}, {"type": "user", "id": "msg_old"}]),
            ("prior-idle-before-current-user", lambda st: [
                {"type": "assistant"}, {"type": "user", "id": st["prompt_id"] or "msg_cur"},
                idle_ok, {"type": "assistant"}, {"type": "user", "id": "msg_old"}]),
            ("1a-only-prior-idle-no-user-at-all", lambda st: [idle_ok]),
            ("1b-same-text-different-id", lambda st: [
                idle_ok, {"type": "assistant"}, {"type": "user", "id": "msg_other", "text": st["text"]}]),
        )
        for label, msgs in stale_cases:
            with self.subTest(case=label):
                shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
                self.fake_oc(active_polls=0, messages=msgs)
                res = self.oc_run("--timeout", "1")
                self.assertEqual(res.returncode, 124, res.stdout + res.stderr)
                self.assertIn("interrupted", res.stdout)
                self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_server_order_ties_and_first_idle_closes_execution(self):
        ok, bad = {"type": "idle", "outcome": "succeeded"}, {"type": "idle", "outcome": "failed", "error": {"message": "x"}}
        t = {"time": {"created": 100}}  # every record ties: only the server's sequence order can decide
        cases = (
            ("current-idle-newest", lambda st: [{**ok, **t}, {"type": "user", "id": st["prompt_id"], **t}, {**ok, **t}], 0),
            ("only-an-older-idle-than-the-user", lambda st: [{"type": "user", "id": st["prompt_id"], **t}, {**ok, **t}], None),
            ("2-failed-then-later-succeeded", lambda st: [
                {**ok, **t}, {"type": "user", "id": "msg_next", **t}, {**bad, **t}, {"type": "assistant", **t},
                {"type": "user", "id": st["prompt_id"], **t}], 1),
        )
        for label, msgs, want in cases:
            with self.subTest(case=label):
                shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
                self.fake_oc(active_polls=0, messages=msgs)
                res = self.oc_run("--timeout", "1" if want is None else "20")
                self.assertEqual(res.returncode, 124 if want is None else want, res.stdout + res.stderr)
                self.assertEqual(Path(str(self.worktree) + ".done").exists(), want is not None)

    def test_opencode_idle_does_not_carry_past_later_user(self):
        def msgs(st):
            return [
                {"type": "idle", "outcome": "succeeded"},
                {"type": "user", "id": "msg_next"},
                {"type": "user", "id": st["prompt_id"]},
            ]

        self.fake_oc(active_polls=0, messages=msgs)
        res = self.oc_run("--timeout", "1")
        self.assertEqual(res.returncode, 124, res.stdout + res.stderr)
        self.assertIn("interrupted", res.stdout)
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_prompt_on_page_21_found_within_deadline(self):
        def msgs(st):  # 24 newer records then the user message: page size 1 -> the prompt is on page 25
            return [{"type": "idle", "outcome": "succeeded"}] + [{"type": "assistant"}] * 23 + [{"type": "user", "id": st["prompt_id"]}]

        self.fake_oc(active_polls=0, messages=msgs, page=1)
        res = self.oc_run("--timeout", "30")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue(Path(str(self.worktree) + ".done").exists())

    def test_opencode_2xx_error_envelopes_and_malformed_poll_bodies(self):
        # 2xx error envelope on /prompt must fail fast with 1 (never accepted as success)
        self.fake_oc(lambda m, p, n: (200, {"error": {"message": "bad prompt"}}) if p.endswith("/prompt") else None)
        res = self.oc_run()
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertFalse(Path(str(self.worktree) + ".done").exists())

        # 2xx error envelope on /wait is a reachable application failure.
        shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
        calls = self.fake_oc(lambda m, p, n: (200, {"error": "wait hiccup"}) if p.endswith("/wait") and n == 0 else None)
        res = self.oc_run("--timeout", "20")
        self.assertEqual(res.returncode, 1, res.stderr)
        self.assertEqual(sum(1 for c in calls if c[1].endswith("/wait")), 1)

        # /active error envelope or malformed /message bodies (JSON array, numeric data) must not crash or look idle/done
        bad_poll_cases = (
            ("active-error", lambda m, p, n: (200, {"error": "active boom"}) if p == "/api/session/active" else None),
            ("active-numeric", lambda m, p, n: (200, {"data": 123}) if p == "/api/session/active" else None),
            ("5-active-empty-object", lambda m, p, n: (200, {}) if p == "/api/session/active" else None),
            ("5-active-error-false", lambda m, p, n: (200, {"error": False}) if p == "/api/session/active" else None),
            ("5-message-truncated", lambda m, p, n: (200, b'{"data": [{"type"', {"X-Truncate": "1"}) if p.endswith("/message") else None),
            ("5-active-truncated", lambda m, p, n: (200, b'{"data"', {"X-Truncate": "1"}) if p == "/api/session/active" else None),
            ("message-array", lambda m, p, n: (200, b"[]") if p.endswith("/message") else None),
            ("message-numeric", lambda m, p, n: (200, {"data": 123}) if p.endswith("/message") else None),
            ("message-error", lambda m, p, n: (200, {"error": "msg boom"}) if p.endswith("/message") else None),
        )
        for label, rule in bad_poll_cases:
            with self.subTest(case=label):
                shutil.rmtree(self.repo / ".dispatch", ignore_errors=True)
                calls = self.fake_oc(rule=rule, active_polls=0)
                res = self.oc_run("--timeout", "1")
                if label.endswith("truncated"):
                    self.assertEqual(res.returncode, 124, res.stdout + res.stderr)
                    self.assertIn("timeout after 1s", res.stdout)
                else:
                    self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                    self.assertIn("poll failed", res.stdout)
                self.assertNotIn("Traceback", res.stderr)
                self.assertEqual(calls[-1][1], "/api/session/ses_1/interrupt")
                self.assertFalse(Path(str(self.worktree) + ".done").exists())

    def test_opencode_poll_deadline_recalculated_per_call(self):
        mod = _load_dispatch("dispatch_mod_deadline")
        clock = {"t": 100.0}
        seen_calls = []

        def fake_time():
            return clock["t"]

        def fake_oc_call(method, path, body=None, timeout=60):
            seen_calls.append((method, path, timeout))
            if path == "/api/session":
                return {"data": {"id": "ses_1"}}
            if path.endswith("/prompt"):
                return {"data": {"id": "msg_1"}}
            if path.endswith("/wait") or path == "/api/session/active":
                clock["t"] += 0.9
                return {} if path.endswith("/wait") else {"data": {}}
            if path.endswith("/message"):
                clock["t"] += 0.9
                return {"data": [{"type": "user", "id": "msg_1"}, {"type": "idle", "outcome": "succeeded"}]}
            return {}

        ns = SimpleNamespace(title="t", timeout=1)
        with mock.patch.object(mod.time, "time", side_effect=fake_time), \
             mock.patch.object(mod.time, "sleep"), \
             mock.patch.object(mod, "oc_call", side_effect=fake_oc_call):
            code, terminal = mod.run_opencode(ns, "task", str(self.repo))

        self.assertEqual((code, terminal), (124, False))
        # wait got ~1.0s, active got ~0.1s, /message was skipped once deadline expired, interrupt ran at end
        wait_t = [t for _, p, t in seen_calls if p.endswith("/wait")][0]
        active_t = [t for _, p, t in seen_calls if p == "/api/session/active"][0]
        self.assertAlmostEqual(wait_t, 1.0, places=5)
        self.assertAlmostEqual(active_t, 0.1, places=5)
        self.assertFalse(any(p.endswith("/message") for _, p, _ in seen_calls))
        self.assertEqual(seen_calls[-1][1], "/api/session/ses_1/interrupt")

    def test_e2e_probe_binds_to_own_worktree_and_verifies_commit(self):
        e2e = _load_e2e("e2e_mod")
        git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]
        # Unrelated higher-sorting build-* worktree that MUST NOT be selected or deleted
        decoy = self.repo / ".dispatch" / "build-99999999-999999"
        decoy.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([*git, "worktree", "add", "-b", "dispatch/build-99999999-999999", str(decoy), "HEAD"],
                       cwd=self.repo, check=True, capture_output=True)
        (decoy / "hello.txt").write_text("hello\n")
        (decoy / "RESULT.md").write_text("# Result: decoy\n")
        subprocess.run([*git, "add", "."], cwd=decoy, check=True, capture_output=True)
        subprocess.run([*git, "commit", "-m", "decoy"], cwd=decoy, check=True, capture_output=True)

        fake_script = self.root / "fake_probe_dispatch.py"
        fake_script.write_text("""import os, pathlib, subprocess, sys
repo = pathlib.Path(os.getcwd())
wt = repo / ".dispatch" / "build-20260101-000001"
branch = "dispatch/build-20260101-000001"
git = ["git", "-c", "user.name=test", "-c", "user.email=test@test"]
subprocess.run([*git, "worktree", "add", "-b", branch, str(wt), "HEAD"], cwd=repo, check=True, capture_output=True)
mode = os.environ["PROBE_MODE"]
if mode == "uncommitted_hello":
    (wt / "other.txt").write_text("other\\n")
    (wt / "hello.txt").write_text("hello\\n")
    (wt / "RESULT.md").write_text("# Result: ok\\n")
    subprocess.run([*git, "add", "other.txt"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-m", "other only"], cwd=wt, check=True, capture_output=True)
elif mode == "no_result":
    (wt / "hello.txt").write_text("hello\\n")
    subprocess.run([*git, "add", "hello.txt"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-m", "hello"], cwd=wt, check=True, capture_output=True)
elif mode == "valid":
    (wt / "hello.txt").write_text("hello\\n")
    (wt / "RESULT.md").write_text("# Result: ok\\n")
    subprocess.run([*git, "add", "hello.txt"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-m", "hello"], cwd=wt, check=True, capture_output=True)
elif mode == "detached":
    subprocess.run([*git, "checkout", "-q", "--detach"], cwd=wt, check=True, capture_output=True)
    (wt / "hello.txt").write_text("hello\\n")
    (wt / "RESULT.md").write_text("# Result: detached\\n")
    subprocess.run([*git, "add", "hello.txt"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-m", "hello"], cwd=wt, check=True, capture_output=True)
elif mode == "inherited_result":
    (wt / "hello.txt").write_text("hello\\n")
    subprocess.run([*git, "add", "hello.txt"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "commit", "-m", "hello"], cwd=wt, check=True, capture_output=True)
    subprocess.run([*git, "rm", "--cached", "-q", "RESULT.md"], cwd=wt, check=True, capture_output=True)  # dirty index, file unchanged
elif mode == "stale_marker":
    marker = wt.parent / (wt.name + ".done")
    marker.write_text("")
    os.utime(marker, (1, 1))  # left by an older invocation
    print(f"dispatch: worktree {wt} (branch {branch})")
    sys.exit(124)
elif mode == "unknown_fail":
    print(f"dispatch: worktree {wt} (branch {branch})")
    sys.exit(124)
print(f"dispatch: worktree {wt} (branch {branch})")
(wt.parent / (wt.name + ".done")).write_text("")
""", encoding="utf-8")

        def run_case(mode):
            with mock.patch.dict(os.environ, {"PROBE_MODE": mode}):
                return e2e.run_probe("opencode", "task", 10, dispatch=[sys.executable, str(fake_script)], repo=self.repo)

        # Case 1: uncommitted hello.txt with unrelated committed file must FAIL and bind to own wt (not decoy)
        _, data, err = run_case("uncommitted_hello")
        self.assertIsNone(err)
        self.assertEqual(data["wt"].name, "build-20260101-000001")
        probs = e2e.check_opencode("opencode", data)
        self.assertTrue(any("hello.txt not committed" in p for p in probs), probs)
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)
        self.assertFalse((self.repo / ".dispatch" / "build-20260101-000001.done").exists())

        # Case 2: missing RESULT.md must FAIL
        _, data, err = run_case("no_result")
        self.assertIsNone(err)
        probs = e2e.check_opencode("opencode", data)
        self.assertTrue(any("RESULT.md" in p for p in probs), probs)
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)

        # Case 3: valid run passes and cleanup leaves decoy worktree + branch intact
        _, data, err = run_case("valid")
        self.assertIsNone(err)
        self.assertEqual(e2e.check_opencode("opencode", data), [])
        self.assertTrue(data["terminal"])
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)
        self.assertFalse(data["wt"].exists())
        self.assertFalse((self.repo / ".dispatch" / "build-20260101-000001.done").exists())
        self.assertTrue(decoy.exists())
        self.assertTrue(subprocess.run(["git", "branch", "--list", "dispatch/build-99999999-999999"],
                                       cwd=self.repo, capture_output=True, text=True).stdout.strip())

        # Case 4: cleanup raises on git failure instead of ignoring it
        with self.assertRaises(RuntimeError):
            e2e.cleanup(self.repo / ".dispatch" / "nonexistent-wt", "dispatch/nonexistent-wt", repo=self.repo)

        # Case 5: unknown terminal state (exit 124 without .done) marks terminal=False so worktree is preserved
        _, data, err = run_case("unknown_fail")
        self.assertIsNone(err)
        self.assertFalse(data["terminal"])
        self.assertTrue(data["wt"].exists())
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)

        # Case 6 (finding 3): a marker left by an older invocation is not terminal evidence
        _, data, err = run_case("stale_marker")
        self.assertIsNone(err)
        self.assertFalse(data["terminal"])
        self.assertTrue(data["wt"].exists())
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)

        # Case 7 (finding 4): hello.txt committed on a detached HEAD while the branch stays at the base must FAIL
        _, data, err = run_case("detached")
        self.assertIsNone(err)
        probs = e2e.check_opencode("opencode", data)
        self.assertTrue(any("detached" in p for p in probs), probs)
        self.assertTrue(any("did not advance" in p for p in probs), probs)
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)

        # Case 8 (finding 4): an unchanged inherited RESULT.md with a dirty index is not a fresh result
        (self.repo / "RESULT.md").write_text("# Result: café\n", encoding="utf-8")
        for a in (["add", "RESULT.md"], ["commit", "-m", "inherited result"]):
            subprocess.run([*git, *a], cwd=self.repo, check=True, capture_output=True)
        _, data, err = run_case("inherited_result")
        self.assertIsNone(err)
        probs = e2e.check_opencode("opencode", data)
        self.assertTrue(any("RESULT.md missing" in p for p in probs), probs)
        e2e.cleanup(data["wt"], data["branch"], repo=self.repo)

    def test_reserve_skips_a_stale_done_marker_without_worktree(self):
        """A `.done` left without its worktree must keep the name occupied for a replacement run."""
        mod = _load_dispatch("dispatch_mod_reserve")
        d = self.repo / ".dispatch"
        d.mkdir(exist_ok=True)
        now = 1_800_000_000
        stamp = mod.time.strftime("%Y%m%d-%H%M%S", mod.time.localtime(now))
        marker = d / f"build-{stamp}.done"
        marker.write_text("")
        got_stamp, wt = mod.reserve(str(self.repo), "build", now=now)
        self.assertNotEqual(got_stamp, stamp)
        self.assertFalse(Path(wt + ".done").exists())
        self.assertTrue(marker.exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
