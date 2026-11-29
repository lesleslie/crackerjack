"""Tests for ``crackerjack.tools.mcp_surface_guard``.

The hook runs a *repository-local* guard, so each test builds a throwaway
repository in ``tmp_path`` holding a synthetic guard script and (where the
case needs one) a synthetic snapshot. No test touches the real working
tree, and no test needs a live MCP server.

Coverage targets:

  - ``find_guard`` / ``find_fixture`` — absent, present, wrong type
  - ``run_guard`` — the command it builds, and the mapping from the
    child's exit code to the wrapper's own contract
  - ``main`` — skip when the repository ships no guard, skip when it
    ships a guard but no snapshot, clean, violations, guard error
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

from crackerjack.tools.mcp_surface_guard import (
    EXIT_GUARD_ERROR,
    EXIT_OK,
    EXIT_VIOLATIONS,
    FIXTURE_RELATIVE_PATH,
    GUARD_RELATIVE_PATH,
    find_fixture,
    find_guard,
    main,
    run_guard,
)

GUARD_SCRIPT = """\
import sys

sys.stdout.write("guard stdout\\n")
sys.stderr.write("guard stderr\\n")
sys.exit({code})
"""


def _write_guard(repo_root: Path, code: int) -> Path:
    """Write a synthetic guard that exits with ``code``."""
    guard = repo_root / GUARD_RELATIVE_PATH
    guard.parent.mkdir(parents=True, exist_ok=True)
    guard.write_text(GUARD_SCRIPT.format(code=code), encoding="utf-8")
    return guard


def _write_fixture(repo_root: Path) -> Path:
    """Write a synthetic snapshot at the conventional path."""
    fixture = repo_root / FIXTURE_RELATIVE_PATH
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text("{}\n", encoding="utf-8")
    return fixture


class TestDiscovery:
    def test_a_repository_without_a_guard_has_none(self, tmp_path: Path) -> None:
        assert find_guard(tmp_path) is None

    def test_a_repository_with_a_guard_has_one(self, tmp_path: Path) -> None:
        guard = _write_guard(tmp_path, code=0)
        assert find_guard(tmp_path) == guard

    def test_a_directory_is_not_a_guard(self, tmp_path: Path) -> None:
        (tmp_path / GUARD_RELATIVE_PATH).mkdir(parents=True)
        assert find_guard(tmp_path) is None

    def test_a_repository_without_a_snapshot_has_none(self, tmp_path: Path) -> None:
        assert find_fixture(tmp_path) is None

    def test_a_repository_with_a_snapshot_has_one(self, tmp_path: Path) -> None:
        fixture = _write_fixture(tmp_path)
        assert find_fixture(tmp_path) == fixture


class TestRunGuard:
    def test_the_child_is_run_in_fixture_mode(self, tmp_path: Path) -> None:
        guard = _write_guard(tmp_path, code=0)
        fixture = _write_fixture(tmp_path)
        assert run_guard(guard, fixture, tmp_path) == EXIT_OK

    def test_a_clean_guard_reports_ok(self, tmp_path: Path) -> None:
        guard = _write_guard(tmp_path, code=0)
        fixture = _write_fixture(tmp_path)
        assert run_guard(guard, fixture, tmp_path) == EXIT_OK

    def test_a_guard_reporting_violations_returns_one(self, tmp_path: Path) -> None:
        guard = _write_guard(tmp_path, code=1)
        fixture = _write_fixture(tmp_path)
        assert run_guard(guard, fixture, tmp_path) == EXIT_VIOLATIONS

    def test_a_guard_that_cannot_run_returns_two(self, tmp_path: Path) -> None:
        """A guard that exits with its own error code is a failure.

        The repository shipped a guard, so the build expects a verdict.
        A guard that dies is not a skip.
        """
        guard = _write_guard(tmp_path, code=2)
        fixture = _write_fixture(tmp_path)
        assert run_guard(guard, fixture, tmp_path) == EXIT_GUARD_ERROR

    def test_the_guard_output_is_passed_through(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        guard = _write_guard(tmp_path, code=0)
        fixture = _write_fixture(tmp_path)
        run_guard(guard, fixture, tmp_path)
        captured = capsys.readouterr()
        assert "guard stdout" in captured.out
        assert "guard stderr" in captured.err


class TestMain:
    def test_a_repository_without_a_guard_is_skipped(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert main(["--repo-root", str(tmp_path)]) == EXIT_OK
        assert "skipping" in capsys.readouterr().err

    def test_a_guard_without_a_snapshot_is_skipped(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_guard(tmp_path, code=0)
        assert main(["--repo-root", str(tmp_path)]) == EXIT_OK
        assert "skipping" in capsys.readouterr().err

    def test_a_clean_repository_passes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_guard(tmp_path, code=0)
        _write_fixture(tmp_path)
        assert main(["--repo-root", str(tmp_path)]) == EXIT_OK

    def test_a_repository_with_violations_fails(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_guard(tmp_path, code=1)
        _write_fixture(tmp_path)
        assert main(["--repo-root", str(tmp_path)]) == EXIT_VIOLATIONS
        assert "guard stdout" in capsys.readouterr().out

    def test_a_broken_guard_fails(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        _write_guard(tmp_path, code=2)
        _write_fixture(tmp_path)
        assert main(["--repo-root", str(tmp_path)]) == EXIT_GUARD_ERROR

    def test_the_guard_runs_with_this_interpreter(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The guard is invoked with ``sys.executable``, not ``python``.

        A hook that resolves the interpreter by name picks up whatever
        ``python`` is first on PATH, which on a developer machine is
        frequently not the venv the gate is running under.
        """
        guard = tmp_path / GUARD_RELATIVE_PATH
        guard.parent.mkdir(parents=True, exist_ok=True)
        guard.write_text(
            "import sys\nsys.stdout.write(sys.executable)\nsys.exit(0)\n",
            encoding="utf-8",
        )
        _write_fixture(tmp_path)
        main(["--repo-root", str(tmp_path)])
        assert sys.executable in capsys.readouterr().out
