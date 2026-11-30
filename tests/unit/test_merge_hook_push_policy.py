"""Guard: the SessionEnd merge hook merges but does not push.

The hook in ``.claude/hooks/agent-merge-on-end.py`` fires unattended,
on every way a session ends. Pushing to ``origin`` from that path is
outward-facing and hard to reverse, so the hook invokes the pipeline
with ``--no-push`` and the push stays the operator's step.

The other fleet repos carry near-identical copies of the hook and a
test for each; this one pins the copy that fires here.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Protocol, cast

import pytest

_HOOK_PATH = (
    Path(__file__).resolve().parents[2] / ".claude" / "hooks" / "agent-merge-on-end.py"
)
_HOOKS_DIR = _HOOK_PATH.parent


class MergeHook(Protocol):
    """The hook surface these tests use.

    The hook is a script, loaded by path, so its attributes are not
    statically visible. A protocol says which of them are expected.
    """

    def _build_invoke_argv(self, worktree_path: str) -> list[str]: ...


@pytest.fixture(autouse=True)
def _add_hooks_to_syspath() -> None:
    """``.claude/hooks/_hook_io.py`` is not a package — add its dir to sys.path."""
    hooks_dir = str(_HOOKS_DIR)
    if hooks_dir not in sys.path:
        sys.path.insert(0, hooks_dir)


@pytest.fixture
def hook_module() -> MergeHook:
    """Import the hook script as a module via importlib."""
    spec = importlib.util.spec_from_file_location("agent_merge_on_end_hook", _HOOK_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return cast("MergeHook", module)


def test_invoke_argv_passes_no_push(hook_module: MergeHook) -> None:
    """The hook's argv carries ``--no-push``.

    Dropping the flag puts the push back on the unattended path, so
    this test fails if it is removed.
    """
    argv = hook_module._build_invoke_argv("/tmp/does-not-matter")

    assert "--no-push" in argv
    assert "mahavishnu.core.merge_to_main" in argv


def test_invoke_argv_carries_no_force_flags(hook_module: MergeHook) -> None:
    """No force-push flag may ever appear in the hook's argv.

    Belt-and-braces beside the decision doc's rule 2: the push command
    is a hard-coded string with no flags.
    """
    argv = hook_module._build_invoke_argv("/tmp/does-not-matter")

    assert "--force" not in argv
    assert "--force-with-lease" not in argv
    assert "-f" not in argv
