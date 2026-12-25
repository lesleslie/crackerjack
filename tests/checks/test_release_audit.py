"""Tests for ``crackerjack.checks.release_audit``.

The module-level audit function parses CHANGELOG.md + AGENTS.md and
verifies each claim against project state. Tests build project trees
in ``tmp_path`` rather than depending on a sibling repo's fixtures.

Note: ``release_audit.py`` contains a pre-existing bug — lines 241 and
257 use ``except X, Y:`` (Python 2 syntax) which Python 3 parses as
``except X as Y:`` (a binding form). Those branches behave
differently from intended and tests verify observable behavior, not
the comment-claimed multi-except semantics.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from crackerjack.checks.release_audit import (
    ChangelogClaim,
    ClaimType,
    InstructionClaim,
    ReleaseAuditReport,
    VerifyResult,
    _count_tests,
    _is_ratchet_stale,
    _parse_agents_md,
    _parse_changelog,
    _ratchet_defect_message,
    _read_pyproject_version,
    _read_ratchet_floor,
    _symbol_in_source,
    _verify_added,
    _verify_coverage,
    _verify_path,
    _verify_removed,
    _verify_test_count,
    _verify_version,
    check_release_audit,
)


# ---------------------------------------------------------------------------
# Dataclass / Enum surface
# ---------------------------------------------------------------------------


def test_claim_type_values() -> None:
    assert ClaimType.ADDED.value == "added"
    assert ClaimType.REMOVED.value == "removed"


def test_changelog_claim_defaults() -> None:
    c = ChangelogClaim(claim_type=ClaimType.ADDED, symbol="mymod.Foo")
    assert c.context == ""
    assert c.symbol == "mymod.Foo"


def test_instruction_claim_required_fields() -> None:
    c = InstructionClaim(kind="version", value="1.2.3")
    assert c.context == ""


def test_verify_result_constructable() -> None:
    r = VerifyResult(True, "changelog", None, "ok")
    assert r.passed is True
    assert r.source == "changelog"


def test_release_audit_report_defaults() -> None:
    rep = ReleaseAuditReport(passed=True)
    assert rep.results == []


def test_release_audit_report_format_text_no_results() -> None:
    rep = ReleaseAuditReport(passed=True)
    txt = rep.format_text()
    assert "Release Audit Report" in txt
    assert "Result: PASS" in txt
    assert "(0 errors)" in txt


def test_release_audit_report_format_text_with_failure() -> None:
    rep = ReleaseAuditReport(passed=False)
    rep.results.append(VerifyResult(False, "changelog", None, "boom"))
    txt = rep.format_text()
    assert "[FAIL] boom" in txt
    assert "Result: FAIL" in txt
    assert "(1 errors)" in txt


def test_release_audit_report_exit_code_pass() -> None:
    assert ReleaseAuditReport(passed=True).exit_code() == 0


def test_release_audit_report_exit_code_fail() -> None:
    assert ReleaseAuditReport(passed=False).exit_code() == 1


# ---------------------------------------------------------------------------
# _parse_changelog
# ---------------------------------------------------------------------------


def test_parse_changelog_added_backticked() -> None:
    text = "## v1.0.0\n### Added\n- `mymod.MyClass.new_method`\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].claim_type is ClaimType.ADDED
    assert out[0].symbol == "mymod.MyClass.new_method"


def test_parse_changelog_removed_backticked() -> None:
    text = "## v1.0.0\n### Removed\n- `mymod.OldClass.old_method`\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].claim_type is ClaimType.REMOVED


def test_parse_changelog_prose_add() -> None:
    """Prose pattern: 'Add MyClass.method' → 'MyClass.method'."""
    text = "## v1.0.0\n### Added\n- Add MyClass.method\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].symbol == "MyClass.method"


def test_parse_changelog_prose_add_repo_prefix() -> None:
    """Prose with repo prefix translates '-' → '_' and prepends."""
    text = "## v1.0.0\n### Added\n- mcp-common: Add MCPServerCLI.factory\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].symbol == "mcp_common.MCPServerCLI.factory"


def test_parse_changelog_prose_remove() -> None:
    text = "## v1.0.0\n### Removed\n- Removed OldClass.method\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].claim_type is ClaimType.REMOVED


def test_parse_changelog_prose_remove_ing_form() -> None:
    text = "## v1.0.0\n### Removed\n- Removing OldClass.method\n"
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].symbol == "OldClass.method"


def test_parse_changelog_section_change_resets() -> None:
    """A '### Other' header after Added/Removed resets current_section."""
    text = (
        "## v1.0.0\n"
        "### Added\n- `mymod.A`\n"
        "### Fixed\n- ignored\n"
        "### Removed\n- `mymod.B`\n"
    )
    out = _parse_changelog(text)
    assert [c.symbol for c in out] == ["mymod.A", "mymod.B"]
    assert out[0].claim_type is ClaimType.ADDED
    assert out[1].claim_type is ClaimType.REMOVED


def test_parse_changelog_only_parses_the_topmost_version_section() -> None:
    """Only the release being published is verified against the source.

    A publish gate asks whether the claims in THIS release describe the
    tree. Re-verifying every historical ``### Added`` bullet against
    today's source makes the gate fail forever on a changelog that was
    accurate when it was written — a symbol that has since moved to
    another repo takes the whole repo's publish down with it.
    """
    text = (
        "## [0.36.0] - 2026-11-13\n"
        "### Added\n- `mymod.Current`\n"
        "\n"
        "## [0.34.0] - 2026-10-29\n"
        "### Added\n- `mymod.MovedToAnotherRepo`\n"
        "### Removed\n- `mymod.LongGone`\n"
    )
    out = _parse_changelog(text)
    assert [c.symbol for c in out] == ["mymod.Current"]
    assert out[0].claim_type is ClaimType.ADDED


def test_parse_changelog_history_is_not_verified() -> None:
    """A historical claim whose symbol is gone must not fail the gate.

    This is the live mcp-common case: 0.34.0 claims
    ``ProviderConfig.default_headers`` and the LLM layer moved to
    oneiric on 2026-11-14, so the symbol no longer exists in
    ``mcp_common/``. The claim was true when it was written.
    """
    text = (
        "## [0.36.0] - 2026-11-13\n"
        "### Added\n- health: Let a server contribute its own readiness state\n"
        "\n"
        "## [0.34.0] - 2026-10-29\n"
        "### Added\n- llm: `ProviderConfig.default_headers` — extra HTTP headers\n"
    )
    assert _parse_changelog(text) == []


def test_parse_changelog_without_a_version_heading_parses_everything() -> None:
    """No version heading means no section to scope to — parse it all.

    Scoping must not silently drop claims from a changelog whose shape
    it does not recognise.
    """
    text = "### Added\n- `mymod.A`\n### Removed\n- `mymod.B`\n"
    out = _parse_changelog(text)
    assert [c.symbol for c in out] == ["mymod.A", "mymod.B"]


def test_parse_changelog_topmost_section_still_verifies_removed() -> None:
    """Scoping must not weaken the check on the release being published."""
    text = (
        "## [0.36.0] - 2026-11-13\n"
        "### Removed\n- `mymod.RemovedNow`\n"
        "\n"
        "## [0.34.0] - 2026-10-29\n"
        "### Added\n- `mymod.Historical`\n"
    )
    out = _parse_changelog(text)
    assert len(out) == 1
    assert out[0].claim_type is ClaimType.REMOVED
    assert out[0].symbol == "mymod.RemovedNow"


def test_parse_changelog_bare_word_rejected() -> None:
    """Single-word bullets like 'Prometheus' lack a module path → skipped."""
    text = "## v1.0.0\n### Added\n- Prometheus\n"
    assert _parse_changelog(text) == []


def test_parse_changelog_bullet_without_dash_ignored() -> None:
    text = "## v1.0.0\n### Added\nthis is prose without dash\n"
    assert _parse_changelog(text) == []


def test_parse_changelog_no_added_section() -> None:
    text = "## v1.0.0\nSome prose with no Added/Removed sections.\n"
    assert _parse_changelog(text) == []


def test_parse_changelog_invalid_python_identifier_rejected() -> None:
    """The symbol must look like 'module.path.ClassName'."""
    text = "## v1.0.0\n### Added\n- `123abc.def`\n"
    assert _parse_changelog(text) == []


# ---------------------------------------------------------------------------
# _parse_agents_md
# ---------------------------------------------------------------------------


def test_parse_agents_md_version() -> None:
    text = "## Header\nCurrent Status: v1.2.3\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "version" and c.value == "1.2.3" for c in out)


def test_parse_agents_md_version_no_v_prefix() -> None:
    text = "Current Status: 1.2.3\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "version" and c.value == "1.2.3" for c in out)


def test_parse_agents_md_coverage() -> None:
    text = "92% line coverage\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "coverage" and c.value == "92" for c in out)


def test_parse_agents_md_coverage_no_line_word() -> None:
    text = "92% coverage\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "coverage" and c.value == "92" for c in out)


def test_parse_agents_md_test_count() -> None:
    text = "100 tests total\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "test_count" and c.value == "100" for c in out)


def test_parse_agents_md_test_count_singular() -> None:
    text = "1 test total\n"
    out = _parse_agents_md(text)
    assert any(c.kind == "test_count" and c.value == "1" for c in out)


def test_parse_agents_md_test_count_rejects_prose_mention() -> None:
    """'20 tests in module X' is incidental prose — not 'total'."""
    text = "20 tests in module X\n"
    out = _parse_agents_md(text)
    assert not any(c.kind == "test_count" for c in out)


def test_parse_agents_md_package_path() -> None:
    text = "## Package Structure\n- `crackerjack/foo.py`\n"
    out = _parse_agents_md(text)
    assert any(
        c.kind == "package_path" and c.value == "crackerjack/foo.py" for c in out
    )


def test_parse_agents_md_package_path_unquoted() -> None:
    text = "- crackerjack/foo.py\n"
    out = _parse_agents_md(text)
    assert any(
        c.kind == "package_path" and c.value == "crackerjack/foo.py" for c in out
    )


# ---------------------------------------------------------------------------
# _symbol_in_source
# ---------------------------------------------------------------------------


def test_symbol_in_source_def_function(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("def my_func():\n    pass\n")
    assert _symbol_in_source("m.my_func", tmp_path) is True


def test_symbol_in_source_async_def_function(tmp_path: Path) -> None:
    """Bug-fix regression: regex must accept ``async def NAME``, not only ``def NAME``.

    Without this, any async-only ``Added`` symbol in a CHANGELOG
    (e.g. ``mcp_common.server.launcher.launch``) fails release-audit
    even though the function is defined in source.
    """
    (tmp_path / "m.py").write_text("async def launch(*, build_server):\n    pass\n")
    assert _symbol_in_source("m.launch", tmp_path) is True


def test_symbol_in_source_class(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("class MyClass:\n    pass\n")
    assert _symbol_in_source("m.MyClass", tmp_path) is True


def test_symbol_in_source_assignment(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("MY_CONSTANT = 42\n")
    assert _symbol_in_source("m.MY_CONSTANT", tmp_path) is True


def test_symbol_in_source_dataclass_field(tmp_path: Path) -> None:
    """Bug-fix regression: dataclass fields with annotations need [:=] pattern."""
    (tmp_path / "m.py").write_text(
        "from dataclasses import dataclass, field\n"
        "@dataclass\n"
        "class Settings:\n"
        "    eventbridge: 'EventBridgeSettings' = field(default_factory=dict)\n"
    )
    assert _symbol_in_source("Settings.eventbridge", tmp_path) is True


def test_symbol_in_source_missing_returns_false(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("x = 1\n")
    assert _symbol_in_source("m.nonexistent", tmp_path) is False


def test_symbol_in_source_recurses_subdirs(tmp_path: Path) -> None:
    sub = tmp_path / "pkg" / "deep"
    sub.mkdir(parents=True)
    (sub / "m.py").write_text("class Deep:\n    pass\n")
    assert _symbol_in_source("m.Deep", tmp_path) is True


def test_symbol_in_source_handles_oserror_on_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """OSError on read_text is swallowed (continue), then matching files still get found."""
    (tmp_path / "good.py").write_text("class Foo:\n    pass\n")
    (tmp_path / "bad.py").write_text("class Bar:\n    pass\n")

    real_read_text = Path.read_text

    def fake_read_text(self: Path, *a: object, **kw: object) -> str:
        if self.name == "bad.py":
            raise OSError("simulated")
        return real_read_text(self, *a, **kw)

    monkeypatch.setattr(Path, "read_text", fake_read_text)
    # Symbol lives in good.py → must still be found despite bad.py raising.
    assert _symbol_in_source("good.Foo", tmp_path) is True
    # bad.py contains 'Bar' but is unreadable → not found.
    assert _symbol_in_source("bad.Bar", tmp_path) is False


def test_symbol_in_source_single_name(tmp_path: Path) -> None:
    """Single-name symbol (no dot) recurses with module=sym, name=sym."""
    (tmp_path / "thing.py").write_text("class thing:\n    pass\n")
    assert _symbol_in_source("thing", tmp_path) is True


def test_symbol_in_source_unreadable_dir_skipped(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If every file in the tree raises OSError on read, no symbol is found."""
    (tmp_path / "a.py").write_text("class A:\n    pass\n")

    def always_raise(self: Path, *a: object, **kw: object) -> str:
        raise OSError("disk failure")

    monkeypatch.setattr(Path, "read_text", always_raise)
    assert _symbol_in_source("a.A", tmp_path) is False


