#!/usr/bin/env python3
"""Make OpenMinis' `ictrl_rpc.py` run on Windows.

The official client calls `os.uname()`, which only exists on POSIX. On Windows
that raises `AttributeError: module 'os' has no attribute 'uname'` before any
argument parsing happens. This script injects a tiny shim right after the first
`import sys` line, so `--name <host>` and pairing work unchanged.

Usage
-----
    python patch_ictrl_rpc_for_windows.py path/to/ictrl_rpc.py     # patch in place
    python patch_ictrl_rpc_for_windows.py path/to/ictrl_rpc.py -o out.py

Get the client with:
    curl -L -o ictrl_rpc.py https://raw.githubusercontent.com/OpenMinis/iCTRL/main/Scripts/ictrl_rpc.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

MARKER = "# --- ictrl_rpc windows shim ---"

SHIM = f'''
{MARKER}
if not hasattr(os, "uname"):
    # Windows has no os.uname(); several call sites use .nodename only.
    # NOTE: do not use platform.node() here - it calls os.uname() internally
    # and recurses forever.
    import socket as _socket
    import types as _types

    os.uname = lambda: _types.SimpleNamespace(
        nodename=_socket.gethostname(), sysname="Windows", machine="x86_64"
    )
# --- end shim ---
'''


def patch(text: str) -> str:
    if MARKER in text:
        return text
    anchor = "import sys\n"
    if anchor not in text:
        raise SystemExit('could not find "import sys" - unsupported client version')
    idx = text.index(anchor) + len(anchor)
    return text[:idx] + SHIM + text[idx:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("client", type=Path)
    ap.add_argument("-o", "--out", type=Path, help="write to a new file instead of in place")
    args = ap.parse_args(argv)

    src = args.client.resolve()
    original = src.read_text(encoding="utf-8")
    patched = patch(original)

    if patched == original:
        print("already patched - nothing to do")
        return 0

    target = (args.out or src).resolve()
    target.write_text(patched, encoding="utf-8")
    print(f"patched {target}")
    print("verify with: python ictrl_rpc.py --help")
    return 0


if __name__ == "__main__":
    sys.exit(main())
