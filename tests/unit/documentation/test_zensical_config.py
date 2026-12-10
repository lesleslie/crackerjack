"""Tests for the shared zensical config discovery."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.unit
class TestZensicalConfigDiscovery:
    def test_finds_each_config_name(self, tmp_path: Path) -> None:
        """Every name zensical accepts is found."""
        from crackerjack.documentation.zensical_config import find_zensical_config

        for name in ("zensical.toml", "mkdocs.yml", "mkdocs.yaml"):
            target = tmp_path / name
            target.write_text("[project]\n")
            assert find_zensical_config(tmp_path) == target
            target.unlink()

    def test_a_directory_named_like_a_config_does_not_count(
        self, tmp_path: Path
    ) -> None:
        """Only a regular file counts as a config.

        zensical's own discovery uses ``os.path.exists()`` and would
        match a directory as well. crackerjack is deliberately stricter:
        a directory named like a config is not a usable config, and
        treating it as one would send the operator to a build that cannot
        work.
        """
        from crackerjack.documentation.zensical_config import (
            find_zensical_config,
            has_zensical_config,
        )

        (tmp_path / "mkdocs.yml").mkdir()

        assert find_zensical_config(tmp_path) is None
        assert has_zensical_config(tmp_path) is False

    def test_prefers_zensical_toml_over_the_others(self, tmp_path: Path) -> None:
        """The order matches zensical's own discovery order."""
        from crackerjack.documentation.zensical_config import find_zensical_config

        for name in ("zensical.toml", "mkdocs.yml", "mkdocs.yaml"):
            (tmp_path / name).write_text("[project]\n")

        assert find_zensical_config(tmp_path) == tmp_path / "zensical.toml"

    def test_no_config_in_an_empty_directory(self, tmp_path: Path) -> None:
        """An empty directory has no config."""
        from crackerjack.documentation.zensical_config import has_zensical_config

        assert has_zensical_config(tmp_path) is False
