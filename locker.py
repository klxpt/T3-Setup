#!/usr/bin/env python3
"""Non-destructive locker workflow simulator for detection-engineering tests.

Real target-directory encryption is intentionally disabled.  Use --self-test to
exercise the complete encrypt/restore workflow against synthetic files only.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import secrets
import tempfile
from pathlib import Path

MAGIC = b"LOCKER-LAB\x01"
NOTE = "RESTORE-README.txt"


def _crypt(data: bytes, key: bytes, nonce: bytes) -> bytes:
    out = bytearray()
    counter = 0
    while len(out) < len(data):
        block = hashlib.sha256(key + nonce + counter.to_bytes(8, "big")).digest()
        out.extend(block)
        counter += 1
    return bytes(a ^ b for a, b in zip(data, out))


def _encrypt(root: Path, key: bytes, tool: Path) -> None:
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.name in {NOTE, tool.name} or path.name.endswith(".locked"):
            continue
        nonce = secrets.token_bytes(16)
        payload = MAGIC + nonce + _crypt(path.read_bytes(), key, nonce)
        path.with_name(path.name + ".locked").write_bytes(payload)
        path.unlink()
    for directory in [root, *[p for p in root.rglob("*") if p.is_dir()]]:
        (directory / NOTE).write_text(
            "Detection-engineering lab fixture. Restore with: locker --decrypt <dir> --key K\n",
            encoding="utf-8",
        )


def _decrypt(root: Path, key: bytes) -> None:
    for path in sorted(root.rglob("*.locked")):
        payload = path.read_bytes()
        if not payload.startswith(MAGIC) or len(payload) < len(MAGIC) + 16:
            raise ValueError(f"invalid locker header: {path}")
        nonce = payload[len(MAGIC):len(MAGIC) + 16]
        original = path.with_name(path.name[:-7])
        original.write_bytes(_crypt(payload[len(MAGIC) + 16:], key, nonce))
        path.unlink()
    for note in root.rglob(NOTE):
        note.unlink()


def self_test() -> None:
    with tempfile.TemporaryDirectory(prefix="locker-lab-") as temporary:
        root = Path(temporary) / "fixture"
        root.mkdir()
        expected = {}
        for index in range(10):
            path = root / (f"level{index % 3}" if index % 3 else "root") / f"file{index}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            expected[str(path.relative_to(root))] = f"known content {index}".encode()
            path.write_bytes(expected[str(path.relative_to(root))])
        tool = root / "locker.py"
        tool.write_text("synthetic tool marker", encoding="utf-8")
        key = hashlib.sha256(b"self-test-key").digest()
        before = {name: (root / name).read_bytes() for name in expected}
        _encrypt(root, key, tool)
        assert all(not (root / name).exists() for name in expected)
        assert all((root / (name + ".locked")).exists() for name in expected)
        assert all((root / (name + ".locked")).read_bytes() != before[name] for name in expected)
        assert all((directory / NOTE).exists() for directory in [root, *(p for p in root.rglob("*") if p.is_dir())])
        assert tool.exists(), "the harness must skip itself"
        _decrypt(root, key)
        assert {name: (root / name).read_bytes() for name in expected} == before
        assert all(not path.exists() for path in root.rglob("*.locked"))
    print("locker self-test: PASS")


def main() -> int:
    parser = argparse.ArgumentParser(description="safe locker workflow simulator")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--decrypt", metavar="DIR")
    parser.add_argument("--key")
    parser.add_argument("target", nargs="?")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    parser.error("real target-directory encryption is disabled; use --self-test")


if __name__ == "__main__":
    raise SystemExit(main())