# ---------------------------------------------------------------------------
# _verify_added / _verify_removed
# ---------------------------------------------------------------------------


def test_verify_added_found(tmp_path: Path) -> None:
    (tmp_path / "m.py").write_text("def hello():\n    pass\n")
    claim = ChangelogClaim(ClaimType.ADDED, "m.hello")
    r = _verify_added(claim, tmp_path, tmp_path)
    assert r.passed is True
    assert "added" in r.message


def test_verify_added_missing(tmp_path: Path) -> None:
    claim = ChangelogClaim(ClaimType.ADDED, "m.NotThere")
    r = _verify_added(claim, tmp_path, tmp_path)
    assert r.passed is False
    assert "no definition found" in r.message


def test_verify_added_file_path_found(tmp_path: Path) -> None:
    """A file-path claim is verified on disk, not by searching source."""
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "audit_cli_inventory.py").write_text("# helper\n")
    claim = ChangelogClaim(
        ClaimType.ADDED,
        "audit_cli_inventory.py",
        is_file_path=True,
    )
    r = _verify_added(claim, tmp_path, tmp_path)
    assert r.passed is True
    assert "file verified on disk" in r.message


def test_verify_added_file_path_missing(tmp_path: Path) -> None:
    """A file-path claim whose file is absent → fail."""
    claim = ChangelogClaim(
        ClaimType.ADDED,
        "audit_cli_inventory.py",
        is_file_path=True,
    )
    r = _verify_added(claim, tmp_path, tmp_path)
    assert r.passed is False
    assert "does not exist" in r.message


