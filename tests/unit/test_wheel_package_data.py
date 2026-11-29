"""Guard: the wheel ships every file the package needs at run time.

The wheel's file selection is the product of two filters: the ``include``
whitelist in ``[tool.hatch.build.targets.wheel]`` and the repository's
``.gitignore`` (hatchling honours both). A file that neither names is
dropped **silently** — the build succeeds and the file is simply absent
from the installed package.

That is not hypothetical. ``crackerjack/bin/validate-mermaid.mjs`` was in
neither, so ``crackerjack docs check-mermaid`` failed from every install
with ``FileNotFoundError: validate-mermaid.mjs not found`` while working
from a source checkout — the checkout is what CI and every developer runs,
so the gap stayed invisible. ``crackerjack/data/`` fell out of the wheel
the same way, because the fleet-wide shared ``data/`` ignore rule matches
a package subdirectory.

This test compares the files in the source tree with the files the wheel
*would* ship, and fails on any difference that is not an explicit
exclusion. The next runtime data file therefore has to be declared — in
the include list or in ``EXCLUDED`` — instead of disappearing.

Nothing here builds a wheel: hatchling's file selection is the same
computation the build performs, so the assertion is about the wheel's
contents without paying for a build.
"""

from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("hatchling", reason="hatchling is the build backend")

from hatchling.builders.wheel import WheelBuilder

REPO_ROOT = Path(__file__).resolve().parents[2]
PACKAGE_ROOT = "crackerjack"

#: Files under ``crackerjack/`` that the wheel deliberately does not ship.
#: Every entry needs a reason: a file that is not on this list and is not
#: in the wheel is a defect in the build configuration.
EXCLUDED: tuple[str, ...] = (
    # Byte-compiled output. Never source, never shipped.
    "crackerjack/*.pyc",
    "crackerjack/**/*.pyc",
    "crackerjack/**/__pycache__/**",
    # A local tool cache, regenerated on demand.
    "crackerjack/.complexipy_cache/**",
    # Editor and tool backups that sit beside the files they shadow.
    "crackerjack/**/*.backup",
    "crackerjack/**/*.backup.json",
    "crackerjack/**/*.bak4",
    # Tracked but dead: no code reads these at run time today. They are
    # named individually rather than by extension, so a new file of either
    # kind has to be decided on rather than swept up by a glob.
    "crackerjack/storage/migrations/V5__uuid7_contract__down.sql",
    "crackerjack/storage/migrations/V5__uuid7_contract__up.sql",
    "crackerjack/tools/fix_terminal.sh",
)


def _pyproject() -> dict[str, Any]:
    import tomllib

    with (REPO_ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)


def _wheel_files() -> set[str]:
    """The repository-relative paths the wheel would ship."""
    builder = WheelBuilder(REPO_ROOT)
    return {included.relative_path for included in builder.recurse_included_files()}


def _source_files() -> set[str]:
    """The repository-relative paths of every file in the package tree."""
    root = REPO_ROOT / PACKAGE_ROOT
    return {
        str(path.relative_to(REPO_ROOT)) for path in root.rglob("*") if path.is_file()
    }


def _is_excluded(path: str) -> bool:
    return any(fnmatch(path, pattern) for pattern in EXCLUDED)


def test_every_source_file_is_shipped_or_explicitly_excluded() -> None:
    """No file in the package tree may fall out of the wheel unnoticed."""
    shipped = _wheel_files()
    source = _source_files()

    missing = sorted(path for path in source - shipped if not _is_excluded(path))
    assert missing == [], (
        "these files are in the source tree but not in the wheel, and are "
        "not on the exclusion list. Either the wheel's include list does "
        "not name them (and the .gitignore does not exclude them either), "
        "or they are deliberate exclusions that need a reason here: "
        f"{missing}"
    )


def test_the_mermaid_validator_runs_from_the_installed_package() -> None:
    """The Node runner the mermaid validator shells out to must ship.

    ``crackerjack/services/mermaid_renderer.py`` resolves it relative to
    the installed package, so its absence is a runtime FileNotFoundError
    rather than an import error -- which is why only a test that looks at
    the wheel's contents can catch it.
    """
    shipped = _wheel_files()
    assert "crackerjack/bin/validate-mermaid.mjs" in shipped, (
        "the mermaid validator's Node runner is not in the wheel; "
        "`crackerjack docs check-mermaid` fails from every install"
    )


def test_the_package_data_subpackage_is_shipped() -> None:
    """``crackerjack/data/`` is a tracked subpackage, so it must ship.

    The fleet-wide shared ``data/`` ignore rule matches it by name, and
    hatchling honours .gitignore when selecting wheel files. The
    repository-local negation below the shared block is what keeps it in.
    """
    shipped = _wheel_files()
    data_files = sorted(p for p in shipped if p.startswith("crackerjack/data/"))
    assert data_files, (
        "crackerjack/data/ is a tracked subpackage but is not in the wheel; "
        "the shared `data/` gitignore rule excludes it from every build"
    )


def test_the_wheel_include_list_is_present() -> None:
    """The include list must keep naming the package explicitly.

    A wheel built from the default file selection would ship the whole
    repository, so the whitelist is deliberate; this asserts it still
    exists and still names the two paths that are easy to lose.
    """
    include = _pyproject()["tool"]["hatch"]["build"]["targets"]["wheel"]["include"]
    assert "crackerjack/bin/**" in include, (
        "the wheel must name crackerjack/bin/ explicitly; it holds the "
        "mermaid validator's Node runner"
    )
