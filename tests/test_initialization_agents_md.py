"""Regression tests for AGENTS.md handling in InitializationService."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from rich.console import Console

from crackerjack.services import initialization as initialization_module
from crackerjack.services.filesystem import FileSystemService
from crackerjack.services.initialization import InitializationService

START_MARKER = "<!-- CRACKERJACK INTEGRATION START -->"
END_MARKER = "<!-- CRACKERJACK INTEGRATION END -->"


@pytest.fixture
def init_service() -> InitializationService:
    return InitializationService(
        console=Console(record=True),
        filesystem=FileSystemService(),
        git_service=MagicMock(),
        pkg_path=Path.cwd(),
    )


def _results() -> dict[str, object]:
    return {
        "files_copied": [],
        "files_skipped": [],
        "errors": [],
        "success": True,
    }


def _set_project_root(monkeypatch: pytest.MonkeyPatch, root: Path) -> None:
    monkeypatch.setattr(
        initialization_module,
        "_crackerjack_project_root",
        lambda: root,
    )


def test_self_init_does_not_append_agents_md_to_itself(
    init_service: InitializationService,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "crackerjack"
    repo_root.mkdir()
    original = "# Crackerjack repository guide\n\nUnique guide line.\n"
    agents_md = repo_root / "AGENTS.md"
    agents_md.write_text(original)
    _set_project_root(monkeypatch, repo_root)

    results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "crackerjack",
        repo_root,
        False,
        results,
    )

    content = agents_md.read_text()
    assert content.count("Unique guide line.") == 1
    assert content.count(START_MARKER) == 1
    assert content.count(END_MARKER) == 1
    assert "This project uses crackerjack" in content
    assert results["errors"] == []
    assert "AGENTS.md (appended)" in results["files_copied"]
    assert results["success"] is True

    second_results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "crackerjack",
        repo_root,
        False,
        second_results,
    )

    assert agents_md.read_text() == content
    assert second_results["errors"] == []
    assert "AGENTS.md (crackerjack section)" in second_results["files_skipped"]


def test_project_named_crackerjack_uses_generated_content(
    init_service: InitializationService,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "AGENTS.md").write_text(
        "# Crackerjack repository guide\n\nREPO GUIDE SENTINEL\n"
    )
    target = tmp_path / "crackerjack"
    target.mkdir()
    (target / "AGENTS.md").write_text("# My project\n\nExisting content.\n")
    _set_project_root(monkeypatch, repo_root)

    results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "crackerjack",
        target,
        False,
        results,
    )

    content = (target / "AGENTS.md").read_text()
    assert "REPO GUIDE SENTINEL" not in content
    assert "This project uses crackerjack" in content
    assert "# My project" in content
    assert START_MARKER in content
    assert results["errors"] == []


def test_agents_md_works_without_top_level_source_file(
    init_service: InitializationService,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    installed_root = tmp_path / "site-packages" / "crackerjack"
    installed_root.mkdir(parents=True)
    assert not (installed_root / "AGENTS.md").exists()
    target = tmp_path / "myproject"
    target.mkdir()
    _set_project_root(monkeypatch, installed_root)

    results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "myproject",
        target,
        False,
        results,
    )

    content = (target / "AGENTS.md").read_text()
    assert results["errors"] == []
    assert START_MARKER in content
    assert "This project uses crackerjack" in content
    assert "AGENTS.md (appended)" in results["files_copied"]


def test_agents_md_generated_with_editable_checkout(
    init_service: InitializationService,
    tmp_path: Path,
) -> None:
    target = tmp_path / "sample-project"
    target.mkdir()

    results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "sample-project",
        target,
        False,
        results,
    )

    content = (target / "AGENTS.md").read_text()
    assert results["errors"] == []
    assert START_MARKER in content
    assert "This project uses crackerjack" in content


def test_malformed_start_marker_without_end_reports_error(
    init_service: InitializationService,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    target = tmp_path / "myproject"
    target.mkdir()
    agents_md = target / "AGENTS.md"
    malformed = f"# My project\n\n{START_MARKER}\nunterminated\n"
    agents_md.write_text(malformed)
    _set_project_root(monkeypatch, repo_root)

    results = _results()
    init_service._process_config_file(
        "AGENTS.md",
        "smart_append",
        "myproject",
        target,
        True,
        results,
    )

    assert results["success"] is False
    assert any("end marker" in error for error in results["errors"])
    assert agents_md.read_text() == malformed