def test_verify_removed_actually_removed(tmp_path: Path) -> None:
    """Removed claim + symbol gone from source → pass."""
    claim = ChangelogClaim(ClaimType.REMOVED, "m.NotThere")
    r = _verify_removed(claim, tmp_path, tmp_path)
    assert r.passed is True


def test_verify_removed_still_present(tmp_path: Path) -> None:
    """Removed claim + symbol still exists → fail."""
    (tmp_path / "m.py").write_text("def still_here():\n    pass\n")
    claim = ChangelogClaim(ClaimType.REMOVED, "m.still_here")
    r = _verify_removed(claim, tmp_path, tmp_path)
    assert r.passed is False
    assert "still exists" in r.message


# ---------------------------------------------------------------------------
# _read_pyproject_version
# ---------------------------------------------------------------------------


def test_read_pyproject_version_double_quoted(tmp_path: Path) -> None:
    p = tmp_path / "pyproject.toml"
    p.write_text('[project]\nname = "x"\nversion = "1.2.3"\n')
    assert _read_pyproject_version(p) == "1.2.3"


def test_read_pyproject_version_single_quoted(tmp_path: Path) -> None:
    p = tmp_path / "pyproject.toml"
    p.write_text("version = '4.5.6'\n")
    assert _read_pyproject_version(p) == "4.5.6"


