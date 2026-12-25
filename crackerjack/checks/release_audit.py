"""Release audit check for mcp-common (and other Bodai components).

Verifies that:
1. CHANGELOG "Added" claims have corresponding source symbols
2. CHANGELOG "Removed" claims no longer have those source symbols
3. AGENTS.md version claim matches pyproject.toml
4. AGENTS.md coverage claim matches .coverage-ratchet.json
5. AGENTS.md test count claim matches pytest --collect-only
6. AGENTS.md package structure paths exist on disk

The CHANGELOG claims checked are the ones in the release being
published — the topmost version section. Historical sections are not
re-verified against today's source; see :func:`_parse_changelog` for
why that distinction matters.

Used by `crackerjack --all` to prevent broken releases (e.g., 0.24.0
where documented methods were silently removed in the version bump).
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class ClaimType(Enum):
    ADDED = "added"
    REMOVED = "removed"


@dataclass(frozen=True)
class ChangelogClaim:
    claim_type: ClaimType
    symbol: str
    context: str = ""
    # True when the captured symbol looks like a file path (e.g.
    # ``audit_cli_inventory.py``) rather than a Python identifier
    # (e.g. ``mymodule.MyClass.method``). File-path claims are verified
    # by filesystem existence, not by searching source for a def/class.
    is_file_path: bool = False


@dataclass(frozen=True)
class InstructionClaim:
    kind: str  # "version" | "coverage" | "test_count" | "package_path"
    value: str
    context: str = ""


@dataclass(frozen=True)
class VerifyResult:
    passed: bool
    source: str  # "changelog" | "agents_md"
    claim: ChangelogClaim | InstructionClaim | None
    message: str


@dataclass
class ReleaseAuditReport:
    passed: bool
    results: list[VerifyResult] = field(default_factory=list)

    def format_text(self) -> str:
        lines = ["Release Audit Report", "===================="]
        for r in self.results:
            tag = "[PASS]" if r.passed else "[FAIL]"
            lines.append(f"{tag} {r.message}")
        n_fail = sum(1 for r in self.results if not r.passed)
        lines.extend(("", f"Result: {'FAIL' if n_fail else 'PASS'} ({n_fail} errors)"))
        return "\n".join(lines)

    def exit_code(self) -> int:
        return 0 if self.passed else 1


def _parse_changelog(text: str) -> list[ChangelogClaim]:
    """Parse CHANGELOG.md for Added/Removed claims.

    Recognizes both formats:
    - Structured: ### Added\n- `fully.qualified.symbol`
    - Prose: ### Added\n- Add SymbolName (Plan Task X)

    Only the TOPMOST version section is parsed — the release being
    published. A publish gate asks "do the claims in THIS release
    describe the tree?", and the topmost section is that release:
    ``ChangelogGenerator._insert_new_section`` prepends the new
    version's section at the first ``## [`` heading during the bump,
    and the changelogs are newest-first.

    History is not parsed, and that is the whole point. A symbol that
    was legitimately added in 0.34.0 may have moved to another repo
    since, and re-verifying every historical ``### Added`` bullet
    against today's source makes the gate fail FOREVER on a changelog
    that was accurate when it was written. mcp-common is the live
    case: 0.34.0 claims ``ProviderConfig.default_headers``, the whole
    LLM layer moved to oneiric on 2026-11-14, and every publish since
    fails on a bullet that was true when it was written.

    A changelog with no version heading at all is parsed in full —
    there is no section to scope to, so nothing is silently dropped.
    """
    claims: list[ChangelogClaim] = []
    current_section: ClaimType | None = None
    version_heading_seen = False

    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            # A version heading opens a release section. The first one
            # is the release being published; the next one starts
            # history, which this gate does not verify.
            if version_heading_seen:
                break
            version_heading_seen = True
            current_section = None
            continue
        if stripped == "### Added":
            current_section = ClaimType.ADDED
            continue
        if stripped == "### Removed":
            current_section = ClaimType.REMOVED
            continue
        if stripped.startswith("### "):
            current_section = None
            continue
        if current_section is None:
            continue
        if not stripped.startswith("- "):
            continue
        bullet = stripped[2:]
        # Try backticked fully-qualified first
        m = re.search(r"`([\w.]+)`", bullet)
        if m:
            symbol = m.group(1)
        else:
            # Try "Add/Remove Name" prose pattern with optional repo prefix.
            # Real mcp-common CHANGELOG entries use the form
            # "mcp-common: Add MCPServerCLIFactory.register_lifecycle_handlers".
            # The captured repo prefix (e.g. "mcp-common") gets translated to
            # its Python module form ("mcp_common") and prepended to the
            # symbol so verification can locate the definition in source.
            m = re.match(
                r"(?:([\w-]+):\s+)?(?:Add(?:ed|ing)?|Remov(?:ed|ing))\s+([\w]+(?:\.[\w]+)+)",
                bullet,
            )
            if not m:
                continue
            repo_prefix = m.group(1)
            symbol_tail = m.group(2)
            if repo_prefix:
                module_prefix = repo_prefix.replace("-", "_")
                symbol = f"{module_prefix}.{symbol_tail}"
            else:
                symbol = symbol_tail
        # Require module-qualified paths (contains at least one dot)
        # and validate the captured token is a valid Python identifier
        # path like "mymodule.MyClass.new_method" or
        # "mcp_common.cli.factory.MCPServerCLIFactory.register_lifecycle_handlers".
        # Bare words like "Prometheus" or "TLS" get rejected.
        if "." not in symbol or not re.fullmatch(
            r"[A-Za-z_][\w]*(\.[A-Za-z_][\w]*)+", symbol
        ):
            continue
        claims.append(
            ChangelogClaim(
                claim_type=current_section,
                symbol=symbol,
                is_file_path=_is_file_path_symbol(symbol),
                context=bullet,
            )
        )
    return claims


def _parse_agents_md(text: str) -> list[InstructionClaim]:
    """Parse AGENTS.md for version, coverage, test_count, package_path claims."""
    claims: list[InstructionClaim] = []
    for line in text.splitlines():
        # Version: "Current Status: vX.Y.Z"
        m = re.search(r"Current Status:\s*v?(\d+\.\d+(?:\.\d+)?)", line)
        if m:
            claims.append(
                InstructionClaim(kind="version", value=m.group(1), context=line.strip())
            )
            continue
        # Coverage: "X% line coverage" or "X% coverage"
        m = re.search(r"(\d+)\s*%\s*(?:line\s+)?coverage", line, re.IGNORECASE)
        if m:
            claims.append(
                InstructionClaim(
                    kind="coverage", value=m.group(1), context=line.strip()
                )
            )
            continue
        # Test count: require canonical claim form "N tests total" (or
        # "N test total"). Reject incidental prose mentions like
        # "20 tests in module X" or table cells like "| 20 | ... |".
        m = re.search(r"(\d+)\s+tests?\s+total", line, re.IGNORECASE)
        if m:
            claims.append(
                InstructionClaim(
                    kind="test_count", value=m.group(1), context=line.strip()
                )
            )
            continue
        # Package path: bullet under ## Package Structure
        m = re.match(r"\s*-\s+`?([\w/]+\.py)`?", line)
        if m:
            claims.append(
                InstructionClaim(
                    kind="package_path", value=m.group(1), context=line.strip()
                )
            )
    return claims


def _symbol_in_source(symbol: str, source_root: Path) -> bool:
    """Grep source tree for a fully-qualified or short symbol definition."""
    parts = symbol.rsplit(".", 1)
    if len(parts) == 2:
        _module_path, name = parts
        # Try a few patterns: def name, class name, NAME =, etc.
        patterns = [
            rf"^\s*(?:async\s+)?def\s+{re.escape(name)}\b",
            rf"^\s*class\s+{re.escape(name)}\b",
            rf"^\s*{re.escape(name)}\s*[:=]",
        ]
        for py_file in source_root.rglob("*.py"):
            try:
                content = py_file.read_text(errors="ignore")
            except OSError:
                continue
            for pat in patterns:
                if re.search(pat, content, re.MULTILINE):
                    return True
        return False
    # Single-name symbol: same logic but no module qualifier
    return _symbol_in_source(f"{symbol}.{symbol.split('.')[-1]}", source_root)


# Known file extensions the audit recognises as file-path claims (rather
# than Python identifiers). 1-5 chars, alphabetic, common across
# Bodai repos (``.py``, ``.md``, ``.toml``, ``.yaml``, ``.json``,
# ``.sh``, ``.rst``, ``.html``, ``.css``, ``.js``/``.ts``).
_KNOWN_FILE_EXTS: frozenset[str] = frozenset(
    {
        "py",
        "md",
        "toml",
        "yaml",
        "yml",
        "json",
        "sh",
        "txt",
        "cfg",
        "ini",
        "rst",
        "html",
        "css",
        "js",
        "ts",
        "tsx",
        "jsx",
    },
)


def _is_file_path_symbol(symbol: str) -> bool:
    """True if the captured CHANGELOG symbol is a file path, not a Python identifier.

    A symbol is a file path when its last ``.``-separated segment is one of
    :data:`_KNOWN_FILE_EXTS`. Real Python identifiers (e.g.
    ``mahavishnu.dev_log.write_entry``, ``mymodule.MyClass.new_method``)
    never have a final segment that matches a known extension, so the
    disambiguation is reliable in practice.

    Examples:
        ``mahavishnu.audit_cli_inventory.py`` -> True   (final segment ``py``)
        ``audit_cli_inventory.py``             -> True   (final segment ``py``)
        ``settings.workers.entries``           -> False  (final segment ``entries``)
        ``mymodule.MyClass.new_method``        -> False  (final segment ``new_method``)
    """
    parts = symbol.rsplit(".", 1)
    if len(parts) != 2:
        return False
    ext = parts[1].lower()
    if ext not in _KNOWN_FILE_EXTS:
        return False
    # Reject 1-char "extensions" like ``a.b`` where ``b`` happens to be
    # in the set — extensions are conventionally 2-5 chars. (Defensive;
    # no current extension in the set is 1 char, but the check is cheap.)
    return 2 <= len(ext) <= 5


def _file_path_candidates(
    symbol: str,
    project_root: Path,
    source_root: Path,
) -> list[Path]:
    """Generate filesystem candidates to verify a file-path CHANGELOG claim.

    The captured symbol may be the bare basename (``audit_cli_inventory.py``)
    or include a repo/module prefix that the parser prepended
    (``mahavishnu.audit_cli_inventory.py``). We try the basename AND
    the symbol-as-path (with each ``.`` mapped to ``/``) in each
    Bodai-standard location.

    Search roots (in priority order):
        1. ``<project_root>/scripts``  — utility scripts (Bodai convention)
        2. ``<project_root>/tests``    — test helpers
        3. ``<project_root>/docs``     — long-form docs
        4. ``<project_root>``          — top-level
        5. ``<source_root>``           — inside the package

    The basename is reconstructed as the last TWO ``.``-separated segments
    (``audit_cli_inventory`` + ``py`` = ``audit_cli_inventory.py``) so the
    extension stays attached. The full-path form treats each ``.`` as a
    directory boundary, which covers the rare case where a CHANGELOG
    entry references a nested path like ``docs.specs.foo.md``.
    """
    parts = symbol.split(".")
    if len(parts) >= 2:
        basename = ".".join(parts[-2:])  # e.g. "audit_cli_inventory.py"
        full_path = Path(*parts)  # treat each ``.`` as a directory boundary
    else:
        basename = symbol
        full_path = Path(symbol)
    candidates: list[Path] = []
    for path in (basename, full_path):
        for root in (
            project_root / "scripts",
            project_root / "tests",
            project_root / "docs",
            project_root,
            source_root,
        ):
            candidates.append(root / path)
    return candidates


def _file_path_exists(
    symbol: str,
    project_root: Path,
    source_root: Path,
) -> bool:
    """True if any candidate filesystem path for ``symbol`` exists on disk."""
    return any(
        p.exists() for p in _file_path_candidates(symbol, project_root, source_root)
    )


def _verify_added(
    claim: ChangelogClaim,
    source_root: Path,
    project_root: Path,
) -> VerifyResult:
    if claim.is_file_path:
        if _file_path_exists(claim.symbol, project_root, source_root):
            return VerifyResult(
                True,
                "changelog",
                claim,
                f"CHANGELOG: {claim.symbol} added — file verified on disk",
            )
        return VerifyResult(
            False,
            "changelog",
            claim,
            f"CHANGELOG claims {claim.symbol} was added but the file does not exist",
        )
    if _symbol_in_source(claim.symbol, source_root):
        return VerifyResult(
            True, "changelog", claim, f"CHANGELOG: {claim.symbol} added — verified"
        )
    return VerifyResult(
        False,
        "changelog",
        claim,
        f"CHANGELOG claims {claim.symbol} was added but no definition found in source",
    )


def _verify_removed(
    claim: ChangelogClaim,
    source_root: Path,
    project_root: Path,
) -> VerifyResult:
    if claim.is_file_path:
        if not _file_path_exists(claim.symbol, project_root, source_root):
            return VerifyResult(
                True,
                "changelog",
                claim,
                f"CHANGELOG: {claim.symbol} removed — file no longer on disk",
            )
        return VerifyResult(
            False,
            "changelog",
            claim,
            f"CHANGELOG claims {claim.symbol} was removed but the file still exists",
        )
    if not _symbol_in_source(claim.symbol, source_root):
        return VerifyResult(
            True, "changelog", claim, f"CHANGELOG: {claim.symbol} removed — verified"
        )
    return VerifyResult(
        False,
        "changelog",
        claim,
        f"CHANGELOG claims {claim.symbol} was removed but definition still exists in source",
    )


def _read_pyproject_version(path: Path) -> str | None:
    """Extract `version = "X.Y.Z"` from pyproject.toml."""
    try:
        text = path.read_text()
    except FileNotFoundError:
        return None
    m = re.search(r'version\s*=\s*["\']([^"\']+)["\']', text)
    return m.group(1) if m else None


def _load_ratchet(path: Path) -> tuple[dict[str, object] | None, str | None]:
    """Load the ratchet and report why it cannot be trusted.

    Returns ``(data, None)`` when the ratchet is sound, and
    ``(None, defect)`` otherwise. ``defect`` is one of:

    - ``"missing"`` — the file does not exist.
    - ``"malformed"`` — the file is not JSON, is not an object, or has
      no ``current_minimum``.
    - ``"stale"`` — the file parses but no longer describes the
      measured coverage (see :func:`_is_ratchet_stale`).
    """
    import json

    try:
        raw = path.read_text()
    except FileNotFoundError:
        return None, "missing"

    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None, "malformed"

    if not isinstance(data, dict) or "current_minimum" not in data:
        return None, "malformed"

    if _is_ratchet_stale(data, project_root=path.parent):
        return None, "stale"

    return data, None


def _read_ratchet_floor(path: Path) -> float | None:
    """Extract `current_minimum` from .coverage-ratchet.json.

    Returns ``None`` if the ratchet file is missing, malformed, or
    **stale** (older than ``RATCHET_MAX_AGE_DAYS`` days, or its recorded
    ``coverage_data_mtime`` no longer matches the on-disk
    ``coverage.json``). A stale ratchet is treated as missing so the
    operator must regenerate it from a fresh coverage measurement
    before the release audit can certify a coverage claim. See
    ``.claude/decisions/2026-10-13-ratchet-staleness.md`` for the
    policy.
    """
    data, _defect = _load_ratchet(path)
    if data is None:
        return None

    floor = data["current_minimum"]
    if isinstance(floor, str):
        try:
            return float(floor)
        except ValueError:
            return None
    if isinstance(floor, (int, float)):
        return float(floor)
    return None


def _ratchet_defect_message(ratchet_path: Path) -> str:
    """Describe why the ratchet could not certify a coverage claim.

    The distinction matters: a missing file and a stale file need
    different remedies, and reporting both as "could not be read" sends
    the operator looking for a file that is present and perfectly
    readable.
    """
    _data, defect = _load_ratchet(ratchet_path)
    if defect == "stale":
        return (
            "is stale — it no longer describes the measured coverage. "
            "Regenerate it from a fresh coverage measurement: run the "
            "tests so they write coverage.json (`pytest --cov=<pkg> "
            "--cov-report=json`, or any run whose addopts carry "
            "`--cov-report=json`), and THEN refresh the ratchet with "
            "`crackerjack run --coverage-ratchet`. The order matters — "
            "the ratchet records the mtime of the coverage.json it was "
            "derived from, so a test run after the refresh makes it "
            "stale again. Running the publish stage alone will NOT "
            "refresh it: that stage runs no tests, so there is no "
            "coverage.json for the refresh to read."
        )
    if defect == "malformed":
        return "could not be read (malformed JSON)"
    return "could not be read (file not found)"


# Maximum age for a ratchet file to be considered trustworthy. After
# this window, a fresh coverage measurement is required. The value is
# conservative (30 days) because a coverage floor older than the
# code's last release is more likely to be a stale claim than a
# trustworthy one. Configurable per-repo (TODO: surface in
# settings.documentation.coverage_ratchet_max_age_days).
RATCHET_MAX_AGE_DAYS = 30


# Tolerance (in percentage points) for the AGENTS.md coverage claim vs
# the measured coverage in `coverage.json`. The audit permits the claim
# to drift up to this many points from measured — this absorbs noise
# from committing partial work or from small test suites skewing the
# average — but flags anything more as a documentation lie. Sized so
# ``+1pp`` slips but ``+5pp`` doesn't.
COVERAGE_TOLERANCE_PP = 2.0


def _is_ratchet_stale(
    data: dict[str, object],
    project_root: Path,
) -> bool:
    """Return True if the ratchet should be treated as missing.

    A ratchet is stale if any of the following holds:

    1. **No ``generated_at``** — the ratchet was written before the
       staleness-metadata block was added (pre-2026-10-13). Treated
       as stale so operators regenerate it once and pick up the new
       metadata.
    2. **Time-stale**: ``generated_at`` is older than
       ``RATCHET_MAX_AGE_DAYS`` days.
    3. **Data-stale**: the ratchet records a ``coverage_data_path``
       and ``coverage_data_mtime``, the on-disk file at that path
       still exists, and its mtime differs. This catches the case
       where the ratchet was rewritten by hand or by an older
       crackerjack that did not update ``coverage_data_mtime``.

    A ratchet with no ``coverage_data_path`` (because no
    ``coverage.json`` existed when it was written) is time-stale
    only — the data-stale check is skipped.
    """
    from datetime import UTC, datetime, timedelta

    generated_at = data.get("generated_at")
    if not isinstance(generated_at, str):
        return True

    try:
        generated_dt = datetime.fromisoformat(generated_at)
    except ValueError:
        return True

    # Naive timestamps are treated as UTC. ``fromisoformat`` accepts
    # both with and without a ``+HH:MM`` suffix; normalize so the
    # subtraction below doesn't fail on mixed-aware/naive math.
    if generated_dt.tzinfo is None:
        generated_dt = generated_dt.replace(tzinfo=UTC)

    if datetime.now(UTC) - generated_dt > timedelta(days=RATCHET_MAX_AGE_DAYS):
        return True

    coverage_data_path_str = data.get("coverage_data_path")
    coverage_data_mtime = data.get("coverage_data_mtime")
    if not (
        isinstance(coverage_data_path_str, str)
        and isinstance(coverage_data_mtime, (int, float))
    ):
        return False  # No coverage data tracked; time-stale is the only gate.

    coverage_data_path = Path(coverage_data_path_str)
    # The recorded path may point outside ``project_root`` (e.g., a
    # shared /tmp location from a previous installer layout). Resolve
    # the on-disk candidate as ``project_root / coverage.json`` and
    # compare against either path.
    on_disk_candidate = project_root / "coverage.json"
    target_path = (
        coverage_data_path if coverage_data_path.exists() else on_disk_candidate
    )
    if not target_path.exists():
        return False  # coverage.json was deleted; trust the ratchet's recorded mtime

    try:
        on_disk_mtime = target_path.stat().st_mtime
    except OSError:
        return False

    return on_disk_mtime != coverage_data_mtime


def _count_tests(test_root: Path) -> int | None:
    """Run pytest --collect-only -q and parse the count.

    ``--no-cov`` is not optional here. pytest-cov writes the reports
    named in the repo's ``addopts``, and a collect-only run executes no
    tests -- so without it the run rewrites ``coverage.json`` with an
    empty measurement. That changes the file's mtime, and the ratchet
    records that mtime as the provenance of its floor: the audit would
    invalidate the very ratchet it had just validated, and the NEXT
    publish would fail on a "stale" ratchet that nothing had actually
    changed. A test COUNT has no business collecting coverage.
    """
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "--collect-only",
                "-q",
                "--no-header",
                "--no-cov",
            ],
            cwd=test_root,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.SubprocessError, FileNotFoundError:
        return None
    output = result.stdout + result.stderr
    # Look for "N tests collected" or "N tests"
    m = re.search(r"(\d+)\s+tests?\s+(?:collected|found)", output)
    if m:
        return int(m.group(1))
    # Fallback: last numeric token in the summary line
    for line in reversed(output.splitlines()):
        m = re.match(r"=+\s*(\d+)\s+(?:passed|tests|collected)", line)
        if m:
            return int(m.group(1))
    return None


def _verify_version(claim: InstructionClaim, pyproject_path: Path) -> VerifyResult:
    actual = _read_pyproject_version(pyproject_path)
    if actual is None:
        return VerifyResult(
            False,
            "agents_md",
            claim,
            f"AGENTS.md claims version {claim.value} but pyproject.toml version could not be read",
        )
    if claim.value == actual:
        return VerifyResult(
            True,
            "agents_md",
            claim,
            f"AGENTS.md: version '{claim.value}' matches pyproject.toml",
        )
    return VerifyResult(
        False,
        "agents_md",
        claim,
        f"AGENTS.md claims version {claim.value} but pyproject.toml says {actual}",
    )


def _verify_coverage(claim: InstructionClaim, ratchet_path: Path) -> VerifyResult:
    floor = _read_ratchet_floor(ratchet_path)
    if floor is None:
        return VerifyResult(
            False,
            "agents_md",
            claim,
            f"AGENTS.md claims {claim.value}% coverage but {ratchet_path.name} "
            f"{_ratchet_defect_message(ratchet_path)}",
        )
    claim_value = float(claim.value)
    if claim_value < floor:
        return VerifyResult(
            False,
            "agents_md",
            claim,
            f"AGENTS.md claims {claim.value}% coverage but ratchet baseline is {floor}%",
        )
    # Tolerance check: the claim must also be within COVERAGE_TOLERANCE_PP of
    # the measured coverage recorded in `coverage.json` (the path that the
    # ratchet's `coverage_data_path` points to). This catches overclaims —
    # bragging in AGENTS.md about coverage you don't actually have — that
    # the floor check alone misses (because any claim >= floor passes).
    measured = _read_measured_coverage(ratchet_path)
    if measured is None:
        return VerifyResult(
            True,
            "agents_md",
            claim,
            f"AGENTS.md: coverage '{claim.value}%' meets ratchet baseline {floor}% "
            f"(measured coverage unavailable; tolerance check skipped)",
        )
    drift = abs(claim_value - measured)
    if drift >= COVERAGE_TOLERANCE_PP:
        return VerifyResult(
            False,
            "agents_md",
            claim,
            f"AGENTS.md claims {claim.value}% coverage but measured is "
            f"{measured:.2f}% (drift {drift:.2f}pp exceeds "
            f"{COVERAGE_TOLERANCE_PP}pp tolerance)",
        )
    return VerifyResult(
        True,
        "agents_md",
        claim,
        f"AGENTS.md: coverage '{claim.value}%' matches measured "
        f"{measured:.2f}% (drift {drift:.2f}pp within "
        f"{COVERAGE_TOLERANCE_PP}pp; floor {floor}%)",
    )


def _read_measured_coverage(ratchet_path: Path) -> float | None:
    """Read `totals.percent_covered` from the coverage.json that the ratchet
    points at via `coverage_data_path`. Returns None if the ratchet has no
    such field, the file is missing, or it can't be parsed.
    """
    import json

    try:
        ratchet = json.loads(ratchet_path.read_text())
    except FileNotFoundError, json.JSONDecodeError:
        return None

    cov_path_str = ratchet.get("coverage_data_path")
    if not isinstance(cov_path_str, str):
        return None

    cov_path = (ratchet_path.parent / cov_path_str).resolve()
    if not cov_path.exists():
        return None

    try:
        cov_data = json.loads(cov_path.read_text())
        return float(cov_data["totals"]["percent_covered"])
    except json.JSONDecodeError, KeyError, ValueError, OSError:
        return None


def _verify_test_count(claim: InstructionClaim, test_root: Path) -> VerifyResult:
    actual = _count_tests(test_root)
    if actual is None:
        return VerifyResult(
            False,
            "agents_md",
            claim,
            f"AGENTS.md claims {claim.value} tests but pytest --collect-only could not be parsed",
        )
    if int(claim.value) == actual:
        return VerifyResult(
            True,
            "agents_md",
            claim,
            f"AGENTS.md: test count '{claim.value}' matches pytest",
        )
    return VerifyResult(
        False,
        "agents_md",
        claim,
        f"AGENTS.md claims {claim.value} tests but pytest reports {actual}",
    )


def _verify_path(claim: InstructionClaim, project_root: Path) -> VerifyResult:
    target = project_root / claim.value
    if target.exists():
        return VerifyResult(
            True, "agents_md", claim, f"AGENTS.md: path '{claim.value}' exists"
        )
    return VerifyResult(
        False,
        "agents_md",
        claim,
        f"AGENTS.md references '{claim.value}' but no such file",
    )


def check_release_audit(
    *,
    project_root: Path,
    changelog_path: Path,
    agents_md_path: Path,
    pyproject_path: Path,
    ratchet_path: Path | None,
    source_root: Path,
    test_root: Path,
) -> ReleaseAuditReport:
    """Run the release-audit check.

    ``ratchet_path`` may be ``None`` or point to a non-existent file when
    the repo does not track coverage with the ratchet CLI. In that case the
    coverage claim is skipped (no Fail verdict) so non-ratchet repos can
    pass the audit. Other claim kinds (version, test count, package paths,
    CHANGELOG symbols) still run.
    """
    report = ReleaseAuditReport(passed=True)

    try:
        changelog_text = changelog_path.read_text()
        agents_text = agents_md_path.read_text()
    except FileNotFoundError as e:
        report.results.append(
            VerifyResult(
                False, "changelog", None, f"Required file not found: {e.filename}"
            )
        )
        report.passed = False
        return report

    # Verify CHANGELOG claims
    for claim in _parse_changelog(changelog_text):
        if claim.claim_type is ClaimType.ADDED:
            report.results.append(_verify_added(claim, source_root, project_root))
        else:
            report.results.append(_verify_removed(claim, source_root, project_root))

    # Verify AGENTS.md claims. Coverage is only checked when a real ratchet
    # file exists — passing ``None`` or a missing path skips the check
    # instead of producing a hard FAIL for repos that don't use ratchet.
    has_ratchet = ratchet_path is not None and ratchet_path.exists()

    for claim in _parse_agents_md(agents_text):
        if claim.kind == "version":
            report.results.append(_verify_version(claim, pyproject_path))
        elif claim.kind == "coverage":
            if has_ratchet:
                report.results.append(_verify_coverage(claim, ratchet_path))
            else:
                report.results.append(
                    VerifyResult(
                        True,
                        "agents_md",
                        claim,
                        f"AGENTS.md: coverage '{claim.value}%' skipped (no ratchet file)",
                    ),
                )
        elif claim.kind == "test_count":
            report.results.append(_verify_test_count(claim, test_root))
        elif claim.kind == "package_path":
            report.results.append(_verify_path(claim, project_root))

    report.passed = all(r.passed for r in report.results)
    return report


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Release audit check")
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--changelog", type=Path, required=True)
    parser.add_argument("--agents-md", type=Path, required=True)
    parser.add_argument("--pyproject", type=Path, required=True)
    parser.add_argument("--ratchet", type=Path, default=None)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--test-root", type=Path, required=True)
    args = parser.parse_args()
    report = check_release_audit(
        project_root=args.project_root,
        changelog_path=args.changelog,
        agents_md_path=args.agents_md,
        pyproject_path=args.pyproject,
        ratchet_path=args.ratchet,
        source_root=args.source_root,
        test_root=args.test_root,
    )
    print(report.format_text())
    sys.exit(report.exit_code())
