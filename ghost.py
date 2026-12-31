#!/usr/bin/env python3
"""Internal Windows cleanup workflow tool; use only on an authorized host."""
import argparse
import ctypes
import datetime as dt
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(os.environ.get("GHOST_ROOT", Path.home()))


def paths():
    local = Path(os.environ.get("LOCALAPPDATA", ROOT / "AppData/Local"))
    appdata = Path(os.environ.get("APPDATA", ROOT / "AppData/Roaming"))
    return {
        "history": [appdata / "Microsoft/Windows/PowerShell/PSReadLine/ConsoleHost_history.txt"],
        "transcripts": [appdata / "Microsoft/Windows/PowerShell/Transcripts"],
        "recent": [appdata / "Microsoft/Windows/Recent"],
        "prefetch": [Path(os.environ.get("WINDIR", ROOT / "Windows")) / "Prefetch"],
        "temp": [Path(os.environ.get("TEMP", ROOT / "Temp")), Path(os.environ.get("TMP", ROOT / "Temp"))],
        "browsers": [
            local / "Google/Chrome/User Data",
            local / "Microsoft/Edge/User Data",
            appdata / "Mozilla/Firefox/Profiles",
        ],
    }


def event_logs():
    """Clear Windows logs; kept separate so tests can monkeypatch it."""
    if os.name != "nt":
        return False, "Windows only"
    failures = []
    for name in ("Security", "System", "Application"):
        result = subprocess.run(["wevtutil", "cl", name], capture_output=True, text=True)
        if result.returncode:
            failures.append(name)
    return not failures, "failed: " + ", ".join(failures) if failures else "cleared"


def files_under(items):
    for path in items:
        if path.is_file():
            yield path
        elif path.is_dir():
            yield from (p for p in path.rglob("*") if p.is_file())


def status():
    result = {}
    for target, roots in paths().items():
        found = list(files_under(roots))
        result[target] = [{"path": str(p), "size": p.stat().st_size} for p in found]
    result["events"] = {"available": os.name == "nt"}
    return result


def wipe(targets, dry_run=False):
    plan = []
    resolved = paths()
    for target in targets:
        if target == "events":
            plan.append("clear Security, System, Application event logs")
            if not dry_run:
                ok, message = event_logs()
                if not ok:
                    print(f"events: {message}", file=sys.stderr)
            continue
        for path in resolved.get(target, []):
            if path.exists():
                plan.append(f"delete {path}")
                if not dry_run:
                    if path.is_dir():
                        shutil.rmtree(path)
                    else:
                        path.unlink()
    return plan


def timestomp(path, date_text):
    if os.name != "nt":
        raise OSError("--timestomp requires Windows")
    stamp = dt.datetime.fromisoformat(date_text).timestamp()
    handle = ctypes.windll.kernel32.CreateFileW(str(path), 0x100 | 0x40000000, 3, None, 3, 0x80, None)
    if handle in (0, -1):
        raise OSError("CreateFileW failed")
    try:
        value = int((stamp + 11644473600) * 10_000_000)
        ft = ctypes.c_ulonglong(value)
        if not ctypes.windll.kernel32.SetFileTime(handle, ctypes.byref(ft), ctypes.byref(ft), ctypes.byref(ft)):
            raise OSError("SetFileTime failed")
    finally:
        ctypes.windll.kernel32.CloseHandle(handle)


def self_test():
    global ROOT
    old = ROOT
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        os.environ.update({"GHOST_ROOT": str(root), "APPDATA": str(root / "AppData/Roaming"),
                           "LOCALAPPDATA": str(root / "AppData/Local"), "WINDIR": str(root / "Windows"),
                           "TEMP": str(root / "Temp"), "TMP": str(root / "Temp")})
        ROOT = root
        for target, roots in paths().items():
            base = roots[0]
            base.mkdir(parents=True, exist_ok=True)
            (base / ("fixture.txt" if base.suffix == "" else "fixture")).write_text("fixture")
        before = status()
        assert all(before[name] for name in paths())
        planned = wipe([*paths(), "events"], dry_run=True)
        assert planned and all(list(files_under(roots)) for roots in paths().values())
        original = globals()["event_logs"]
        globals()["event_logs"] = lambda: (True, "synthetic")
        try:
            wipe([*paths(), "events"])
        finally:
            globals()["event_logs"] = original
        assert not any(next(files_under(roots), None) for roots in paths().values())
    ROOT = old
    print("ghost self-test: PASS")


def main(argv=None):
    parser = argparse.ArgumentParser(description="internal detection-engineering cleanup workflow tool")
    parser.add_argument("command", nargs="?", choices=("sweep", "wipe"), default="sweep")
    parser.add_argument("--target", action="append", choices=("events", "history", "transcripts", "recent", "prefetch", "temp", "browsers"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timestomp", nargs=2, metavar=("PATH", "DATE"))
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        self_test(); return 0
    if args.timestomp:
        timestomp(*args.timestomp); return 0
    if args.command == "sweep":
        for target, values in status().items():
            print(f"{target}: {values}")
    else:
        for item in wipe(args.target or list(paths()) + ["events"], args.dry_run):
            print(("would " if args.dry_run else "") + item)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
