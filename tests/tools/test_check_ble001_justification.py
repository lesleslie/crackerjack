"""Tests for ``crackerjack.tools.check_ble001_justification``.

Each test builds a throwaway git repo in ``tmp_path`` with a committed
``main`` baseline, then adds lines on a feature branch so the hook's
``main...HEAD`` diff sees exactly the lines under test.

Coverage targets:

  - ``check_line`` — plain / combined-code / no-reason / rubbish suppressions
  - ``main`` — exit 0 (clean, justified, unresolvable ``main``, pre-existing
    suppressions, ``tests/`` ignored), 1 (unjustified, reported as
    ``path:line:``), 2 (not a git repo, git missing)
  - hook registration in ``FAST_HOOKS`` and ``tool_commands``
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import crackerjack.tools.check_ble001_justification as mod
from crackerjack.config.hooks import FAST_HOOKS
from crackerjack.config.tool_commands import get_tool_command
from crackerjack.tools.check_ble001_justification import (
    CONTRACT_NAMES,
    EXIT_OK,
    EXIT_SCAN_ERROR,
    EXIT_UNJUSTIFIED,
    check_line,
    main,
)

# Built from parts so this file never carries a bare suppression literal.
NOQA = "# " + "noqa: BLE001"
EXCEPT = "    except Exception"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def git_repo(tmp_path: Path) -> Path:
    """A git repo whose ``main`` holds one clean Python module, on a branch."""
    _git(tmp_path, "init", "--quiet", "--initial-branch=main")
    _git(tmp_path, "config", "user.email", "test@example.com")
    _git(tmp_path, "config", "user.name", "Test")
    _git(tmp_path, "config", "commit.gpgsign", "false")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "mod.py").write_text("x = 1\n", encoding="utf-8")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "--quiet", "-m", "base")
    _git(tmp_path, "checkout", "--quiet", "-b", "feature")
    return tmp_path


def _commit_lines(repo: Path, lines: list[str], rel: str = "pkg/mod.py") -> None:
    target = repo / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    target.write_text(existing + "\n".join(lines) + "\n", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "--quiet", "-m", "change")


# ---------- check_line --------------------------------------------------------


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("x = 1", None),
        (f"{EXCEPT}:  # noqa: E501", None),
        (f"{EXCEPT}:  {NOQA}", False),
        (f"{EXCEPT}:  {NOQA}, RUF100", False),
        (f"{EXCEPT}:  {NOQA}  # because", False),
        (f"{EXCEPT}:  {NOQA}  #", False),
        (f"{EXCEPT}:  {NOQA}  # TICKET-FLEET-12", True),
        (f"{EXCEPT}:  {NOQA}, RUF100  # TICKET-FLEET-12: why", True),
        (f"{EXCEPT}:  {NOQA}  # not_cli_top_level", False),
        (f"{EXCEPT}:  {NOQA}  # TICKET-12", False),
        (f"{EXCEPT}:  # noqa:BLE001,RUF100 # health_probe", True),
    ],
)
def test_check_line(line: str, expected: bool | None) -> None:  # req: REQ-LINT-003
    assert check_line(line) is expected


@pytest.mark.parametrize("name", CONTRACT_NAMES)
def test_check_line_accepts_each_contract_name(name: str) -> None:  # req: REQ-LINT-003
    assert check_line(f"{EXCEPT}:  {NOQA}, RUF100  # {name}: reason") is True


def test_contract_names_are_the_five_phase_one_contracts() -> None:
    assert set(CONTRACT_NAMES) == {
        "cli_top_level",
        "mcp_tool_handler",
        "tui_handler",
        "health_probe",
        "background_task",
    }


# ---------- main --------------------------------------------------------------


def test_main_clean_diff_without_noqa(git_repo: Path, monkeypatch) -> None:
    _commit_lines(git_repo, ["y = 2"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_no_changes(git_repo: Path, monkeypatch) -> None:
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_ticket_justified(
    git_repo: Path, monkeypatch
) -> None:  # req: REQ-LINT-003
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}  # TICKET-FLEET-12 reason"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


@pytest.mark.parametrize("name", CONTRACT_NAMES)
def test_main_contract_justified(
    git_repo: Path, monkeypatch, name: str
) -> None:  # req: REQ-LINT-003
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}, RUF100  # {name}: reason"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_missing_justification(
    git_repo: Path, monkeypatch, capsys
) -> None:  # req: REQ-LINT-003
    _commit_lines(git_repo, ["y = 2", f"{EXCEPT}:  {NOQA}"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED
    err = capsys.readouterr().err
    assert "pkg/mod.py:3:" in err
    assert "1 new BLE001" in err
    assert "TICKET-" in err
    assert "cli_top_level" in err
    assert "docs/plans/2026-10-15-ble001-triage-and-refactor.md" in err


def test_main_rubbish_justification(git_repo: Path, monkeypatch, capsys) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}  # todo fix later"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED
    assert "pkg/mod.py:2:" in capsys.readouterr().err


def test_main_empty_justification(git_repo: Path, monkeypatch) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}, RUF100  #"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED


def test_main_reports_repo_relative_paths(git_repo: Path, monkeypatch, capsys) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED
    assert str(git_repo.resolve()) not in capsys.readouterr().err


def test_main_ignores_preexisting_suppressions(git_repo: Path, monkeypatch) -> None:
    _git(git_repo, "checkout", "--quiet", "main")
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"])
    _git(git_repo, "checkout", "--quiet", "-B", "feature2")
    _commit_lines(git_repo, ["z = 3"])
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_ignores_tests_directory(git_repo: Path, monkeypatch) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"], rel="tests/test_x.py")
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_ignores_non_python_files(git_repo: Path, monkeypatch) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"], rel="docs/notes.md")
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_reports_each_violation_across_files(
    git_repo: Path, monkeypatch, capsys
) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"])
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"], rel="pkg/other.py")
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED
    err = capsys.readouterr().err
    assert "pkg/mod.py:2:" in err
    assert "pkg/other.py:1:" in err
    assert "2 new BLE001" in err


def test_main_reports_noqa_added_in_renamed_file(
    git_repo: Path, monkeypatch, capsys
) -> None:
    """A rename (>=50% similar) must not hide a new unjustified suppression."""
    _git(git_repo, "checkout", "--quiet", "main")
    _commit_lines(git_repo, [f"value_{i} = {i}" for i in range(20)], rel="pkg/big.py")
    _git(git_repo, "checkout", "--quiet", "-B", "feature3")
    _git(git_repo, "mv", "pkg/big.py", "pkg/renamed.py")
    renamed = git_repo / "pkg" / "renamed.py"
    renamed.write_text(
        renamed.read_text(encoding="utf-8") + f"{EXCEPT}:  {NOQA}\n",
        encoding="utf-8",
    )
    _git(git_repo, "add", "-A")
    _git(git_repo, "commit", "--quiet", "-m", "rename and add")
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_UNJUSTIFIED
    assert "pkg/renamed.py:" in capsys.readouterr().err


def test_main_exits_zero_when_main_unresolvable(git_repo: Path, monkeypatch) -> None:
    _commit_lines(git_repo, [f"{EXCEPT}:  {NOQA}"])
    _git(git_repo, "branch", "-m", "main", "trunk")
    monkeypatch.chdir(git_repo)
    assert main() == EXIT_OK


def test_main_not_a_git_repo(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert main() == EXIT_SCAN_ERROR
    assert "check-ble001-justification" in capsys.readouterr().err


def test_main_no_git_on_path(git_repo: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(git_repo)

    def _raise(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError("git not found")

    monkeypatch.setattr(mod.subprocess, "run", _raise)
    assert main() == EXIT_SCAN_ERROR
    assert "git not on PATH" in capsys.readouterr().err


# ---------- registration ------------------------------------------------------


def test_hook_registered_in_fast_hooks() -> None:  # req: REQ-LINT-003
    hook = next((h for h in FAST_HOOKS if h.name == "check-ble001-justification"), None)
    assert hook is not None
    assert hook.timeout == 120
    assert hook.accepts_file_paths is False
    assert (hook.description or "").endswith(
        "See crackerjack.tools.check_ble001_justification."
    )


def test_tool_command_registered() -> None:  # req: REQ-LINT-003
    cmd = get_tool_command("check-ble001-justification")
    assert cmd[1:] == ["-m", "crackerjack.tools.check_ble001_justification"]