def test_read_pyproject_version_missing_returns_none(tmp_path: Path) -> None:
    assert _read_pyproject_version(tmp_path / "missing.toml") is None


def test_read_pyproject_version_no_version_key(tmp_path: Path) -> None:
    p = tmp_path / "pyproject.toml"
    p.write_text('[project]\nname = "x"\n')
    assert _read_pyproject_version(p) is None


# ---------------------------------------------------------------------------
# _read_ratchet_floor
# ---------------------------------------------------------------------------


def _write_fresh_ratchet(path: Path, current_minimum: float) -> None:
    """Write a ratchet file with a current ``generated_at``.

    Ratchets without ``generated_at`` (or with an old one) are
    treated as missing by the staleness check; tests that need a
    trustworthy ratchet should use this helper.
    """
    import datetime

    path.write_text(
        json.dumps(
            {
                "current_minimum": current_minimum,
                "generated_at": datetime.datetime.now().isoformat(),
            }
        )
    )


def _write_fresh_ratchet_with_measured(
    path: Path,
    current_minimum: float,
    measured_pct: float,
) -> None:
    """Write a ratchet that points at a real ``coverage.json`` on disk.

    Used by tests that need to exercise the tolerance check
    (``|claim - measured| < COVERAGE_TOLERANCE_PP``) — the ratchet's
    ``coverage_data_path`` and ``coverage_data_mtime`` are populated
    to keep staleness happy.
    """
    import datetime

    coverage_json = path.parent / "coverage.json"
    coverage_json.write_text(json.dumps({"totals": {"percent_covered": measured_pct}}))

    path.write_text(
        json.dumps(
            {
                "current_minimum": current_minimum,
                "generated_at": datetime.datetime.now().isoformat(),
                "coverage_data_path": str(coverage_json),
                "coverage_data_mtime": coverage_json.stat().st_mtime,
            }
        )
    )


def test_read_ratchet_floor_valid(tmp_path: Path) -> None:
    p = tmp_path / "ratchet.json"
    _write_fresh_ratchet(p, 89.5)
    assert _read_ratchet_floor(p) == 89.5


def test_read_ratchet_floor_missing_returns_none(tmp_path: Path) -> None:
    """File not found → None (does not raise)."""
    assert _read_ratchet_floor(tmp_path / "missing.json") is None


def test_read_ratchet_floor_no_current_minimum_key(tmp_path: Path) -> None:
    """No 'current_minimum' key → None (does not raise)."""
    p = tmp_path / "ratchet.json"
    p.write_text(json.dumps({"other": 1.0}))
    assert _read_ratchet_floor(p) is None


# ---------------------------------------------------------------------------
# _read_ratchet_floor staleness (RATCHET_MAX_AGE_DAYS window)
# ---------------------------------------------------------------------------


def test_read_ratchet_floor_fresh_with_timestamp(tmp_path: Path) -> None:
    """Fresh ratchet with ``generated_at`` returns the floor."""
    import datetime

    p = tmp_path / "ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": 89.5,
                "generated_at": datetime.datetime.now().isoformat(),
            }
        )
    )
    assert _read_ratchet_floor(p) == 89.5


def test_read_ratchet_floor_old_timestamp_returns_none(tmp_path: Path) -> None:
    """Ratchet older than ``RATCHET_MAX_AGE_DAYS`` is treated as missing."""
    import datetime

    p = tmp_path / "ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": 89.5,
                "generated_at": (
                    datetime.datetime.now() - datetime.timedelta(days=60)
                ).isoformat(),
            }
        )
    )
    assert _read_ratchet_floor(p) is None


def test_read_ratchet_floor_legacy_no_generated_at_returns_none(
    tmp_path: Path,
) -> None:
    """Legacy ratchet without ``generated_at`` is treated as stale.

    Pre-2026-10-13 ratchets have no staleness metadata. They must be
    regenerated so the new metadata block gets written; otherwise
    they cannot certify a coverage claim.
    """
    p = tmp_path / "ratchet.json"
    p.write_text(json.dumps({"current_minimum": 89.5}))
    assert _read_ratchet_floor(p) is None


