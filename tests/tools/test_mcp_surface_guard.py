"""Tests for ``crackerjack.tools.mcp_surface_guard``.

The hook runs a *repository-local* guard, so each test builds a throwaway
*git repository* in ``tmp_path`` holding a synthetic guard script and
(where the case needs one) a synthetic snapshot. The repository is real
rather than a plain directory because the hook's rules are about what
the repository has committed: the hook executes committed code and reads
committed data only. No test touches the real working tree, and no test
needs a live MCP server.

Coverage targets:

  - ``find_guard`` / ``find_fixture`` — absent, present, wrong type
  - ``is_tracked`` — committed, uncommitted, not a git repository
  - ``run_guard`` — the command it builds, and the mapping from the
    child's exit code to the wrapper's own contract
  - ``main`` — skip when the repository ships no guard, skip when the
    guard is uncommitted, skip when the snapshot is uncommitted, clean,
    violations, guard error
"""

from __future__ import annotations

import subprocess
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
    is_committed,
    is_regular_blob,
    is_tracked,
    main,
    matches_head,
    run_guard,
)

GUARD_SCRIPT = """\
import sys

sys.stdout.write("guard stdout\\n")
sys.stderr.write("guard stderr\\n")
sys.exit({code})
"""


def _git(repo: Path, *args: str) -> str:
    """Run a git command in ``repo`` and return its stripped stdout."""
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _make_repo(tmp_path: Path) -> Path:
    """Create a git repository with one commit on ``main``."""
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@example.invalid")
    _git(repo, "config", "user.name", "Test")
    (repo / "README.md").write_text("seed\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "seed")
    return repo


def _write_guard(repo: Path, code: int) -> Path:
    """Write a synthetic guard that exits with ``code``."""
    guard = repo / GUARD_RELATIVE_PATH
    guard.parent.mkdir(parents=True, exist_ok=True)
    guard.write_text(GUARD_SCRIPT.format(code=code), encoding="utf-8")
    return guard


def _write_fixture(repo: Path) -> Path:
    """Write a synthetic snapshot at the conventional path."""
    fixture = repo / FIXTURE_RELATIVE_PATH
    fixture.parent.mkdir(parents=True, exist_ok=True)
    fixture.write_text("{}\n", encoding="utf-8")
    return fixture


def _commit_all(repo: Path) -> None:
    """Stage and commit everything in the working tree."""
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "guard")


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


