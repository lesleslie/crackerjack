"""Version-aware binary resolution.

``shutil.which`` returns only the FIRST match on PATH, so an outdated
binary in an unrelated project's venv shadows a usable one installed
elsewhere. ``preferred_binary_command_with_min_version`` walks every
candidate and picks the first whose reported version satisfies the floor.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from crackerjack.config import tool_commands


class TestBetterleaksHookConfig:
    def test_uses_bundled_artifact_exclusions_without_trusting_target_config(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        for prefix in ("BETTERLEAKS", "GITLEAKS"):
            for suffix in ("", "_TOML"):
                monkeypatch.delenv(f"{prefix}_CONFIG{suffix}", raising=False)
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".betterleaks.toml").touch()

        command = tool_commands.get_tool_command("betterleaks", tmp_path)

        config = Path(command[command.index("--config") + 1])
        assert config.is_absolute() and config.parent != tmp_path
        assert "--unsafe-auto-load-config" not in command
        settings = tomllib.loads(config.read_text())
        assert settings["extend"] == {"useDefault": True}
        patterns = re.findall(r"`([^`]+)`", settings["prefilter"])
        for artifact in (
            ".crackerjack/uv/cache/example.py",
            ".git/objects/1e/653c86ee84654692df1617acabb1ce568ebfb1",
            "./.git/objects/1e/653c86ee84654692df1617acabb1ce568ebfb1",
            ".mypy_cache/3.14/cache.0.db",
            ".pytest_cache/v/cache/nodeids",
            ".ruff_cache/0.16.0/12345",
            ".idea/workspace.xml",
            "dist/sdist.tar.gz!package/main.py",
            "htmlcov/coverage.html",
            "docs/.backups/report.tar.gz",
            "tests/unit/__pycache__/test_sample.pyc",
        ):
            assert any(re.search(pattern, artifact) for pattern in patterns), artifact
        for source in ("ARCHITECTURE.md", "app/main.py", "tests/test_main.py"):
            assert not any(re.search(pattern, source) for pattern in patterns), source
        assert "--output" in command
        assert (
            command[command.index("--output") + 1] == ".cache/betterleaks-report.json"
        )
        assert "--report-format" not in command
        assert "--report-path" not in command
        assert "dir" not in command

    @pytest.mark.parametrize(
        "setting",
        (
            "BETTERLEAKS_CONFIG",
            "GITLEAKS_CONFIG",
            "BETTERLEAKS_CONFIG_TOML",
            "GITLEAKS_CONFIG_TOML",
        ),
    )
    def test_preserves_explicit_operator_config(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, setting: str
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv(setting, "operator-config")

        command = tool_commands.get_tool_command("betterleaks", tmp_path)

        assert "--config" not in command
        assert "--unsafe-auto-load-config" not in command


@pytest.mark.parametrize("tool", ("cohesion", "pymetrica"))
def test_default_metrics_hooks_are_runtime_dependencies(tool: str) -> None:
    from packaging.requirements import Requirement

    from crackerjack.config.hooks import COMPREHENSIVE_HOOKS

    hook = next(hook for hook in COMPREHENSIVE_HOOKS if hook.name == tool)
    assert hook.auto_run and not hook.disabled

    pyproject = Path(__file__).resolve().parents[3] / "pyproject.toml"
    dependencies = tomllib.loads(pyproject.read_text())["project"]["dependencies"]
    assert tool in {Requirement(dep).name for dep in dependencies}


class TestParseVersion:
    def test_extracts_dotted_version(self) -> None:
        assert tool_commands._parse_version("pyscn version 1.33.0") == (1, 33, 0)

    def test_extracts_two_component_version(self) -> None:
        assert tool_commands._parse_version("ruff 0.16.0") == (0, 16, 0)

    def test_returns_none_without_a_version(self) -> None:
        assert tool_commands._parse_version("no version here") is None


class TestVersionAtLeast:
    def test_newer_minor_satisfies_floor(self) -> None:
        assert tool_commands._version_at_least((1, 33, 0), (1, 30))

    def test_older_minor_does_not_satisfy_floor(self) -> None:
        assert not tool_commands._version_at_least((1, 5, 0), (1, 30))

    def test_equal_version_satisfies_floor(self) -> None:
        assert tool_commands._version_at_least((1, 30, 0), (1, 30))

    def test_shorter_reported_version_is_padded(self) -> None:
        assert tool_commands._version_at_least((1, 30), (1, 30, 0))

    def test_major_version_dominates(self) -> None:
        assert tool_commands._version_at_least((2, 0, 0), (1, 30))


class TestPreferredBinaryCommandWithMinVersion:
    def test_skips_candidate_below_the_floor(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        candidates = ["/venvs/old/bin/pyscn", "/usr/local/bin/pyscn"]
        versions = {
            "/venvs/old/bin/pyscn": (1, 5, 0),
            "/usr/local/bin/pyscn": (1, 33, 0),
        }
        monkeypatch.setattr(tool_commands, "_binary_candidates", lambda _t: candidates)
        monkeypatch.setattr(
            tool_commands, "_probe_tool_version", lambda binary: versions[binary]
        )

        cmd = tool_commands.preferred_binary_command_with_min_version(
            "pyscn", "1.30", "analyze", "."
        )

        assert cmd == ["/usr/local/bin/pyscn", "analyze", "."]

    def test_prefers_the_first_qualifying_candidate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        candidates = ["/a/bin/pyscn", "/b/bin/pyscn"]
        versions = {"/a/bin/pyscn": (1, 33, 0), "/b/bin/pyscn": (2, 0, 0)}
        monkeypatch.setattr(tool_commands, "_binary_candidates", lambda _t: candidates)
        monkeypatch.setattr(
            tool_commands, "_probe_tool_version", lambda binary: versions[binary]
        )

        cmd = tool_commands.preferred_binary_command_with_min_version(
            "pyscn", "1.30", "check"
        )

        assert cmd == ["/a/bin/pyscn", "check"]

    def test_raises_and_names_every_inspected_candidate(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        candidates = ["/venvs/old/bin/pyscn", "/opt/bin/pyscn"]
        versions = {"/venvs/old/bin/pyscn": (1, 5, 0), "/opt/bin/pyscn": (1, 2, 0)}
        monkeypatch.setattr(tool_commands, "_binary_candidates", lambda _t: candidates)
        monkeypatch.setattr(
            tool_commands, "_probe_tool_version", lambda binary: versions[binary]
        )

        with pytest.raises(RuntimeError) as excinfo:
            tool_commands.preferred_binary_command_with_min_version("pyscn", "1.30")

        message = str(excinfo.value)
        assert "pyscn >= 1.30 is required" in message
        assert "/venvs/old/bin/pyscn (version 1.5.0)" in message
        assert "/opt/bin/pyscn (version 1.2.0)" in message

    def test_rejects_an_unparseable_floor(self) -> None:
        with pytest.raises(ValueError, match="Invalid minimum version"):
            tool_commands.preferred_binary_command_with_min_version(
                "pyscn", "not-a-ver"
            )


class TestPyscnHookUsesVersionAwareResolution:
    @staticmethod
    def _pyscn_hook_command() -> list[str]:
        from crackerjack.config.tool_commands import get_tool_command

        try:
            return get_tool_command("pyscn")
        except RuntimeError as exc:
            pytest.skip(f"no pyscn >= 1.30 installed: {exc}")

    def test_pyscn_hook_resolves_to_an_absolute_path(self) -> None:
        cmd = self._pyscn_hook_command()

        assert cmd[0].endswith("pyscn"), f"expected a pyscn binary; got {cmd[0]!r}"
        assert cmd[0] != "pyscn", (
            "pyscn must resolve to an absolute path, not the bare name, so the "
            "version floor can be enforced"
        )

    def test_pyscn_hook_keeps_its_analysis_arguments(self) -> None:
        cmd = self._pyscn_hook_command()

        assert cmd[1:] == [
            "analyze",
            "--select",
            "complexity,deadcode",
            "--json",
            "--min-complexity",
            "5",
            "crackerjack",
        ]