def test_read_ratchet_floor_coverage_data_mtime_drift_returns_none(
    tmp_path: Path,
) -> None:
    """Ratchet whose ``coverage_data_mtime`` does not match on-disk mtime is stale.

    This catches the case where the ratchet was rewritten by hand or
    by a pre-staleness-aware crackerjack that did not update the
    ``coverage_data_mtime`` field. The on-disk coverage.json has
    changed (different mtime), so the ratchet's floor does not
    reflect the current code.
    """
    import datetime
    import time

    coverage_json = tmp_path / "coverage.json"
    coverage_json.write_text("{}")  # contents don't matter; only mtime

    p = tmp_path / "ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": 89.5,
                "generated_at": datetime.datetime.now().isoformat(),
                "coverage_data_path": str(coverage_json),
                # Set a recorded mtime that's deliberately different
                # from the actual file mtime.
                "coverage_data_mtime": coverage_json.stat().st_mtime - 100.0,
            }
        )
    )
    assert _read_ratchet_floor(p) is None


def test_ratchet_defect_message_stale_names_a_remedy_that_works(
    tmp_path: Path,
) -> None:
    """The stale-ratchet remedy must not name the publish stage.

    The publish stage runs no tests, so it has no ``coverage.json`` to
    refresh the ratchet from — telling the operator to run it sent them
    in a circle: they ran the publish stage, it failed on the stale
    ratchet, and the message told them to run the publish stage again.
    """
    import datetime

    p = tmp_path / ".coverage-ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": 89.0,
                # Older than RATCHET_MAX_AGE_DAYS (30): the ratchet is
                # time-stale, which is the defect this message reports.
                "generated_at": (
                    datetime.datetime.now(datetime.UTC) - datetime.timedelta(days=40)
                ).isoformat(),
            }
        )
    )

    message = _ratchet_defect_message(p)

    assert "is stale" in message
    # The publish stage cannot refresh the ratchet; naming it is the bug.
    assert "--publish" not in message
    # It must name what actually regenerates the ratchet.
    assert "coverage.json" in message
    assert "--coverage-ratchet" in message
    # And it must state the order: the ratchet records the mtime of the
    # coverage.json it was derived from, so a test run after the
    # refresh invalidates it again.
    assert "THEN" in message


# ---------------------------------------------------------------------------
# _verify_version
# ---------------------------------------------------------------------------


def test_verify_version_matches(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('version = "1.2.3"\n')
    claim = InstructionClaim(kind="version", value="1.2.3")
    r = _verify_version(claim, tmp_path / "pyproject.toml")
    assert r.passed is True


def test_verify_version_mismatch(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text('version = "9.9.9"\n')
    claim = InstructionClaim(kind="version", value="1.2.3")
    r = _verify_version(claim, tmp_path / "pyproject.toml")
    assert r.passed is False
    assert "9.9.9" in r.message


def test_verify_version_unreadable(tmp_path: Path) -> None:
    claim = InstructionClaim(kind="version", value="1.2.3")
    r = _verify_version(claim, tmp_path / "missing.toml")
    assert r.passed is False
    assert "could not be read" in r.message


# ---------------------------------------------------------------------------
# _verify_coverage
# ---------------------------------------------------------------------------


def test_verify_coverage_meets_baseline(tmp_path: Path) -> None:
    _write_fresh_ratchet(tmp_path / "ratchet.json", 89.0)
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is True


def test_verify_coverage_equals_baseline(tmp_path: Path) -> None:
    _write_fresh_ratchet(tmp_path / "ratchet.json", 92.0)
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is True


def test_verify_coverage_below_baseline(tmp_path: Path) -> None:
    _write_fresh_ratchet(tmp_path / "ratchet.json", 95.0)
    claim = InstructionClaim(kind="coverage", value="80")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is False
    assert "below" in r.message or "ratchet baseline" in r.message


def test_verify_coverage_unreadable(tmp_path: Path) -> None:
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, tmp_path / "missing.json")
    assert r.passed is False
    assert "could not be read" in r.message


def test_verify_coverage_within_tolerance(tmp_path: Path) -> None:
    """Claim within COVERAGE_TOLERANCE_PP of measured passes the tolerance check.

    Sets floor=80%, measured=95.6%, claim=96 — drift 0.4pp, well within
    the 2.0pp band; should PASS with the new tolerance-aware message.
    """
    _write_fresh_ratchet_with_measured(
        tmp_path / "ratchet.json", current_minimum=80.0, measured_pct=95.6
    )
    claim = InstructionClaim(kind="coverage", value="96", context="test")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is True
    assert "tolerance check" not in r.message or "matches measured" in r.message
    assert "95" in r.message  # measured coverage surfaces in the message


def test_verify_coverage_claim_exceeds_tolerance(tmp_path: Path) -> None:
    """Claim that drifts too far from measured is flagged as a documentation lie.

    floor=80%, measured=95.6%, claim=99 — drift 3.4pp > 2.0pp tolerance;
    should FAIL with the drift message even though 99 > 80 (floor check
    alone would have passed).
    """
    _write_fresh_ratchet_with_measured(
        tmp_path / "ratchet.json", current_minimum=80.0, measured_pct=95.6
    )
    claim = InstructionClaim(kind="coverage", value="99", context="test")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is False
    assert "tolerance" in r.message
    assert "measured" in r.message
    assert "95" in r.message


def test_verify_coverage_no_coverage_data_falls_back_to_floor(
    tmp_path: Path,
) -> None:
    """Ratchet without ``coverage_data_path`` skips tolerance and falls back to floor.

    The tolerance check is opt-in: ratchets without measured-coverage
    pointers (e.g., regenerations that pre-date the 2026-10-13 schema)
    still pass via the floor-only check.
    """
    _write_fresh_ratchet(tmp_path / "ratchet.json", current_minimum=89.0)
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, tmp_path / "ratchet.json")
    assert r.passed is True
    assert "tolerance check skipped" in r.message


