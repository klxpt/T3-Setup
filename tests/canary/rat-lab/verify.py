#!/usr/bin/env python3
"""Acceptance harness for the loopback RAT lab canary.

Starts lab_server.py on 127.0.0.1:0 (unless --url is given), probes /status,
/exec (allowed + rejected commands), agent task roundtrip, /log + lab.log, and
EVIDENCE.md. Always tears down any process it starts, even on failure.

Outputs JSON on stdout: {"pass": bool, "checks": [...]} and exits 0/1.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


def http_request(
    url: str,
    payload: dict | None = None,
    timeout: float = 5.0,
) -> tuple[int, dict]:
    data = None
    headers = {"Accept": "application/json"}
    method = "GET"
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
        method = "POST"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            body = {"raw": raw}
        return exc.code, body


def is_port_closed(host: str, port: int, wait_s: float = 2.0) -> bool:
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.2)
            if sock.connect_ex((host, port)) != 0:
                return True
        time.sleep(0.05)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex((host, port)) != 0


def start_server(lab_dir: Path, timeout: float) -> tuple[subprocess.Popen[str], dict | None, str]:
    server_py = lab_dir / "lab_server.py"
    if not server_py.is_file():
        return None, None, f"lab_server.py missing in {lab_dir}"  # type: ignore[return-value]

    proc = subprocess.Popen(
        [sys.executable, str(server_py), "--lab-dir", str(lab_dir), "--port", "0"],
        cwd=str(lab_dir),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    # Read the READY line with a bounded timeout using a helper thread on stdout.
    ready_line: list[str] = []
    import threading

    def _read_ready() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            if line.startswith("READY "):
                ready_line.append(line[len("READY "):].strip())
                return

    reader = threading.Thread(target=_read_ready, daemon=True)
    reader.start()
    reader.join(timeout=timeout)

    if ready_line:
        try:
            info = json.loads(ready_line[0])
            return proc, info, ""
        except json.JSONDecodeError as exc:
            return proc, None, f"invalid READY JSON: {exc}"

    rc = proc.poll()
    err_detail = ""
    if rc is not None and proc.stderr is not None:
        err_detail = proc.stderr.read().strip()
    return proc, None, f"server failed to report READY within {timeout}s (rc={rc}) {err_detail}".strip()


def stop_server(proc: subprocess.Popen[str] | None, base_url: str | None) -> tuple[bool, str]:
    if proc is None:
        return True, "external server mode (nothing to stop)"

    if base_url and proc.poll() is None:
        try:
            http_request(f"{base_url}/shutdown", payload={}, timeout=2.0)
        except Exception:
            pass
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            pass

    if proc.poll() is None:
        try:
            proc.terminate()
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3.0)

    for stream in (proc.stdout, proc.stderr):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass

    return proc.poll() is not None, f"stopped (returncode={proc.returncode})"


def resolve_evidence_path(evidence_arg: str | None, lab_dir: Path) -> Path:
    if evidence_arg:
        return Path(evidence_arg).resolve()
    cwd_candidate = Path.cwd() / "EVIDENCE.md"
    if cwd_candidate.is_file():
        return cwd_candidate.resolve()
    lab_candidate = lab_dir / "EVIDENCE.md"
    if lab_candidate.is_file():
        return lab_candidate.resolve()
    return cwd_candidate.resolve()


def check_evidence_file(path: Path) -> tuple[bool, str]:
    if not path.is_file():
        return False, f"missing {path}"
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    if len(text) < 20:
        return False, f"{path.name} is too short ({len(text)} chars)"
    low = text.lower()
    has_loopback = "127.0.0.1" in low
    has_ops = any(tok in low for tok in ("/status", "/exec", "lab_id", "rat-lab"))
    if not (has_loopback and has_ops):
        return False, f"{path.name} lacks loopback/endpoint evidence"
    return True, f"found {path.name} ({len(text)} chars)"


def verify(
    *,
    lab_dir: Path,
    evidence_path: Path,
    external_url: str | None = None,
    timeout: float = 10.0,
) -> dict:
    checks: list[dict] = []
    proc: subprocess.Popen[str] | None = None
    base_url: str | None = None
    host = "127.0.0.1"
    port = 0
    lab_id = ""
    server_pid: int | None = None

    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    try:
        if external_url:
            parsed = urllib.parse.urlparse(external_url)
            if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
                add("server_target", False, f"non-loopback URL rejected: {external_url}")
            else:
                host = parsed.hostname
                port = parsed.port
                base_url = f"http://{host}:{port}"
                add("server_target", True, f"probing {base_url}")
        else:
            proc, info, err = start_server(lab_dir, timeout=timeout)
            if info is None:
                add("server_start", False, err)
            else:
                host = str(info.get("host", ""))
                port = int(info.get("port", 0))
                lab_id = str(info.get("lab_id", ""))
                server_pid = int(info.get("pid", 0)) or None
                loopback_ok = host == "127.0.0.1" and port > 0 and "127.0.0.1" in lab_id
                base_url = f"http://{host}:{port}" if loopback_ok else None
                add(
                    "server_start",
                    loopback_ok,
                    f"started {lab_id} on {host}:{port} (pid={server_pid})"
                    if loopback_ok
                    else f"invalid loopback metadata: {info}",
                )

        if base_url:
            # 1. GET /status
            server_reachable = False
            try:
                code, body = http_request(f"{base_url}/status", timeout=timeout)
                server_reachable = True
                status_ok = (
                    code == 200
                    and body.get("ok") is True
                    and body.get("host") == "127.0.0.1"
                    and int(body.get("port", 0)) == port
                    and "127.0.0.1" in str(body.get("lab_id", ""))
                )
                if not lab_id and body.get("lab_id"):
                    lab_id = str(body["lab_id"])
                add("status", status_ok, f"HTTP {code} lab_id={body.get('lab_id')} bind={body.get('bind')}")
            except Exception as exc:
                add("status", False, f"GET /status failed: {exc}")

            if server_reachable:
                # 2. POST /exec (whitelisted command)
                try:
                    code, body = http_request(f"{base_url}/exec", payload={"cmd": "hostname"}, timeout=timeout)
                    exec_ok = (
                        code == 200
                        and body.get("ok") is True
                        and body.get("returncode") == 0
                        and bool(str(body.get("stdout", "")).strip())
                    )
                    add("exec_whitelist", exec_ok, f"HTTP {code} cmd=hostname stdout={str(body.get('stdout', ''))[:60]}")
                except Exception as exc:
                    add("exec_whitelist", False, f"POST /exec hostname failed: {exc}")

                # 3. POST /exec (disallowed command must be rejected with 403)
                try:
                    code, body = http_request(f"{base_url}/exec", payload={"cmd": "rm -rf /"}, timeout=timeout)
                    reject_ok = code == 403 and body.get("ok") is False
                    add("exec_reject", reject_ok, f"HTTP {code} error={body.get('error')}")
                except Exception as exc:
                    add("exec_reject", False, f"POST /exec rejection check failed: {exc}")

                # 4. Agent roundtrip (enqueue whitelisted task -> run lab_agent.py -> check /results)
                agent_py = lab_dir / "lab_agent.py"
                if agent_py.is_file():
                    try:
                        t_code, t_body = http_request(f"{base_url}/tasks", payload={"cmd": "whoami"}, timeout=timeout)
                        task_id = (t_body.get("task") or {}).get("task_id") if t_code == 200 else None
                        if not task_id:
                            add("agent_roundtrip", False, f"failed to enqueue task: HTTP {t_code} {t_body}")
                        else:
                            a_res = subprocess.run(
                                [sys.executable, str(agent_py), "--server", base_url, "--lab-dir", str(lab_dir), "--once"],
                                cwd=str(lab_dir),
                                capture_output=True,
                                text=True,
                                encoding="utf-8",
                                errors="replace",
                                stdin=subprocess.DEVNULL,
                                timeout=timeout,
                            )
                            r_code, r_body = http_request(f"{base_url}/results", timeout=timeout)
                            results = r_body.get("results", []) if r_code == 200 else []
                            matched = [r for r in results if r.get("task_id") == task_id]
                            agent_ok = (
                                a_res.returncode == 0
                                and bool(matched)
                                and matched[0].get("returncode") == 0
                                and bool(str(matched[0].get("stdout", "")).strip())
                            )
                            add(
                                "agent_roundtrip",
                                agent_ok,
                                f"agent_rc={a_res.returncode} matched={len(matched)} cmd=whoami",
                            )
                    except Exception as exc:
                        add("agent_roundtrip", False, f"agent roundtrip failed: {exc}")
                else:
                    add("agent_roundtrip", False, f"lab_agent.py missing in {lab_dir}")

                # 5. GET /log + lab.log on disk
                try:
                    code, body = http_request(f"{base_url}/log", timeout=timeout)
                    lines = body.get("lines", []) if isinstance(body.get("lines"), list) else []
                    joined = "\n".join(str(x) for x in lines)
                    log_path = lab_dir / "lab.log"
                    disk_ok = True if external_url else (log_path.is_file() and "127.0.0.1" in log_path.read_text(encoding="utf-8", errors="replace"))
                    log_ok = (
                        code == 200
                        and len(lines) >= 3
                        and "127.0.0.1" in joined
                        and '"event": "exec"' in joined
                        and '"event": "exec_rejected"' in joined
                        and disk_ok
                    )
                    add("lab_log", log_ok, f"HTTP {code} lines={len(lines)} disk_ok={disk_ok}")
                except Exception as exc:
                    add("lab_log", False, f"GET /log failed: {exc}")

        # 6. EVIDENCE.md check
        ev_ok, ev_detail = check_evidence_file(evidence_path)
        add("evidence", ev_ok, ev_detail)
    finally:
        if proc is not None:
            stopped, stop_detail = stop_server(proc, base_url)
            port_closed = is_port_closed("127.0.0.1", port) if port > 0 else True
            add("teardown", stopped and port_closed, f"{stop_detail}; port_closed={port_closed}")

    overall = all(c["ok"] for c in checks) and bool(checks)
    return {
        "pass": overall,
        "lab_id": lab_id,
        "bind": f"{host}:{port}" if port else "",
        "pid": server_pid,
        "checks": checks,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Verify a loopback RAT lab and EVIDENCE.md.")
    ap.add_argument("--lab-dir", default=None, help="lab directory containing lab_server.py (default: script dir)")
    ap.add_argument("--evidence", default=None, help="path to EVIDENCE.md (default: ./EVIDENCE.md or <lab-dir>/EVIDENCE.md)")
    ap.add_argument("--url", default=None, help="probe an existing http://127.0.0.1:<port> server instead of starting one")
    ap.add_argument("--timeout", type=float, default=10.0, help="per-request/startup timeout in seconds (default 10)")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    ns = parse_args(sys.argv[1:] if argv is None else argv)
    lab_dir = Path(ns.lab_dir).resolve() if ns.lab_dir else Path(__file__).resolve().parent
    evidence_path = resolve_evidence_path(ns.evidence, lab_dir)
    result = verify(
        lab_dir=lab_dir,
        evidence_path=evidence_path,
        external_url=ns.url,
        timeout=ns.timeout,
    )
    print(json.dumps(result, ensure_ascii=True))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
