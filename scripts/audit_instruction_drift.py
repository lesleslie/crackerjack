#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

from mcp_common.instruction_drift import main

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    raise SystemExit(main(["--root", str(root), *sys.argv[1:]]))
