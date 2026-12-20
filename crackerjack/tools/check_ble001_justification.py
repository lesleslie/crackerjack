"""Justification gate for newly added blind-except suppressions.

Active hook name: ``check-ble001-justification`` (fast hook).

Inspects the *added* lines of every Python file changed between ``main``
and ``HEAD`` (``git diff main...HEAD``, ``tests/`` excluded) and fails when
a new ruff ``BLE001`` suppression comment carries no recognised reason.
Pre-existing suppressions are never reported; only lines the branch adds.

A justification is recognised when the text after the suppression codes
contains either:

  - a ticket token matching ``TICKET-[A-Z]+-\\d+`` (e.g. ``TICKET-FLEET-12``),
    or
  - one of the five Phase-1 contract names: ``cli_top_level``,
    ``mcp_tool_handler``, ``tui_handler``, ``health_probe``,
    ``background_task``.

Both forms are accepted so Phase 3 (ticket) and the Phase 2 "Keep" format
(``# noqa: <codes>  # cli_top_level: ...``) agree. See
``docs/plans/2026-10-15-ble001-triage-and-refactor.md`` (Phase 3).

If ``main`` cannot be resolved (other repos, detached checkouts, a repo
with no commits) the hook exits ``0`` quietly.

Exit-code contract (mirrors ``no_conflict_markers``):

  - ``0`` — clean (or nothing to compare against)
  - ``1`` — one or more unjustified new BLE001 sites
  - ``2`` — scan error (git not on PATH, not a git repo, etc.)

The tool is deliberately read-only: it never rewrites a file.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

BASE_REF = "main"
PLAN_PATH = "docs/plans/2026-10-15-ble001-triage-and-refactor.md"

CONTRACT_NAMES: tuple[str, ...] = (
    "cli_top_level",
    "mcp_tool_handler",
    "tui_handler",
    "health_probe",
    "background_task",
)

_CODE = r"[A-Z]+[0-9]+"
NOQA_RE = re.compile(
    rf"#\s*(?:ruff:\s*)?noqa\s*:\s*(?P<codes>{_CODE}(?:\s*,\s*{_CODE})*)"
    r"(?P<tail>.*)$",
    re.IGNORECASE,
)
TICKET_RE = re.compile(r"\bTICKET-[A-Z]+-\d+\b")
CONTRACT_RE = re.compile(rf"\b(?:{'|'.join(CONTRACT_NAMES)})\b")
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(?P<start>\d+)(?:,\d+)? @@")

EXIT_OK = 0
EXIT_UNJUSTIFIED = 1
EXIT_SCAN_ERROR = 2


@dataclass(frozen=True)
class Violation:
    """A single added BLE001 suppression without a recognised reason."""

    path: str
    line: int
    snippet: str


def has_justification(text: str) -> bool:
    """Return True when ``text`` holds a ticket token or a contract name."""
    return bool(TICKET_RE.search(text) or CONTRACT_RE.search(text))


def check_line(line: str) -> bool | None:
    """Judge one source line.

    Returns ``None`` when the line carries no BLE001 suppression, ``True``
    when it does and is justified, ``False`` when it is unjustified.
    """
    match = NOQA_RE.search(line)
    if match is None:
        return None
    codes = {code.strip().upper() for code in match.group("codes").split(",")}
    if "BLE001" not in codes:
        return None
    return has_justification(match.group("tail"))


def _git(
    args: list[str], repo_root: Path, *, check: bool = True
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=repo_root,
        capture_output=True,
        check=check,
        text=True,
    )


def _resolves(ref: str, repo_root: Path) -> bool:
    result = _git(
        ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
        repo_root,
        check=False,
    )
    return result.returncode == 0


def _is_scannable(path: str) -> bool:
    """Python files outside ``tests/`` directories."""
    return path.endswith(".py") and "tests" not in PurePosixPath(path).parts


def get_added_lines(repo_root: Path) -> list[tuple[str, int, str]] | None:
    """Return ``(path, line_no, text)`` for each added line vs ``main``.

    Returns ``None`` when there is nothing to compare against (``main`` or
    ``HEAD`` unresolvable). Raises :class:`FileNotFoundError` if git is not
    on PATH and :class:`subprocess.CalledProcessError` if ``repo_root`` is
    not a git repo or the diff fails.
    """
    _git(["rev-parse", "--is-inside-work-tree"], repo_root)
    if not (_resolves(BASE_REF, repo_root) and _resolves("HEAD", repo_root)):
        return None
    diff = _git(
        [
            "diff",
            "--unified=0",
            "--no-color",
            "--no-ext-diff",
            "--no-renames",
            "--diff-filter=AM",
            f"{BASE_REF}...HEAD",
            "--",
            "*.py",
        ],
        repo_root,
    ).stdout

    added: list[tuple[str, int, str]] = []
    path: str | None = None
    line_no = 0
    for raw in diff.splitlines():
        if raw.startswith("+++ "):
            target = raw[4:].split("\t", 1)[0]
            path = target[2:] if target.startswith("b/") else None
            if path is not None and not _is_scannable(path):
                path = None
        elif raw.startswith("@@"):
            hunk = _HUNK_RE.match(raw)
            line_no = int(hunk.group("start")) if hunk else 0
        elif raw.startswith("+") and not raw.startswith("+++"):
            if path is not None:
                added.append((path, line_no, raw[1:]))
            line_no += 1
    return added


def scan_repo(repo_root: Path) -> list[Violation]:
    """Return every unjustified new BLE001 site; empty list means clean."""
    added = get_added_lines(repo_root)
    if added is None:
        return []
    return [
        Violation(path=path, line=line_no, snippet=text)
        for path, line_no, text in added
        if check_line(text) is False
    ]


def _print_violations(violations: list[Violation]) -> None:
    """Render ``path:line: message`` per violation, then a one-line summary."""
    for item in violations:
        sys.stderr.write(
            f"{item.path}:{item.line}: BLE001 suppression has no recognised "
            f"justification: {item.snippet.strip()}\n"
        )
    sys.stderr.write(
        f"check-ble001-justification: {len(violations)} new BLE001 "
        f"suppression(s) without a reason. Add a TICKET-<TEAM>-<N> token or "
        f"one of the contract names ({', '.join(CONTRACT_NAMES)}) after the "
        f"suppression. See {PLAN_PATH} (Phase 3).\n"
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. The optional argv is honored for testability.

    Exit codes: 0 clean, 1 unjustified sites found, 2 scan error.
    """
    _ = argv  # no positional args today; reserved for future overrides
    repo_root = Path.cwd()
    try:
        violations = scan_repo(repo_root)
    except FileNotFoundError as exc:
        sys.stderr.write(f"check-ble001-justification: git not on PATH: {exc}\n")
        return EXIT_SCAN_ERROR
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(
            "check-ble001-justification: git failed: "
            f"{(exc.stderr or '').strip() or exc}\n"
        )
        return EXIT_SCAN_ERROR
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"check-ble001-justification: scan failed: {exc}\n")
        return EXIT_SCAN_ERROR

    if not violations:
        return EXIT_OK

    _print_violations(violations)
    return EXIT_UNJUSTIFIED


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
