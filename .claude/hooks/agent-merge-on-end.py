#!/usr/bin/env python3
"""Claude Code SessionEnd adapter for the shared merge trigger.

REQ-HOSTINT-001: the merge logic lives once in
``mahavishnu.core.merge_hook``. This file only forwards Claude Code's
stdin payload to that entry point and returns its exit code.
"""

from __future__ import annotations

import subprocess  # nosec B404 — argv-list only, no shell
import sys


def main() -> int:
    """Pipe the host payload through ``python -m mahavishnu.core.merge_hook``."""
    payload = sys.stdin.read()
    result = subprocess.run(  # nosec B603 — argv-list, no shell
        [sys.executable, "-m", "mahavishnu.core.merge_hook"],
        input=payload,
        text=True,
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
