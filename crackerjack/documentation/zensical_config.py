"""Discovery of the zensical configuration for a repository.

zensical reads its configuration from the working directory, looking for
these three names in that order (zensical/main.py). Everything that
needs to know whether a repository is a docs repository asks here, so
the names and the predicate have one owner and one meaning.

The predicate here is deliberately stricter than zensical's own. zensical
matches with ``os.path.exists()``, which counts a directory as readily
as a file; a directory named ``mkdocs.yml`` is not a usable config, and
zensical would pick it up and then fail on it. This module requires a
regular file, so a repository holding a directory named like a config
is reported as having no config at all rather than a broken one.

This module is imported directly by its consumers rather than through
``crackerjack.documentation.__init__``, so that coverage measures it
like the other directly-imported modules in the package.
"""

from __future__ import annotations

from pathlib import Path

#: The config file names zensical discovers, in its own order.
ZENSICAL_CONFIG_NAMES = ("zensical.toml", "mkdocs.yml", "mkdocs.yaml")


def find_zensical_config(root: Path) -> Path | None:
    """Return the config zensical would pick up in *root*, if any.

    Only a regular file counts. zensical's own discovery uses
    ``os.path.exists()`` and would match a directory as well; requiring a
    file here is a deliberate tightening, because a directory named like
    a config is not a config.
    """
    for name in ZENSICAL_CONFIG_NAMES:
        candidate = root / name
        if candidate.is_file():
            return candidate
    return None


def has_zensical_config(root: Path) -> bool:
    """Whether *root* holds a config zensical would pick up."""
    return find_zensical_config(root) is not None
