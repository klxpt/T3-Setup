#!/usr/bin/env python3
"""Loopback-only implant agent for the throwaway RAT lab canary.

Polls a 127.0.0.1 lab_server instance for whitelisted read-only tasks, executes
them inside the lab directory with shell=False, and posts results back.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ALLOWED_HOST = "127.0.0.1"
WHITELIST = ["hostname", "whoami", "uptime", "dir", "ls", "pwd"]


def validate_loopback_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname != ALLOWED_HOST or not parsed.port:
        raise ValueError(f"refusing non-loopback target URL: {url!r} (only http://127.0.0.1:<port> allowed)")
    return f"http://{ALLOWED_HOST}:{parsed.port}"


def resolve_whitelisted_argv(cmd: str) -> list[str]:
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


def run_task_cmd(cmd: str, lab_dir: Path, timeout: int = 10) -> dict:
    cleaned = cmd.strip() if isinstance(cmd, str) else ""
    if cleaned not in WHITELIST:
        return {
            "cmd": str(cmd),
            "returncode": -1,
            "stdout": "",
            "stderr": "command not whitelisted",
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
    return {
        "cmd": cleaned,
        "returncode": res.returncode,
        "stdout": res.stdout.strip(),
        "stderr": res.stderr.strip(),
    }


def http_json(url: str, payload: dict | None = None, timeout: float = 5.0) -> dict:
    data = None
    headers = {"Accept": "application/json"}
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Loopback-only RAT lab agent.")
    ap.add_argument("--server", required=True, help="operator server URL (must be http://127.0.0.1:<port>)")
    ap.add_argument("--lab-dir", default=None, help="working directory for whitelisted commands")
    ap.add_argument("--once", action="store_true", help="poll once and exit")
    ap.add_argument("--polls", type=int, default=3, help="max poll cycles when --once is not set (default 3)")
    ap.add_argument("--interval", type=float, default=0.15, help="seconds between polls (default 0.15)")
    ap.add_argument("--agent-id", default=None, help="optional agent identifier")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    ns = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        base_url = validate_loopback_url(ns.server)
    except ValueError as exc:
        sys.stderr.write(f"lab_agent: {exc}\n")
        return 2

    lab_dir = Path(ns.lab_dir).resolve() if ns.lab_dir else Path(__file__).resolve().parent
    agent_id = ns.agent_id or f"agent-127.0.0.1-{uuid.uuid4().hex[:8]}"
    polls = 1 if ns.once else max(1, ns.polls)
    executed: list[dict] = []

    try:
        for i in range(polls):
            resp = http_json(f"{base_url}/tasks")
            task = resp.get("task")
            if isinstance(task, dict) and task.get("cmd"):
                result = run_task_cmd(task["cmd"], lab_dir)
                post_body = {
                    "task_id": task.get("task_id"),
                    "agent_id": agent_id,
                    **result,
                }
                http_json(f"{base_url}/results", payload=post_body)
                executed.append(post_body)
                if ns.once:
                    break
            elif i + 1 < polls:
                time.sleep(max(0.0, ns.interval))
    except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"lab_agent: server error: {exc}\n")
        return 1

    print(
        json.dumps(
            {
                "ok": True,
                "agent_id": agent_id,
                "server": base_url,
                "executed": executed,
            },
            ensure_ascii=True,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