# ---------------------------------------------------------------------------
# _verify_path
# ---------------------------------------------------------------------------


def test_verify_path_exists(tmp_path: Path) -> None:
    (tmp_path / "exists.py").touch()
    claim = InstructionClaim(kind="package_path", value="exists.py")
    r = _verify_path(claim, tmp_path)
    assert r.passed is True


def test_verify_path_missing(tmp_path: Path) -> None:
    claim = InstructionClaim(kind="package_path", value="does_not_exist.py")
    r = _verify_path(claim, tmp_path)
    assert r.passed is False
    assert "no such file" in r.message


# ---------------------------------------------------------------------------
# _count_tests (subprocess boundary)
# ---------------------------------------------------------------------------


def test_count_tests_parses_n_tests_collected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Parses 'N tests collected' from pytest --collect-only output."""

    class _FakeCompleted:
        stdout = "5 tests collected\n"
        stderr = ""
        returncode = 0

    def fake_run(*a: object, **kw: object) -> _FakeCompleted:
        return _FakeCompleted()

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) == 5


def test_count_tests_parses_summary_line(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Falls back to '=' summary line at end of output."""

    class _FakeCompleted:
        stdout = "===== 42 passed in 1.0s =====\n"
        stderr = ""
        returncode = 0

    def fake_run(*a: object, **kw: object) -> _FakeCompleted:
        return _FakeCompleted()

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) == 42


def test_count_tests_parses_n_tests_found(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """'N tests found' is also accepted."""

    class _FakeCompleted:
        stdout = "10 tests found\n"
        stderr = ""
        returncode = 0

    def fake_run(*a: object, **kw: object) -> _FakeCompleted:
        return _FakeCompleted()

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) == 10


def test_count_tests_no_match_returns_none(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeCompleted:
        stdout = "no number here\n"
        stderr = ""
        returncode = 0

    def fake_run(*a: object, **kw: object) -> _FakeCompleted:
        return _FakeCompleted()

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) is None


def test_count_tests_subprocess_error_returns_none(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(*a: object, **kw: object) -> object:
        raise subprocess.SubprocessError("pytest crashed")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) is None


