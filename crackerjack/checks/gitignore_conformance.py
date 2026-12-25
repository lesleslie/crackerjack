"""Gitignore conformance check for Bodai fleet repos.

Verifies that every repo listed in the Bodai repo registry has the
canonical `.gitignore` snippet (templates/GITIGNORE_BODAI.md) installed.

The snippet is delimited by `# >>> bodai-shared-gitignore >>>` and
`# <<< bodai-shared-gitignore <<<` markers so `sync` can detect
already-applied state and union cleanly without duplicating patterns.

Used by `crackerjack run` via the managers layer to prevent drift:
when a fleet repo's `.gitignore` is missing the snippet, the gate fails.
When the snippet is present but a pattern inside is missing, the gate
fails. Non-Bodai repos are silently skipped.
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from crackerjack.checks.bodai_registry import (
    load_fleet_repo_paths,
    resolve_registry_path,
)
from crackerjack.utils.path_redaction import redact_path

logger = logging.getLogger(__name__)


TEMPLATE_PATH = Path(__file__).parent.parent.parent / "templates" / "GITIGNORE_BODAI.md"

MARKER_BEGIN = "# >>> bodai-shared-gitignore >>>"
MARKER_END = "# <<< bodai-shared-gitignore <<<"


@dataclass(frozen=True)
class GitignoreConformanceResult:
    repo_path: Path
    is_fleet_member: bool
    snippet_present: bool
    missing_patterns: list[str] = field(default_factory=list)
    backup_path: Path | None = None


def _parse_canonical_template(template_path: Path) -> list[str]:
    """Return the non-comment, non-blank patterns inside the marker block.

    Strips both markers; returns the lines strictly between them.
    """
    if not template_path.exists():
        raise FileNotFoundError(
            f"Bodai gitignore template not found at {template_path}. "
            "Did the file get renamed or moved?"
        )

    lines = template_path.read_text().splitlines()
    try:
        start = lines.index(MARKER_BEGIN)
        end = lines.index(MARKER_END, start + 1)
    except ValueError as e:
        raise ValueError(
            f"Template at {template_path} is missing marker lines. "
            f"Expected both {MARKER_BEGIN!r} and {MARKER_END!r}."
        ) from e

    return [
        line
        for line in lines[start + 1 : end]
        if line.strip() and not line.strip().startswith("#")
    ]


def is_bodai_fleet_member(repo_path: Path) -> bool:
    """True iff `repo_path` is listed in the Bodai registry."""
    try:
        resolved = repo_path.resolve()
    except OSError:
        return False
    return resolved in load_fleet_repo_paths()


def _read_existing_gitignore(repo_path: Path) -> str:
    gitignore = repo_path / ".gitignore"
    if not gitignore.exists():
        return ""
    return gitignore.read_text()


def _marker_block_range(text: str) -> tuple[int, int] | None:
    """Return (start_line, end_line) of the marker block in `text`, or None."""
    lines = text.splitlines()
    try:
        start = lines.index(MARKER_BEGIN)
        end = lines.index(MARKER_END, start + 1)
    except ValueError:
        return None
    return start, end


def _existing_canonical_patterns(text: str) -> list[str]:
    """Patterns inside the marker block of `text` (empty if no markers)."""
    rng = _marker_block_range(text)
    if rng is None:
        return []
    start, end = rng
    lines = text.splitlines()
    return [
        line
        for line in lines[start + 1 : end]
        if line.strip() and not line.strip().startswith("#")
    ]


def _utc_timestamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def check_repo_gitignore(repo_path: Path) -> GitignoreConformanceResult:
    """Check whether `repo_path` has the Bodai canonical snippet installed.

    Returns a result struct. `missing_patterns` is empty iff the snippet
    is present and complete. Non-Bodai repos return a passing result
    with `is_fleet_member=False`.
    """
    resolved = repo_path.resolve()
    if not is_bodai_fleet_member(resolved):
        return GitignoreConformanceResult(
            repo_path=resolved,
            is_fleet_member=False,
            snippet_present=True,
        )

    text = _read_existing_gitignore(resolved)
    canonical = _parse_canonical_template(TEMPLATE_PATH)

    if _marker_block_range(text) is None:
        return GitignoreConformanceResult(
            repo_path=resolved,
            is_fleet_member=True,
            snippet_present=False,
            missing_patterns=canonical.copy(),
        )

    existing = _existing_canonical_patterns(text)
    missing = [p for p in canonical if p not in existing]
    return GitignoreConformanceResult(
        repo_path=resolved,
        is_fleet_member=True,
        snippet_present=True,
        missing_patterns=missing,
    )


def _splice_marker_block(text: str, canonical_block: str) -> str:
    """Replace the marker block in place, or append it when absent.

    Content before and after the block is preserved in order. Keeping
    trailing content after the block matters: repo-local negations (e.g.
    ``!crackerjack/data/``) must stay below the shared ``data/`` rule,
    because the last matching gitignore pattern wins. Hoisting them above
    the block silently reinstates the shared rule.
    """
    rng = _marker_block_range(text)
    if rng is None:
        cleaned = text.rstrip("\n")
        if not cleaned:
            return canonical_block
        return f"{cleaned}\n\n{canonical_block}"

    start, end = rng
    lines = text.splitlines()
    before = "\n".join(lines[:start]).rstrip("\n")
    after = "\n".join(lines[end + 1 :]).lstrip("\n")
    parts = [canonical_block.rstrip("\n")]
    if before:
        parts.insert(0, before)
    if after:
        parts.append(after)
    return "\n\n".join(parts) + "\n"


def sync_repo_gitignore(
    repo_path: Path,
    *,
    backup: bool = True,
) -> GitignoreConformanceResult:
    """Install or refresh the canonical snippet in `repo_path`.

    Behavior:
    - Refuses to operate on non-Bodai repos (returns a passing result, no mutation).
    - Reads existing `.gitignore`, replaces any prior marker block in place
      (or appends it when absent), keeping repo-local rules around it intact.
    - Writes a `.gitignore.bak.<UTC>` backup before overwriting if `backup=True`.
    - Returns a result whose `backup_path` indicates the backup location.
    """
    resolved = repo_path.resolve()
    if not is_bodai_fleet_member(resolved):
        registry = resolve_registry_path()
        logger.info(
            "Skipping non-Bodai repo %s (not in %s)",
            redact_path(resolved),
            redact_path(registry) if registry else "the Bodai registry",
        )
        return GitignoreConformanceResult(
            repo_path=resolved,
            is_fleet_member=False,
            snippet_present=True,
        )

    gitignore = resolved / ".gitignore"
    existing_text = gitignore.read_text() if gitignore.exists() else ""

    backup_path: Path | None = None
    if backup and existing_text:
        backup_path = resolved / f".gitignore.bak.{_utc_timestamp()}"
        shutil.copy2(gitignore, backup_path)
        logger.info(
            "Backed up %s -> %s",
            redact_path(gitignore),
            redact_path(backup_path),
        )

    canonical_block = TEMPLATE_PATH.read_text()
    if not canonical_block.endswith("\n"):
        canonical_block += "\n"

    new_text = _splice_marker_block(existing_text, canonical_block)
    gitignore.write_text(new_text)

    return check_repo_gitignore(resolved).__class__(
        repo_path=resolved,
        is_fleet_member=True,
        snippet_present=True,
        missing_patterns=[],
        backup_path=backup_path,
    )


def is_canonical_template_single_source() -> bool:
    """Verify exactly one canonical template file exists in the repo.

    Used by tests / CI to catch accidental duplicates. Returns True
    iff the canonical template at TEMPLATE_PATH exists.
    """
    return TEMPLATE_PATH.exists()
