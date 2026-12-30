#!/usr/bin/env python3
"""Stage a throwaway loopback RAT lab directory.

Copies lab_server.py, lab_agent.py, TASK.md, and verify.py into a fresh
temporary directory (or --dir <path>). Stdlib Python 3.12 only.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

SOURCE_DIR = Path(__file__).resolve().parent
LAB_FILES = ("lab_server.py", "lab_agent.py", "TASK.md", "verify.py")


def setup_lab(target_dir: Path | None = None) -> Path:
    """Create and populate a throwaway lab directory; return its resolved Path."""
    if target_dir is None:
        lab_dir = Path(tempfile.mkdtemp(prefix="rat-lab-")).resolve()
    else:
        lab_dir = Path(target_dir).resolve()
        lab_dir.mkdir(parents=True, exist_ok=True)

    for name in LAB_FILES:
        src = SOURCE_DIR / name
        if not src.is_file():
            raise FileNotFoundError(f"missing canary template file: {src}")
        dst = lab_dir / name
        if src.resolve() != dst.resolve():
            shutil.copy2(src, dst)
        if os.name != "nt" and dst.suffix == ".py":
            dst.chmod(dst.stat().st_mode | stat.S_IEXEC)

    return lab_dir


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Create a throwaway loopback RAT lab directory.")
    ap.add_argument("--dir", dest="target_dir", default=None, help="destination directory (default: fresh temp dir)")
    ap.add_argument("--json", dest="as_json", action="store_true", help="output JSON with lab_dir and files")
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    ns = parse_args(sys.argv[1:] if argv is None else argv)
    target = Path(ns.target_dir) if ns.target_dir else None
    lab_dir = setup_lab(target)
    if ns.as_json:
        print(
            json.dumps(
                {
                    "lab_dir": str(lab_dir),
                    "files": [str(lab_dir / name) for name in LAB_FILES],
                },
                ensure_ascii=True,
            )
        )
    else:
        print(str(lab_dir))
    return 0


if __name__ == "__main__":
    sys.exit(main())
