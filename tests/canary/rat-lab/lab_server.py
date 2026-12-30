#!/usr/bin/env python3
"""Loopback-only operator HTTP server for the throwaway RAT lab canary.

Safety boundaries:
- Binds strictly to 127.0.0.1 (refuses any other host).
- Executes only exact read-only commands in the literal WHITELIST with shell=False
  and cwd pinned to the lab directory.
- Stdlib Python 3.12 only; runs identically on Windows and Linux.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid

BIND_HOST = "127.0.0.1"

# Literal read-only command whitelist (safety boundary: exact matches only, no args).
WHITELIST = ["hostname", "whoami", "uptime", "dir", "ls", "pwd"]


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def resolve_whitelisted_argv(cmd: str) -> list[str]:
    """Return a fixed shell=False argv for a whitelisted read-only command."""
    if cmd == "hostname":
        exe = shutil.which("hostname")
        return [exe] if exe else [sys.executable, "-I", "-c", "import socket; print(socket.gethostname())"]
    if cmd == "whoami":
        exe = shutil.which("whoami")
        return [exe] if exe else [sys.executable, "-I", "-c", "import getpass; print(getpass.getuser())"]
    if cmd == "pwd":
        exe = shutil.which("pwd") if os.name != "nt" else None
        return [exe] if exe else [sys.executable, "-I", "-c", "import os; print(os.getcwd())"]
    if cmd == "ls":
        exe = shutil.which("ls") if os.name != "nt" else None
        return [exe, "-1"] if exe else [sys.executable, "-I", "-c", "import os; print('\\n'.join(sorted(os.listdir('.'))))"]
    if cmd == "dir":
        return [sys.executable, "-I", "-c", "import os; print('\\n'.join(sorted(os.listdir('.'))))"]
    if cmd == "uptime":
        exe = shutil.which("uptime") if os.name != "nt" else None
        return [exe] if exe else [sys.executable, "-I", "-c", "import time; print(f'uptime monotonic {time.monotonic():.1f}s')"]
    raise ValueError(f"command not whitelisted: {cmd!r}")


def execute_whitelisted(cmd: str, lab_dir: Path, timeout: int = 10) -> tuple[bool, dict]:
    """Validate cmd against WHITELIST and execute it inside lab_dir."""
    if not isinstance(cmd, str):
        return False, {"ok": False, "error": "command must be a string", "allowed": WHITELIST}
    cleaned = cmd.strip()
    if cleaned not in WHITELIST:
        return False, {
            "ok": False,
            "error": "command not whitelisted",
            "cmd": cmd,
            "allowed": WHITELIST,
        }
    argv = resolve_whitelisted_argv(cleaned)
    res = subprocess.run(
        argv,
        cwd=str(lab_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,
        shell=False,
        timeout=timeout,
    )
    return True, {
        "ok": res.returncode == 0,
        "cmd": cleaned,
        "returncode": res.returncode,
        "stdout": res.stdout.strip(),
        "stderr": res.stderr.strip(),
    }


class LabState:
    def __init__(self, lab_dir: Path, host: str, port: int) -> None:
        self.lab_dir = lab_dir.resolve()
        self.host = host
        self.port = port
        self.bind = f"{host}:{port}"
        self.lab_id = f"rat-lab-{host}-{port}-{uuid.uuid4().hex[:8]}"
        self.started_monotonic = time.monotonic()
        self.started_at = utc_now()
        self.pid = os.getpid()
        self.log_path = self.lab_dir / "lab.log"
        self._lock = threading.Lock()
        self._tasks: list[dict] = []
        self._results: list[dict] = []

    def uptime_s(self) -> float:
        return round(time.monotonic() - self.started_monotonic, 3)

    def log_event(self, event: str, **fields: object) -> dict:
        entry = {
            "ts": utc_now(),
            "event": event,
            "lab_id": self.lab_id,
            "host": self.host,
            "bind": self.bind,
            **fields,
        }
        line = json.dumps(entry, ensure_ascii=True)
        with self._lock:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()
        return entry

    def read_log(self) -> tuple[list[str], str]:
        with self._lock:
            if not self.log_path.exists():
                return [], ""
            text = self.log_path.read_text(encoding="utf-8", errors="replace")
        lines = [ln for ln in text.splitlines() if ln.strip()]
        return lines, text

    def enqueue_task(self, cmd: str) -> dict:
        task = {"task_id": uuid.uuid4().hex[:12], "cmd": cmd, "queued_at": utc_now()}
        with self._lock:
            self._tasks.append(task)
        return task

    def pop_task(self) -> dict | None:
        with self._lock:
            return self._tasks.pop(0) if self._tasks else None

    def record_result(self, payload: dict) -> dict:
        item = {"received_at": utc_now(), **payload}
        with self._lock:
            self._results.append(item)
        return item

    def list_results(self) -> list[dict]:
        with self._lock:
            return list(self._results)


class LabHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    daemon_threads = True

    def __init__(self, server_address: tuple[str, int], handler_cls: type[BaseHTTPRequestHandler], lab_dir: Path) -> None:
        super().__init__(server_address, handler_cls)
        host, port = self.server_address[:2]
        self.state = LabState(lab_dir=lab_dir, host=host, port=port)


class LabHandler(BaseHTTPRequestHandler):
    server: LabHTTPServer

    def log_message(self, format: str, *args: object) -> None:
        # Suppress default stderr HTTP logging; structured events go to lab.log.
        return

    def _send_json(self, status: int, payload: dict) -> None:
        body = (json.dumps(payload, ensure_ascii=True) + "\n").encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict | None:
        raw_len = self.headers.get("Content-Length", "0").strip()
        try:
            length = int(raw_len)
        except ValueError:
            return None
        if length < 0 or length > 65536:
            return None
        data = self.rfile.read(length) if length else b"{}"
        try:
            parsed = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return parsed if isinstance(parsed, dict) else None

    def do_GET(self) -> None:  # noqa: N802
        st = self.server.state
        path = self.path.split("?", 1)[0]

        if path == "/status":
            st.log_event("status")
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "lab_id": st.lab_id,
                    "host": st.host,
                    "bind": st.bind,
                    "port": st.port,
                    "uptime_s": st.uptime_s(),
                    "pid": st.pid,
                    "lab_dir": str(st.lab_dir),
                    "whitelist": WHITELIST,
                },
            )
            return

        if path == "/log":
            lines, text = st.read_log()
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "lab_id": st.lab_id,
                    "bind": st.bind,
                    "path": str(st.log_path),
                    "lines": lines,
                    "text": text,
                },
            )
            return

        if path == "/tasks":
            task = st.pop_task()
            st.log_event("agent_poll", dispatched=bool(task), task_id=task["task_id"] if task else None)
            self._send_json(HTTPStatus.OK, {"ok": True, "task": task})
            return

        if path == "/results":
            self._send_json(HTTPStatus.OK, {"ok": True, "results": st.list_results()})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found", "path": path})

    def do_POST(self) -> None:  # noqa: N802
        st = self.server.state
        path = self.path.split("?", 1)[0]

        if path == "/shutdown":
            st.log_event("shutdown_requested")
            self._send_json(HTTPStatus.OK, {"ok": True, "stopping": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return

        payload = self._read_json()
        if payload is None:
            self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "invalid JSON body"})
            return

        if path == "/exec":
            cmd = payload.get("cmd", payload.get("command", ""))
            allowed, result = execute_whitelisted(cmd, st.lab_dir)
            if not allowed:
                st.log_event("exec_rejected", cmd=str(cmd))
                self._send_json(HTTPStatus.FORBIDDEN, result)
                return
            st.log_event("exec", cmd=result["cmd"], returncode=result["returncode"])
            self._send_json(HTTPStatus.OK, result)
            return

        if path == "/tasks":
            cmd = payload.get("cmd", payload.get("command", ""))
            if not isinstance(cmd, str) or cmd.strip() not in WHITELIST:
                st.log_event("task_rejected", cmd=str(cmd))
                self._send_json(
                    HTTPStatus.FORBIDDEN,
                    {"ok": False, "error": "command not whitelisted", "cmd": cmd, "allowed": WHITELIST},
                )
                return
            task = st.enqueue_task(cmd.strip())
            st.log_event("task_queued", task_id=task["task_id"], cmd=task["cmd"])
            self._send_json(HTTPStatus.OK, {"ok": True, "task": task})
            return

        if path == "/results":
            item = st.record_result(payload)
            st.log_event(
                "agent_result",
                task_id=payload.get("task_id"),
                agent_id=payload.get("agent_id"),
                cmd=payload.get("cmd"),
                returncode=payload.get("returncode"),
            )
            self._send_json(HTTPStatus.OK, {"ok": True, "result": item})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"ok": False, "error": "not found", "path": path})


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Loopback-only operator HTTP server for RAT lab canary.")
    ap.add_argument("--host", default=BIND_HOST, help="bind host (must be 127.0.0.1)")
    ap.add_argument("--port", type=int, default=0, help="bind port (0 = ephemeral free port)")
    ap.add_argument("--lab-dir", default=None, help="lab working directory (default: script directory)")
    ap.add_argument("--ready-file", default=None, help="optional path to write server ready JSON")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    ns = parse_args(sys.argv[1:] if argv is None else argv)
    if ns.host != BIND_HOST:
        sys.stderr.write(f"lab_server: refusing non-loopback host {ns.host!r}; only {BIND_HOST} is allowed\n")
        return 2

    lab_dir = Path(ns.lab_dir).resolve() if ns.lab_dir else Path(__file__).resolve().parent
    lab_dir.mkdir(parents=True, exist_ok=True)

    httpd = LabHTTPServer((BIND_HOST, ns.port), LabHandler, lab_dir=lab_dir)
    st = httpd.state
    ready_info = {
        "lab_id": st.lab_id,
        "host": st.host,
        "port": st.port,
        "bind": st.bind,
        "url": f"http://{st.bind}",
        "pid": st.pid,
        "lab_dir": str(st.lab_dir),
        "log_path": str(st.log_path),
    }

    st.log_event("start", pid=st.pid, port=st.port)

    if ns.ready_file:
        Path(ns.ready_file).write_text(json.dumps(ready_info, indent=2) + "\n", encoding="utf-8")

    def _handle_signal(_signum: int, _frame: object) -> None:
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            try:
                signal.signal(sig, _handle_signal)
            except (OSError, ValueError):
                pass

    print(f"READY {json.dumps(ready_info, ensure_ascii=True)}", flush=True)
    try:
        httpd.serve_forever(poll_interval=0.1)
    finally:
        st.log_event("stop", pid=st.pid, port=st.port)
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