def test_count_tests_filenotfound_returns_none(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(*a: object, **kw: object) -> object:
        raise FileNotFoundError("python not found")

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert _count_tests(tmp_path) is None


# ---------------------------------------------------------------------------
# _verify_test_count
# ---------------------------------------------------------------------------


def test_verify_test_count_matches(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeCompleted:
        stdout = "100 tests collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())
    claim = InstructionClaim(kind="test_count", value="100")
    r = _verify_test_count(claim, tmp_path)
    assert r.passed is True


def test_verify_test_count_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeCompleted:
        stdout = "42 tests collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())
    claim = InstructionClaim(kind="test_count", value="100")
    r = _verify_test_count(claim, tmp_path)
    assert r.passed is False
    assert "42" in r.message


def test_verify_test_count_unparseable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeCompleted:
        stdout = "no tests here\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())
    claim = InstructionClaim(kind="test_count", value="100")
    r = _verify_test_count(claim, tmp_path)
    assert r.passed is False
    assert "could not be parsed" in r.message


# ---------------------------------------------------------------------------
# check_release_audit — full integration
# ---------------------------------------------------------------------------


def _make_minimal_project(tmp_path: Path) -> dict[str, Path]:
    """Build a project tree that passes all audits.

    The source file lives directly under ``tmp_path`` (not a subdir) so
    that ``project_root / "mymod.py"`` resolves correctly for the
    ``package_path`` claim verification.
    """
    (tmp_path / "mymod.py").write_text(
        "class MyClass:\n    def new_method(self):\n        pass\n"
    )
    src = tmp_path

    (tmp_path / "CHANGELOG.md").write_text(
        "## v1.0.0\n### Added\n- `mymod.MyClass.new_method`\n"
    )
    (tmp_path / "AGENTS.md").write_text(
        "## Header\n"
        "Current Status: v1.0.0\n"
        "95% line coverage\n"
        "1 test total\n"
        "## Package Structure\n- `mymod.py`\n"
    )
    (tmp_path / "pyproject.toml").write_text('version = "1.0.0"\n')
    ratchet = tmp_path / "ratchet.json"
    _write_fresh_ratchet(ratchet, 90.0)
    return {
        "project_root": tmp_path,
        "changelog": tmp_path / "CHANGELOG.md",
        "agents_md": tmp_path / "AGENTS.md",
        "pyproject": tmp_path / "pyproject.toml",
        "ratchet": ratchet,
        "source_root": src,
        "test_root": tmp_path,
    }


def test_check_release_audit_all_pass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A valid project → all claims pass → report.passed is True."""

    class _FakeCompleted:
        stdout = "1 test collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())

    paths = _make_minimal_project(tmp_path)
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is True
    assert all(r.passed for r in report.results)


def test_check_release_audit_missing_changelog(tmp_path: Path) -> None:
    """If required file is missing, report fails immediately."""
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].unlink()
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("not found" in r.message for r in report.results)


def test_check_release_audit_missing_agents_md(tmp_path: Path) -> None:
    paths = _make_minimal_project(tmp_path)
    paths["agents_md"].unlink()
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False


def test_check_release_audit_added_symbol_missing(tmp_path: Path) -> None:
    """Added claim with no matching symbol in source → fail."""
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].write_text(
        "## v1.0.0\n### Added\n- `mymod.NotThere.new_method`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("mymod.NotThere" in r.message for r in report.results)


def test_check_release_audit_removed_symbol_still_present(tmp_path: Path) -> None:
    """Removed claim but symbol still in source → fail."""
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].write_text(
        "## v1.0.0\n### Removed\n- `mymod.MyClass.new_method`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("still exists" in r.message for r in report.results)


def test_check_release_audit_historical_added_symbol_missing_does_not_fail(
    tmp_path: Path,
) -> None:
    """A bogus claim in a HISTORICAL section must not fail the publish.

    The end-to-end shape of the mcp-common blocker: 0.34.0 claims
    ``ProviderConfig.default_headers`` and the symbol has since moved to
    oneiric, so it is no longer in this repo's source. The claim was
    true when it was written; the gate verifies the release being
    published, not the history.
    """
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].write_text(
        "## [0.36.0] - 2026-11-13\n"
        "### Added\n- health: Let a server contribute its own readiness state\n"
        "\n"
        "## [0.34.0] - 2026-10-29\n"
        "### Added\n- `mymod.NotThere.moved_to_another_repo`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert not any("moved_to_another_repo" in r.message for r in report.results), [
        r.message for r in report.results
    ]


def test_count_tests_does_not_collect_coverage(tmp_path: Path) -> None:
    """The test COUNT must not run with coverage on.

    pytest-cov writes the reports named in the repo's ``addopts``, and
    a collect-only run executes no tests -- so without ``--no-cov`` the
    run rewrites ``coverage.json`` with an empty measurement. The
    ratchet records that file's mtime as the provenance of its floor,
    so the audit would invalidate the ratchet it had just validated and
    the next publish would fail on a "stale" ratchet that nothing had
    actually changed.
    """
    recorded: list[list[str]] = []

    class _Result:
        stdout = "42 tests collected\n"
        stderr = ""

    def _fake_run(args, **kwargs):
        recorded.append(list(args))
        return _Result()

    with patch("crackerjack.checks.release_audit.subprocess.run", _fake_run):
        assert _count_tests(tmp_path) == 42

    assert recorded, "the test count did not run pytest"
    assert "--no-cov" in recorded[0], (
        f"the test-count run collects coverage: {recorded[0]}"
    )


def test_check_release_audit_version_mismatch(tmp_path: Path) -> None:
    paths = _make_minimal_project(tmp_path)
    paths["agents_md"].write_text(
        "Current Status: v9.9.9\n95% line coverage\n5 tests total\n## Package Structure\n- `mymod.py`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("version" in r.message and "9.9.9" in r.message for r in report.results)


def test_check_release_audit_coverage_below_baseline(tmp_path: Path) -> None:
    paths = _make_minimal_project(tmp_path)
    paths["agents_md"].write_text(
        "Current Status: v1.0.0\n50% line coverage\n5 tests total\n## Package Structure\n- `mymod.py`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("coverage" in r.message.lower() for r in report.results)


def test_check_release_audit_test_count_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paths = _make_minimal_project(tmp_path)

    class _FakeCompleted:
        stdout = "100 tests collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())

    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("100" in r.message and "tests" in r.message for r in report.results)


def test_check_release_audit_path_missing(tmp_path: Path) -> None:
    paths = _make_minimal_project(tmp_path)
    paths["agents_md"].write_text(
        "Current Status: v1.0.0\n95% line coverage\n5 tests total\n"
        "## Package Structure\n- `does_not_exist.py`\n"
    )
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is False
    assert any("does_not_exist" in r.message for r in report.results)


def test_check_release_audit_no_ratchet_skips_coverage_check(tmp_path: Path) -> None:
    """When ratchet_path is None or missing, coverage claim is skipped."""
    paths = _make_minimal_project(tmp_path)
    paths["ratchet"].unlink()
    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=None,
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    # Coverage claim should be skipped (pass with 'skipped' message).
    skipped = [
        r
        for r in report.results
        if r.source == "agents_md" and r.claim and r.claim.kind == "coverage"
    ]
    assert skipped
    assert all(r.passed for r in skipped)
    assert any("skipped" in r.message for r in skipped)


def test_check_release_audit_empty_inputs_pass(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Empty CHANGELOG + AGENTS.md → no claims → passes."""
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].write_text("")
    paths["agents_md"].write_text("")

    class _FakeCompleted:
        stdout = "0 tests collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())

    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is True


def test_check_release_audit_malformed_changelog_no_crash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CHANGELOG without '### Added'/'### Removed' headers → no claims."""
    paths = _make_minimal_project(tmp_path)
    paths["changelog"].write_text("## v1.0.0\nNo structured sections.\n")

    class _FakeCompleted:
        stdout = "1 test collected\n"
        stderr = ""
        returncode = 0

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeCompleted())

    report = check_release_audit(
        project_root=paths["project_root"],
        changelog_path=paths["changelog"],
        agents_md_path=paths["agents_md"],
        pyproject_path=paths["pyproject"],
        ratchet_path=paths["ratchet"],
        source_root=paths["source_root"],
        test_root=paths["test_root"],
    )
    assert report.passed is True


# ---------------------------------------------------------------------------
# __main__ CLI block (lines 427-448)
# ---------------------------------------------------------------------------


def test_main_block_pass_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running the module as a script with a valid project exits 0.

    ``--test-root`` points at an isolated dir containing one trivial test
    file, so the real ``pytest --collect-only`` subprocess returns a
    deterministic count.
    """
    paths = _make_minimal_project(tmp_path)

    # Isolate test_root so pytest --collect-only only sees our trivial test.
    isolated_tests = tmp_path / "isolated_tests"
    isolated_tests.mkdir()
    (isolated_tests / "conftest.py").write_text("")
    (isolated_tests / "test_one.py").write_text("def test_x():\n    pass\n")

    import sys as _sys

    rc = subprocess.call(
        [
            _sys.executable,
            "-m",
            "crackerjack.checks.release_audit",
            "--project-root",
            str(paths["project_root"]),
            "--changelog",
            str(paths["changelog"]),
            "--agents-md",
            str(paths["agents_md"]),
            "--pyproject",
            str(paths["pyproject"]),
            "--ratchet",
            str(paths["ratchet"]),
            "--source-root",
            str(paths["source_root"]),
            "--test-root",
            str(isolated_tests),
        ],
        cwd=str(tmp_path),
    )
    assert rc == 0


def test_main_block_fail_project(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Running the module as a script with a broken project exits 1."""
    paths = _make_minimal_project(tmp_path)
    paths["agents_md"].write_text(
        "Current Status: v9.9.9\n95% line coverage\n5 tests total\n"
        "## Package Structure\n- `does_not_exist.py`\n"
    )

    isolated_tests = tmp_path / "isolated_tests"
    isolated_tests.mkdir()
    (isolated_tests / "conftest.py").write_text("")
    (isolated_tests / "test_one.py").write_text("def test_x():\n    pass\n")

    import sys as _sys

    rc = subprocess.call(
        [
            _sys.executable,
            "-m",
            "crackerjack.checks.release_audit",
            "--project-root",
            str(paths["project_root"]),
            "--changelog",
            str(paths["changelog"]),
            "--agents-md",
            str(paths["agents_md"]),
            "--pyproject",
            str(paths["pyproject"]),
            "--ratchet",
            str(paths["ratchet"]),
            "--source-root",
            str(paths["source_root"]),
            "--test-root",
            str(isolated_tests),
        ],
        cwd=str(tmp_path),
    )
    assert rc == 1


# ---------------------------------------------------------------------------
# Ratchet defect reporting
# ---------------------------------------------------------------------------


def test_verify_coverage_stale_ratchet_says_stale(tmp_path: Path) -> None:
    """A stale ratchet is reported as stale, not as an unreadable file.

    The ratchet is present and perfectly readable — it was rejected
    because its metadata no longer describes the measured coverage.
    Reporting that as "could not be read" sends the operator looking
    for a file that is right there.
    """
    p = tmp_path / "ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": 89.5,
                "generated_at": "2020-01-01T00:00:00",
            }
        )
    )
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, p)
    assert r.passed is False
    assert "stale" in r.message
    assert "could not be read" not in r.message


def test_verify_coverage_missing_ratchet_says_not_found(tmp_path: Path) -> None:
    """A missing ratchet still reports that it could not be read."""
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, tmp_path / "missing.json")
    assert r.passed is False
    assert "could not be read" in r.message


def test_verify_coverage_malformed_ratchet_says_malformed(tmp_path: Path) -> None:
    """A ratchet that is not JSON reports as malformed, not as missing."""
    p = tmp_path / "ratchet.json"
    p.write_text("{not json")
    claim = InstructionClaim(kind="coverage", value="92")
    r = _verify_coverage(claim, p)
    assert r.passed is False
    assert "malformed" in r.message


def test_read_ratchet_floor_non_numeric_current_minimum_returns_none(
    tmp_path: Path,
) -> None:
    """A non-numeric floor must not raise — it reads as unusable."""
    import datetime

    p = tmp_path / "ratchet.json"
    p.write_text(
        json.dumps(
            {
                "current_minimum": "not-a-number",
                "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
            }
        )
    )
    assert _read_ratchet_floor(p) is None
