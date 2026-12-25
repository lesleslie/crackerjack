"""Regression tests for the repository's root host-instruction files.

Pax's ``repo_context`` autoload resolver skips a root instruction symlink whose
target lies outside the root instruction file names, so a symlinked
``AGENTS.md`` means no instruction file loads at all. The root files must be
regular files; ``docs/guides/AGENTS.md`` is the symlink that points back at the
canonical root copy.
"""

from __future__ import annotations

import stat
from pathlib import Path

import pytest
from mcp_common.instruction_drift import POINTER_TEXT

REPO_ROOT = Path(__file__).resolve().parent.parent

EXPECTED_AGENTS_HEADINGS = (
    "# Repository Guidelines",
    "## Project Overview",
    "## Most Common Commands",
    "## Critical Rules",
    "## Coding Style & Naming Conventions",
    "## Testing Guidelines",
)


def _is_regular_file(path: Path) -> bool:
    return not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode)


@pytest.mark.unit
class TestRootInstructionFiles:
    """Pin the root instruction files as real files that Pax can autoload."""

    def test_root_agents_md_is_a_regular_file(self) -> None:
        agents_md = REPO_ROOT / "AGENTS.md"
        assert agents_md.exists()
        assert _is_regular_file(agents_md), (
            "root AGENTS.md must be a regular file (not a symlink); "
            "Pax's repo_context autoload resolver skips symlinked roots"
        )

    def test_root_claude_md_is_a_regular_file(self) -> None:
        claude_md = REPO_ROOT / "CLAUDE.md"
        assert claude_md.exists()
        assert _is_regular_file(claude_md), (
            "root CLAUDE.md must be a regular file (not a symlink)"
        )

    def test_root_agents_md_is_non_empty_with_expected_headings(self) -> None:
        content = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        assert content.strip()
        for heading in EXPECTED_AGENTS_HEADINGS:
            assert heading in content, f"AGENTS.md is missing {heading!r}"

    def test_root_claude_md_is_the_pointer_template(self) -> None:
        content = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
        assert content == POINTER_TEXT
        assert "[AGENTS.md](AGENTS.md)" in content
        assert "pointer only" in content

    def test_docs_guides_agents_md_links_to_root(self) -> None:
        guides_agents = REPO_ROOT / "docs/guides/AGENTS.md"
        assert guides_agents.is_symlink()
        assert guides_agents.readlink() == Path("../../AGENTS.md")
        assert guides_agents.resolve() == (REPO_ROOT / "AGENTS.md").resolve()
        assert guides_agents.read_bytes() == (REPO_ROOT / "AGENTS.md").read_bytes()
