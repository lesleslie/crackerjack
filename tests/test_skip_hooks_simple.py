#!/usr/bin/env python3
"""Simple test script to verify that -s/--skip-hooks option is available."""

import subprocess
import sys

from crackerjack.models.protocols import OptionsProtocol  # req: REQ-GREENBASE-005


def _skip_hooks_option_exists() -> bool:
    """Check that the -s/--skip-hooks option exists in help output."""
    result = subprocess.run([
        sys.executable, "-m", "crackerjack",
        "run", "--help",  # req: REQ-GREENBASE-005
    ], check=False, capture_output=True, text=True)

    if result.returncode != 0:
        return False

    help_output = result.stdout
    # The short and long form are rendered on the same help row.
    return any(
        "--skip-hooks" in line and "-s" in line
        for line in help_output.splitlines()
    )  # req: REQ-GREENBASE-005


def test_skip_hooks_option_exists() -> None:
    """Test that the -s/--skip-hooks option exists in help output."""
    assert _skip_hooks_option_exists()  # req: REQ-GREENBASE-005


def _skip_hooks_functionality() -> bool:
    """Check that skip_hooks exists in OptionsProtocol."""
    return "skip_hooks" in OptionsProtocol.__annotations__  # req: REQ-GREENBASE-005


def test_skip_hooks_functionality() -> None:
    """Test that skip_hooks attribute exists in OptionsProtocol."""
    assert _skip_hooks_functionality()  # req: REQ-GREENBASE-005


if __name__ == "__main__":

    success1 = _skip_hooks_option_exists()  # req: REQ-GREENBASE-005
    success2 = _skip_hooks_functionality()  # req: REQ-GREENBASE-005

    if success1 and success2:
        sys.exit(0)
    else:
        sys.exit(1)
