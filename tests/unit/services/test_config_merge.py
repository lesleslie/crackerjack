"""Tests for ConfigMergeService marker-based appends."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from rich.console import Console

from crackerjack.services.config_merge import ConfigMergeService

START_MARKER = "<!-- CRACKERJACK INTEGRATION START -->"
END_MARKER = "<!-- CRACKERJACK INTEGRATION END -->"


@pytest.fixture
def merge_service() -> ConfigMergeService:
    return ConfigMergeService(
        console=Console(record=True),
        filesystem=MagicMock(),
        git_service=MagicMock(),
    )


def test_force_refresh_preserves_content_before_and_after_markers(
    merge_service: ConfigMergeService,
    tmp_path: Path,
) -> None:
    target = tmp_path / "AGENTS.md"
    target.write_text(
        "Before content\n\n"
        f"{START_MARKER}\n"
        "old integration content\n"
        f"{END_MARKER}\n\n"
        "After content\n"
    )

    merged = merge_service.smart_append_file(
        "new integration content",
        target,
        START_MARKER,
        END_MARKER,
        force=True,
    )

    assert "Before content" in merged
    assert "After content" in merged
    assert "new integration content" in merged
    assert "old integration content" not in merged
    assert (
        merged.index("Before content")
        < merged.index(START_MARKER)
        < merged.index("After content")
    )
    assert merged.count(START_MARKER) == 1
    assert merged.count(END_MARKER) == 1


def test_force_refresh_rejects_start_marker_without_end_marker(
    merge_service: ConfigMergeService,
    tmp_path: Path,
) -> None:
    target = tmp_path / "AGENTS.md"
    target.write_text(f"Before content\n\n{START_MARKER}\nunterminated\n")

    with pytest.raises(ValueError, match="end marker"):
        merge_service.smart_append_file(
            "new integration content",
            target,
            START_MARKER,
            END_MARKER,
            force=True,
        )
