"""Guard against proprietary repository names reaching a published artifact.

Crackerjack publishes to PyPI and its repository is public on GitHub, so a
proprietary project name in a tracked file leaves the operator's private
fleet: it ships in the source distribution, and it is visible in the
repository's current tree.

The names are not recorded here. A guard that listed the private
repositories would publish the very names it exists to withhold, so the
list lives outside every repository, in
``~/.local/state/mahavishnu/private-repos.txt`` (or the
``BODAI_PRIVATE_REPOS`` environment variable). With no list there is
nothing to look for and the guard is inactive -- a fresh machine has no
private repositories to protect.

Dated records are exempt. A dated spec, a dated plan, a dated review, the
CHANGELOG and the archive index record what was decided and when; the
audit trail is worth more than the redaction.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

LIST_ENV_VAR = "BODAI_PRIVATE_REPOS"
LIST_PATH = Path.home() / ".local/state/mahavishnu/private-repos.txt"

#: Directories under ``docs/`` that hold dated records.
DATED_HISTORY_DIRS = frozenset(
    {
        "adr",
        "audits",
        "decisions",
        "feature-tracking",
        "followups",
        "implementation-plans",
        "legal",
        "plans",
        "proposals",
        "reviews",
        "specs",
    }
)

#: Dated documents that live outside any dated directory.
DATED_HISTORY_DOCS = frozenset({"CHANGELOG.md", "docs/archive-index.md"})

#: A document whose file name opens with an ISO date is a dated record.
DATED_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-")

#: Files larger than this are not prose and are not scanned.
MAX_SCAN_BYTES = 2 * 1024 * 1024


def _private_names() -> tuple[str, ...]:
    """The proprietary repository names to look for, lowercased."""
    raw = os.environ.get(LIST_ENV_VAR, "")
    if not raw.strip() and LIST_PATH.is_file():
        raw = LIST_PATH.read_text()
    names = [chunk.strip().lower() for chunk in re.split(r"[,\n]", raw)]
    return tuple(name for name in names if name)


def _committable_files() -> list[Path]:
    """Files git would accept a commit of, as absolute paths.

    The guard scans this set rather than the raw filesystem. A filesystem
    walk reaches into archives, virtualenvs and caches -- every one of
    them is gitignored, and each is a chance for the guard to fail on
    content nobody can commit.
    """
    completed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
        text=True,
    )
    return [REPO_ROOT / name for name in completed.stdout.split("\0") if name]


def _is_dated_record(path: Path) -> bool:
    """Whether a path is a dated record, which the rule exempts."""
    relative = path.relative_to(REPO_ROOT)
    parts = relative.parts
    if relative.as_posix() in DATED_HISTORY_DOCS:
        return True
    if len(parts) > 2 and parts[0] == "docs" and parts[1] in DATED_HISTORY_DIRS:
        return True
    return bool(DATED_NAME.match(parts[-1]))


def _read_text(path: Path) -> str | None:
    """The file's text, or None when it is not text worth scanning."""
    try:
        if path.stat().st_size > MAX_SCAN_BYTES:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    if b"\0" in raw[:8192]:
        return None
    return raw.decode("utf-8", errors="replace")


def _violations(names: tuple[str, ...]) -> dict[str, str]:
    """Live tracked files carrying a proprietary name, by file and why.

    A file's own path counts as a hit. A name in a directory listing or
    a search result is as visible as a name in the prose, and the
    ``git ls-files`` output is what a reader sees first.
    """
    found: dict[str, str] = {}
    for path in _committable_files():
        if _is_dated_record(path):
            continue
        relative = path.relative_to(REPO_ROOT)
        named_part = next(
            (
                part
                for part in relative.parts
                if any(name in part.lower() for name in names)
            ),
            None,
        )
        if named_part is not None:
            found[relative.as_posix()] = f"path component {named_part!r}"
            continue
        text = _read_text(path)
        if text is None:
            continue
        hit_lines = [
            line_number
            for line_number, line in enumerate(text.lower().splitlines(), start=1)
            if any(name in line for name in names)
        ]
        if hit_lines:
            found[relative.as_posix()] = f"lines {hit_lines}"
    return found


def test_no_live_tracked_file_names_a_proprietary_repository() -> None:
    """No proprietary project name may appear in a live tracked file."""
    names = _private_names()
    if not names:
        pytest.skip(
            f"no proprietary repository list at {LIST_PATH} and "
            f"{LIST_ENV_VAR} is unset -- the guard is inactive"
        )
    violations = _violations(names)
    assert violations == {}, (
        "proprietary repository names in live tracked files (move them to "
        "the per-machine catalog, or exempt the path as a dated record): "
        f"{violations}"
    )