class TestIsTracked:
    def test_a_committed_file_is_tracked(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        assert is_tracked(repo, Path("README.md")) is True

    def test_an_uncommitted_file_is_not_tracked(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        (repo / "loose.txt").write_text("x\n", encoding="utf-8")
        assert is_tracked(repo, Path("loose.txt")) is False

    def test_a_directory_that_is_not_a_repository_cannot_answer(
        self, tmp_path: Path
    ) -> None:
        assert is_tracked(tmp_path, Path("README.md")) is None

    def test_a_committed_file_matches_head(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        assert matches_head(repo, Path("README.md")) is True

    def test_an_edited_file_does_not_match_head(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        (repo / "README.md").write_text("edited\n", encoding="utf-8")
        assert matches_head(repo, Path("README.md")) is False

    def test_a_staged_edit_does_not_match_head(self, tmp_path: Path) -> None:
        """Staging is not committing.

        A file that was staged and then edited again is in the index
        and is not what HEAD holds.
        """
        repo = _make_repo(tmp_path)
        (repo / "README.md").write_text("edited\n", encoding="utf-8")
        _git(repo, "add", "README.md")
        assert matches_head(repo, Path("README.md")) is False

    def test_a_regular_file_is_a_regular_blob(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        assert is_regular_blob(repo, Path("README.md")) is True

    def test_a_symlink_is_not_a_regular_blob(self, tmp_path: Path) -> None:
        """A symlink is a pointer, not source.

        Following one would run whatever it names, wherever that is.
        """
        repo = _make_repo(tmp_path)
        (repo / "link.md").symlink_to(repo / "README.md")
        _git(repo, "add", "link.md")
        _git(repo, "commit", "-m", "link")
        assert is_regular_blob(repo, Path("link.md")) is False

    def test_a_committed_file_is_committed(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        assert is_committed(repo, Path("README.md")) is True

    def test_an_edited_file_is_not_committed(self, tmp_path: Path) -> None:
        repo = _make_repo(tmp_path)
        (repo / "README.md").write_text("edited\n", encoding="utf-8")
        assert is_committed(repo, Path("README.md")) is False


class TestRunGuard:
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
        repo = _make_repo(tmp_path)
        assert main(["--repo-root", str(repo)]) == EXIT_OK
        assert "skipping" in capsys.readouterr().err

    def test_a_guard_without_a_snapshot_is_skipped(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=0)
        _commit_all(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_OK
        assert "skipping" in capsys.readouterr().err

    def test_an_uncommitted_guard_is_not_executed(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The hook runs committed code only.

        A guard sitting in the working tree but absent from the index
        is not this repository's guard, and executing it would let
        anything that can write into the tree choose the verdict.
        """
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=1)
        _write_fixture(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_OK
        captured = capsys.readouterr()
        assert "skipping" in captured.err
        assert "guard stdout" not in captured.out

    def test_an_edited_guard_is_not_executed(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The hook runs the bytes HEAD holds.

        A guard that was committed and then edited in the working tree
        is not the guard the repository accepted.
        """
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=1)
        _write_fixture(repo)
        _commit_all(repo)
        _write_guard(repo, code=0)
        assert main(["--repo-root", str(repo)]) == EXIT_OK
        captured = capsys.readouterr()
        assert "skipping" in captured.err
        assert "guard stdout" not in captured.out

    def test_a_symlinked_guard_is_not_followed(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A symlink at the guard's path is an error, not an inapplicability.

        The path exists, so the repository has an opinion about the
        check, and what sits there is a pointer rather than the file
        itself. The hook refuses and the build stops.
        """
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=1)
        _write_fixture(repo)
        _commit_all(repo)
        (repo / GUARD_RELATIVE_PATH).unlink()
        (repo / GUARD_RELATIVE_PATH).symlink_to(repo / "README.md")
        assert main(["--repo-root", str(repo)]) == EXIT_GUARD_ERROR
        captured = capsys.readouterr()
        assert "symlink" in captured.err
        assert "guard stdout" not in captured.out

    def test_an_uncommitted_snapshot_is_not_read(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The hook reads committed data only.

        An uncommitted snapshot could be written to hide a violation, so
        it is refused rather than believed.
        """
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=1)
        _git(repo, "add", str(GUARD_RELATIVE_PATH))
        _git(repo, "commit", "-m", "guard only")
        _write_fixture(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_OK
        captured = capsys.readouterr()
        assert "skipping" in captured.err
        assert "guard stdout" not in captured.out

    def test_a_clean_repository_passes(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=0)
        _write_fixture(repo)
        _commit_all(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_OK

    def test_a_repository_with_violations_fails(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=1)
        _write_fixture(repo)
        _commit_all(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_VIOLATIONS
        assert "guard stdout" in capsys.readouterr().out

    def test_a_broken_guard_fails(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        repo = _make_repo(tmp_path)
        _write_guard(repo, code=2)
        _write_fixture(repo)
        _commit_all(repo)
        assert main(["--repo-root", str(repo)]) == EXIT_GUARD_ERROR

    def test_the_guard_runs_with_this_interpreter(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """The guard is invoked with ``sys.executable``, not ``python``.

        A hook that resolves the interpreter by name picks up whatever
        ``python`` is first on PATH, which on a developer machine is
        frequently not the venv the gate is running under.
        """
        repo = _make_repo(tmp_path)
        guard = repo / GUARD_RELATIVE_PATH
        guard.parent.mkdir(parents=True, exist_ok=True)
        guard.write_text(
            "import sys\nsys.stdout.write(sys.executable)\nsys.exit(0)\n",
            encoding="utf-8",
        )
        _write_fixture(repo)
        _commit_all(repo)
        main(["--repo-root", str(repo)])
        assert sys.executable in capsys.readouterr().out
