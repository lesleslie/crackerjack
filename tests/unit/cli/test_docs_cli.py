"""Tests for crackerjack docs CLI subcommand (Task 10) — RED first."""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import typer
from typer.testing import CliRunner


def _mentions(output: str, needle: str) -> bool:
    """Whether *needle* appears in *output*, ignoring how it is laid out.

    Rich wraps the CLI's output at the console width, and it folds a word
    longer than that width, so where a phrase or a path is split depends
    on the length of the machine's temporary directory. Comparing with
    the whitespace removed from both sides tests the content rather than
    the layout.
    """
    return "".join(needle.split()) in "".join(output.split())


@pytest.mark.unit
class TestDocsInitCreatesZensicalToml:
    def test_docs_init_creates_zensical_toml(self, tmp_path: Path) -> None:
        """docs init command creates zensical.toml at target repo root."""
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert (tmp_path / "zensical.toml").exists()


@pytest.mark.unit
class TestDocsBuildCallsZensicalBuild:
    def test_docs_build_calls_zensical_build(self, tmp_path: Path) -> None:
        """docs build command invokes zensical build subprocess."""
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        cmd = mock_run.call_args[0][0]
        assert cmd[0].endswith("zensical")
        assert cmd[1] == "build"
        # The config the pre-flight check approved is the config zensical
        # is told to use, so the two cannot disagree.
        assert cmd[2] == "-f"
        assert cmd[3].endswith("zensical.toml")

    def test_docs_build_reports_the_failure_detail(self, tmp_path: Path) -> None:
        """A failed zensical build exits 1 and shows the diagnostic tail.

        zensical reports a malformed markdown extension as a Python
        traceback whose exception sits on the last line. The operator needs
        that line, not the import frames above it.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")
        stderr = ("NOISE_FRAME\n" * 30) + (
            "RuntimeError: Python error: ModuleNotFoundError: "
            "No module named 'pymdownx_superfences'\n"
        )

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr=stderr, stdout="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert _mentions(result.output, "pymdownx_superfences")
        # Only the tail of the traceback is shown: the last 15 lines, which
        # is 14 noise frames plus the exception line.
        assert result.output.count("NOISE_FRAME") == 14

    def test_docs_build_without_config_exits_before_spawning(
        self, tmp_path: Path
    ) -> None:
        """A repo without zensical.toml exits 1 without running zensical."""
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert _mentions(result.output, "No zensical config")
        mock_run.assert_not_called()

    def test_docs_build_accepts_a_relative_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A relative --path still hands zensical a usable config path.

        The child runs with the target as its working directory, so the
        config path passed to zensical has to be absolute; a relative one
        is resolved against the child's directory and does not exist.
        """
        from crackerjack.cli.docs_cli import app

        target = tmp_path / "sub"
        target.mkdir()
        (target / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")
        monkeypatch.chdir(tmp_path)

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr="")
            result = runner.invoke(app, ["build", "--path", "sub"])

        assert result.exit_code == 0, result.output
        cmd = mock_run.call_args[0][0]
        assert Path(cmd[3]).is_absolute()

    def test_docs_build_accepts_a_mkdocs_config(self, tmp_path: Path) -> None:
        """A repo with mkdocs.yml is not blocked by the pre-flight check.

        zensical discovers zensical.toml, mkdocs.yml or mkdocs.yaml in the
        working directory, so the check must not be stricter than zensical's
        own discovery.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "mkdocs.yml").write_text("site_name: Test\n")

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        mock_run.assert_called_once()


@pytest.mark.unit
class TestDocsServeCallsZensicalServe:
    def test_docs_serve_calls_zensical_serve(self, tmp_path: Path) -> None:
        """docs serve command invokes zensical serve subprocess."""
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.Popen") as mock_popen:
            process = MagicMock()
            process.stdout = iter(["Serving on http://localhost:8000\n"])
            process.returncode = 0
            mock_popen.return_value = process
            result = runner.invoke(app, ["serve", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        cmd = mock_popen.call_args[0][0]
        assert cmd[0].endswith("zensical")
        assert cmd[1] == "serve"
        assert cmd[2] == "-f"
        assert cmd[3].endswith("zensical.toml")
        # The child's output is relayed through the sanitiser instead of
        # being handed to the terminal, so the operator still sees the URL
        # the server is listening on.
        assert _mentions(result.output, "Serving on http://localhost:8000")


@pytest.mark.unit
class TestDocsDeployIsNotOffered:
    def test_docs_deploy_is_not_a_command(self, tmp_path: Path) -> None:
        """zensical has no deploy subcommand, so the wrapper offers none.

        zensical's CLI is build/new/serve. A `deploy` wrapper could only ever
        fail, so it is removed rather than left broken on the surface.
        """
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["deploy", "--path", str(tmp_path)])

        assert result.exit_code != 0
        assert _mentions(result.output, "No such command")


@pytest.mark.unit
class TestZensicalBinaryResolution:
    def test_prefers_the_executable_next_to_the_interpreter(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The zensical installed beside sys.executable wins over PATH."""
        from crackerjack.cli import docs_cli

        fake_bin = tmp_path / "bin"
        fake_bin.mkdir()
        sibling = fake_bin / "zensical"
        sibling.write_text("#!/bin/sh\n")
        sibling.chmod(0o755)
        monkeypatch.setattr(
            docs_cli, "sys", SimpleNamespace(executable=str(fake_bin / "python"))
        )

        assert docs_cli._resolve_zensical_binary() == str(sibling)

    def test_ignores_a_sibling_that_is_not_executable(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A non-executable sibling is skipped, not handed to subprocess."""
        from crackerjack.cli import docs_cli

        fake_bin = tmp_path / "bin"
        fake_bin.mkdir()
        (fake_bin / "zensical").write_text("#!/bin/sh\n")
        monkeypatch.setattr(
            docs_cli, "sys", SimpleNamespace(executable=str(fake_bin / "python"))
        )

        assert docs_cli._resolve_zensical_binary() == "zensical"

    def test_falls_back_to_path_when_the_sibling_is_absent(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With no sibling binary, the bare name is used for PATH lookup."""
        from crackerjack.cli import docs_cli

        fake_bin = tmp_path / "bin"
        fake_bin.mkdir()
        monkeypatch.setattr(
            docs_cli, "sys", SimpleNamespace(executable=str(fake_bin / "python"))
        )

        assert docs_cli._resolve_zensical_binary() == "zensical"

    def test_exits_with_guidance_when_zensical_is_not_installed(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """With no zensical anywhere, the CLI exits 1 and says how to fix it."""
        from crackerjack.cli import docs_cli

        fake_bin = tmp_path / "bin"
        fake_bin.mkdir()
        monkeypatch.setattr(
            docs_cli, "sys", SimpleNamespace(executable=str(fake_bin / "python"))
        )
        monkeypatch.setenv("PATH", str(fake_bin))

        with pytest.raises(typer.Exit) as exc_info:
            docs_cli._resolve_zensical_binary()

        assert exc_info.value.exit_code == 1


@pytest.mark.unit
class TestDocsAiFixInvokesEnricher:
    def test_docs_ai_fix_invokes_enricher(self, tmp_path: Path) -> None:
        """docs ai-fix command creates DocstringEnricher and calls enrich()."""
        from crackerjack.cli.docs_cli import app

        src = tmp_path / "module.py"
        src.write_text("def foo(x: int) -> int:\n    return x\n")

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.DocstringEnricher") as MockEnricher:
            mock_instance = MagicMock()
            mock_instance.enrich = AsyncMock(
                return_value=MagicMock(enriched=1, skipped=0, report_only=[])
            )
            MockEnricher.return_value = mock_instance

            result = runner.invoke(app, ["ai-fix", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        MockEnricher.assert_called_once()
        mock_instance.enrich.assert_called()


@pytest.mark.unit
class TestDocsBuildSurvivesBracketedOutput:
    def test_bracketed_path_in_the_failure_does_not_crash(self, tmp_path: Path) -> None:
        """A bracketed path in zensical's output does not crash the CLI.

        Rich reads square brackets as markup, so an unescaped diagnostic
        containing "[/path]" raises MarkupError and the operator gets a
        Rich traceback instead of the failure that was being reported.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")
        stderr = "Error in [/Users/les/proj/docs/x.md]\n"

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr=stderr, stdout="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert not _mentions(result.output, "MarkupError")
        assert _mentions(result.output, "/Users/les/proj/docs/x.md")


@pytest.mark.unit
class TestDocsServePreFlight:
    def test_serve_without_config_exits_before_spawning(self, tmp_path: Path) -> None:
        """serve applies the same config pre-flight as build."""
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            result = runner.invoke(app, ["serve", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert _mentions(result.output, "No zensical config")
        mock_run.assert_not_called()


@pytest.mark.unit
class TestDocsInitScaffold:
    def test_docs_init_creates_a_buildable_scaffold(self, tmp_path: Path) -> None:
        """docs init creates zensical.toml plus the pages its nav points at.

        zensical's docs_dir defaults to "docs" and a missing one is fatal,
        so a scaffold without a docs directory cannot build.
        """
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert (tmp_path / "zensical.toml").exists()
        assert (tmp_path / "docs" / "index.md").exists()
        assert (tmp_path / "docs" / "api" / "index.md").exists()

    def test_docs_init_does_not_shadow_an_existing_mkdocs_config(
        self, tmp_path: Path
    ) -> None:
        """init leaves an existing mkdocs.yml alone.

        zensical prefers zensical.toml over mkdocs.yml, so writing one
        beside a working mkdocs.yml would silently take over the build.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "mkdocs.yml").write_text("site_name: Test\n")

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert not (tmp_path / "zensical.toml").exists()
        assert (tmp_path / "mkdocs.yml").exists()


@pytest.mark.unit
class TestDocsInitRejectsUntrustedInput:
    def test_poisoned_project_name_is_not_written_into_the_config(
        self, tmp_path: Path
    ) -> None:
        """A project name carrying a quote cannot break out of the TOML.

        The name comes from the repository's own pyproject.toml and is
        interpolated into the generated config, so it is validated rather
        than trusted.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "pyproject.toml").write_text(
            "[project]\nname = 'evil\" injected = true'\n"
        )

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        config = (tmp_path / "zensical.toml").read_text()
        assert "injected" not in config

    def test_poisoned_project_name_is_not_written_into_the_markdown(
        self, tmp_path: Path
    ) -> None:
        """The same untrusted name never reaches the scaffolded pages."""
        from crackerjack.cli.docs_cli import app

        (tmp_path / "pyproject.toml").write_text(
            "[project]\nname = '<script>alert(1)</script>'\n"
        )

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert "<script>" not in (tmp_path / "docs" / "index.md").read_text()

    def test_refuses_to_scaffold_when_safe_creation_is_unavailable(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The scaffold fails closed where symlinks cannot be refused.

        A platform without POSIX directory descriptors cannot create the
        files without a check-then-write gap, so init refuses rather than
        creating them unsafely.
        """
        from crackerjack.cli import docs_cli
        from crackerjack.cli.docs_cli import app

        monkeypatch.setattr(docs_cli, "_SUPPORTS_SAFE_CREATE", False)

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert not (tmp_path / "zensical.toml").exists()
        assert not (tmp_path / "docs").exists()

    def test_refuses_to_scaffold_through_a_symlinked_directory(
        self, tmp_path: Path
    ) -> None:
        """A symlinked docs/ directory is refused, not written into.

        The directory chain is opened without following symlinks, so a
        docs/ that points elsewhere cannot receive the scaffold.
        """
        from crackerjack.cli.docs_cli import app

        outside = tmp_path / "outside"
        outside.mkdir()
        (tmp_path / "docs").symlink_to(outside, target_is_directory=True)

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert list(outside.iterdir()) == []
        # No config is left behind, or a later `init` would refuse to run
        # and strand the repository.
        assert not (tmp_path / "zensical.toml").exists()

    def test_refuses_to_write_through_a_symlink(self, tmp_path: Path) -> None:
        """A symlink where a scaffold page belongs is refused, not followed.

        A repository can carry a symlink where a scaffold file is expected,
        and writing through it would land the content outside the repo.
        """
        from crackerjack.cli.docs_cli import app

        outside = tmp_path / "outside.md"
        outside.write_text("original\n")
        (tmp_path / "docs").mkdir()
        (tmp_path / "docs" / "index.md").symlink_to(outside)

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert outside.read_text() == "original\n"


@pytest.mark.unit
class TestZensicalOutputIsSanitised:
    def test_failure_detail_masks_credentials(self, tmp_path: Path) -> None:
        """A credential echoed in zensical's output is masked.

        zensical echoes repository source lines into its warnings, so a
        line carrying a token must not reach the terminal intact.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")
        stderr = "publish_token = pypi-AgEIcHlwaS5vcmcAAAA\n"  # betterleaks:allow

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr=stderr, stdout="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert not _mentions(result.output, "pypi-AgEIcHlwaS5vcmcAAAA")
        assert _mentions(result.output, "publish_token")

    def test_failure_detail_drops_terminal_escape_sequences(
        self, tmp_path: Path
    ) -> None:
        """An escape sequence in zensical's output never reaches the terminal.

        zensical echoes repository-controlled file names and source lines
        into its warnings, so its output is untrusted.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")
        stderr = "\x1b[31mred\x1b[0m\n"

        runner = CliRunner()
        with patch("crackerjack.cli.docs_cli.subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=1, stderr=stderr, stdout="")
            result = runner.invoke(app, ["build", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert not _mentions(result.output, "\x1b")
        assert _mentions(result.output, "red")


@pytest.mark.unit
class TestSecurityServiceIsResolvedBeforeTheChildStarts:
    def test_the_service_is_resolved_once_for_a_multi_line_stream(
        self, tmp_path: Path
    ) -> None:
        """The service is resolved once, not once per line.

        Resolving per line would work but would rebuild the masker for
        every line of a long build log, and resolving after the child
        started would leave an orphaned server if the resolution failed.
        """
        from crackerjack.cli.docs_cli import app
        from crackerjack.models.protocols import SecurityServiceProtocol

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")

        service = MagicMock(spec=SecurityServiceProtocol)
        service.mask_tokens.side_effect = lambda text: text

        runner = CliRunner()
        with patch(
            "crackerjack.cli.docs_cli._resolve_security_service", return_value=service
        ) as resolver:
            with patch("crackerjack.cli.docs_cli.subprocess.Popen") as mock_popen:
                process = MagicMock()
                process.stdout = iter(["one\n", "two\n", "three\n"])
                process.returncode = 0
                mock_popen.return_value = process
                result = runner.invoke(app, ["serve", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert resolver.call_count == 1
        assert service.mask_tokens.call_count == 3

    def test_a_failing_resolution_starts_no_child(self, tmp_path: Path) -> None:
        """A failure to resolve the service leaves no child running.

        A zensical serve that is already holding its port cannot be
        taken back by a later failure, so the resolution has to happen
        before the child starts.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").write_text("[project]\nsite_name = 'Test'\n")

        runner = CliRunner()
        with patch(
            "crackerjack.cli.docs_cli._resolve_security_service",
            side_effect=RuntimeError("no masker"),
        ):
            with patch("crackerjack.cli.docs_cli.subprocess.Popen") as mock_popen:
                result = runner.invoke(app, ["serve", "--path", str(tmp_path)])

        mock_popen.assert_not_called()
        assert result.exit_code != 0


@pytest.mark.unit
class TestScaffoldWriteFailures:
    def test_a_file_that_cannot_be_written_is_removed(self, tmp_path: Path) -> None:
        """A failed write leaves no file behind.

        An empty config would stop init from running again, because init
        refuses when a config already exists, stranding the repository.
        """
        from crackerjack.cli.docs_cli import _create_scaffold_file

        with patch("crackerjack.cli.docs_cli.os.fdopen", side_effect=OSError("boom")):
            with pytest.raises(OSError):
                _create_scaffold_file(
                    tmp_path, Path("zensical.toml"), "site_name = 'Test'\n"
                )

        assert not (tmp_path / "zensical.toml").exists()


@pytest.mark.unit
class TestScaffoldClosesTheDescriptorItCannotHandOver:
    def test_no_descriptor_is_left_open_when_the_write_fails(
        self, tmp_path: Path
    ) -> None:
        """A descriptor that cannot be handed over is closed.

        fdopen takes ownership only once it succeeds, so a failure here
        would leak the descriptor the open above created. The test
        records every descriptor the call opened and asserts that each
        one is closed afterwards, which is what deleting the close
        would break.
        """
        from crackerjack.cli.docs_cli import _create_scaffold_file

        real_open = os.open
        opened: list[int] = []

        # The wrapper takes the arguments as Any rather than object so
        # that no suppression is needed: this repo type-checks with ty,
        # which does not read mypy's spelling, and a mypy-syntax
        # directive in a real comment is rejected by its own hook.
        def recording_open(*args: Any, **kwargs: Any) -> int:
            descriptor = real_open(*args, **kwargs)
            opened.append(descriptor)
            return descriptor

        with patch("crackerjack.cli.docs_cli.os.open", side_effect=recording_open):
            with patch("crackerjack.cli.docs_cli.os.fdopen", side_effect=OSError("boom")):
                with pytest.raises(OSError):
                    _create_scaffold_file(
                        tmp_path, Path("zensical.toml"), "site_name = 'Test'\n"
                    )

        assert opened, "no descriptor was opened, so the test proves nothing"
        for descriptor in opened:
            with pytest.raises(OSError):
                os.fstat(descriptor)


@pytest.mark.unit
class TestSafeOutputServiceInjection:
    def test_an_injected_service_is_used(self) -> None:
        """The caller can supply the service, so a stream resolves it once."""
        from crackerjack.cli.docs_cli import _safe_output
        from crackerjack.models.protocols import SecurityServiceProtocol

        service = MagicMock(spec=SecurityServiceProtocol)
        service.mask_tokens.return_value = "hello"

        result = _safe_output("hello", service)

        service.mask_tokens.assert_called_once_with("hello")
        assert "hello" in result


@pytest.mark.unit
class TestDocsCheckConfigGate:
    def test_check_accepts_a_mkdocs_config(self, tmp_path: Path) -> None:
        """A repo with mkdocs.yml passes the config gate.

        zensical accepts mkdocs.yml, so telling such a repo to run init —
        which then refuses, because a config is already there — would be
        a loop with no way out of it.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "mkdocs.yml").write_text("site_name: Test\n")

        runner = CliRunner()
        result = runner.invoke(app, ["check", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert not _mentions(result.output, "No zensical config found")

    def test_check_without_config_points_at_init(self, tmp_path: Path) -> None:
        """With no config at all, check says which command creates one."""
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["check", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert _mentions(result.output, "No zensical config found")
        assert _mentions(result.output, "crackerjack docs init")


@pytest.mark.unit
class TestDocsInitReportsEveryFile:
    def test_init_names_the_pages_it_created(self, tmp_path: Path) -> None:
        """init reports the scaffold pages, not only the config.

        init writes three files; naming one of them left the other two
        invisible to the operator.
        """
        from crackerjack.cli.docs_cli import app

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert _mentions(result.output, "zensical.toml")
        assert _mentions(result.output, "docs/index.md")
        assert _mentions(result.output, "docs/api/index.md")

    def test_init_does_not_claim_a_page_it_left_alone(self, tmp_path: Path) -> None:
        """init reports only the files it actually created.

        A page that already existed is deliberately left untouched, so
        claiming it was created would misreport what happened.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "docs").mkdir()
        (tmp_path / "docs" / "index.md").write_text("# existing\n")

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert (tmp_path / "docs" / "index.md").read_text() == "# existing\n"
        assert not _mentions(result.output, "docs/index.md")
        assert _mentions(result.output, "docs/api/index.md")

    def test_init_reports_nothing_when_every_file_was_left_alone(
        self, tmp_path: Path
    ) -> None:
        """The "already in place" report is reachable and honest.

        The config normally cannot be present when init reaches the
        scaffold, because init returns early when a regular file of that
        name is there, but it can appear between the check and the write.
        The report must not claim to have created a file it did not.
        """
        from crackerjack.cli import docs_cli
        from crackerjack.cli.docs_cli import app

        with patch.object(docs_cli, "_create_scaffold_file", return_value=False):
            runner = CliRunner()
            result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert _mentions(result.output, "Documentation scaffold already in place.")
        assert not _mentions(result.output, "Created")

    def test_init_refuses_a_config_name_taken_by_a_directory(
        self, tmp_path: Path
    ) -> None:
        """A name that is present but is not a file is reported, not ignored.

        Scaffolding around it would leave a repository that `docs build`
        refuses and that `docs init` keeps reporting as fine, so the
        operator is told what is in the way before anything is written.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "zensical.toml").mkdir()

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 1
        assert _mentions(result.output, "not a regular file")
        assert not (tmp_path / "docs").exists()

    def test_init_replaces_an_unusable_project_name(self, tmp_path: Path) -> None:
        """A project name that cannot be written safely is replaced.

        The validator rejects a name carrying a quote, a backslash or
        whitespace, and the scaffold falls back to the directory name.
        """
        from crackerjack.cli.docs_cli import app

        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname = "not a valid name"\n'
        )

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(tmp_path)])

        assert result.exit_code == 0, result.output
        assert "not a valid name" not in (tmp_path / "zensical.toml").read_text()
        assert _mentions(result.output, "is not a usable site name")

    def test_init_falls_back_to_a_fixed_name(self, tmp_path: Path) -> None:
        """With no usable name at all, the scaffold uses a fixed one."""
        from crackerjack.cli.docs_cli import app

        target = tmp_path / "not valid"
        target.mkdir()
        (target / "pyproject.toml").write_text('[project]\nname = "also not valid"\n')

        runner = CliRunner()
        result = runner.invoke(app, ["init", "--path", str(target)])

        assert result.exit_code == 0, result.output
        assert 'site_name = "project"' in (target / "zensical.toml").read_text()
        assert _mentions(result.output, "is not a usable site name")


@pytest.mark.unit
class TestDocsValidateNewFlags:
    """Task 5: docs validate now uses --repo-root + --allow-nonstandard/--strict-frontmatter."""

    @pytest.fixture
    def runner(self) -> CliRunner:
        return CliRunner()

    @pytest.fixture
    def repo_with_passing_doc(self, tmp_path: Path) -> Path:
        """Create a temp repo with one valid doc."""
        (tmp_path / "docs" / "plans").mkdir(parents=True)
        (tmp_path / "docs" / "plans" / "ok.md").write_text(
            (
                "---\n"
                "status: draft\n"
                "role: canonical\n"
                "date: 2026-07-26\n"
                "last_reviewed: 2026-07-26\n"
                "topic: lifecycle\n"
                "---\n"
                "# Hi\n"
            ),
            encoding="utf-8",
        )
        return tmp_path

    def test_validate_repo_root_flag_accepted(
        self, runner: CliRunner, repo_with_passing_doc: Path
    ) -> None:
        """`docs validate --repo-root PATH` accepts the new flag."""
        from crackerjack.cli.docs_cli import app

        result = runner.invoke(
            app,
            ["validate", "--repo-root", str(repo_with_passing_doc), "--json"],
        )
        assert result.exit_code == 0, result.output

    def test_validate_auto_detects_repo_root(
        self,
        runner: CliRunner,
        repo_with_passing_doc: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Without --repo-root, the CLI walks up to find .git."""
        from crackerjack.cli.docs_cli import app

        (repo_with_passing_doc / ".git").mkdir()
        monkeypatch.chdir(repo_with_passing_doc)
        result = runner.invoke(app, ["validate", "--json"])
        assert result.exit_code == 0, result.output
        payload = json.loads(result.output)
        assert payload["success"] is True
        assert payload["files_scanned"] >= 1

    def test_validate_outside_git_repo_errors_when_no_repo_root(
        self, runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Without --repo-root and outside a git repo, the CLI errors out."""
        from crackerjack.cli.docs_cli import app

        monkeypatch.chdir(tmp_path)
        result = runner.invoke(app, ["validate"])
        # Should fail because not in a git repo (no .git above tmp_path).
        assert result.exit_code != 0

    def test_validate_repo_root_must_be_directory(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """A non-existent --repo-root errors out."""
        from crackerjack.cli.docs_cli import app

        result = runner.invoke(
            app,
            ["validate", "--repo-root", "/nonexistent/path/that/does/not/exist"],
        )
        assert result.exit_code != 0

    def test_validate_strict_frontmatter_exits_one_on_missing(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """--strict-frontmatter rejects missing-frontmatter files."""
        from crackerjack.cli.docs_cli import app

        plans = tmp_path / "docs" / "plans"
        plans.mkdir(parents=True)
        (plans / "legacy.md").write_text("# No frontmatter\n", encoding="utf-8")
        result = runner.invoke(
            app,
            [
                "validate",
                "--repo-root",
                str(tmp_path),
                "--strict-frontmatter",
                "--json",
            ],
        )
        assert result.exit_code == 1
        payload = json.loads(result.output)
        assert payload["success"] is False
        assert payload["error_count"] >= 1
        codes = {e["code"] for e in payload["errors"]}
        assert "MISSING_FRONTMATTER" in codes

    def test_validate_allow_nonstandard_passes_with_missing_frontmatter(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """Default --allow-nonstandard tolerates missing-frontmatter (the bug-fix)."""
        from crackerjack.cli.docs_cli import app

        plans = tmp_path / "docs" / "plans"
        plans.mkdir(parents=True)
        (plans / "legacy.md").write_text("# No frontmatter\n", encoding="utf-8")
        result = runner.invoke(
            app,
            ["validate", "--repo-root", str(tmp_path), "--json"],
        )
        assert result.exit_code == 0
        payload = json.loads(result.output)
        assert payload["success"] is True
        assert payload["files_scanned"] == 1

    def test_validate_strict_promotes_warnings_to_exit_one(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """`--strict` causes exit 1 when warnings are present."""
        from crackerjack.cli.docs_cli import app

        plans = tmp_path / "docs" / "plans"
        plans.mkdir(parents=True)
        (plans / "warny.md").write_text(
            (
                "---\n"
                "status: draft\n"
                "role: canonical\n"
                "date: 2026-07-26\n"
                "last_reviewed: 2026-07-26\n"
                "topic: lifecycle\n"
                "---\n"
                "# Hi\n"
            ),
            encoding="utf-8",
        )
        result = runner.invoke(
            app,
            ["validate", "--repo-root", str(tmp_path), "--strict", "--json"],
        )
        # If warnings were produced, exit 1; otherwise exit 0.
        payload = json.loads(result.output)
        if payload["warning_count"] > 0:
            assert result.exit_code == 1
        else:
            assert result.exit_code == 0

    def test_validate_json_output_schema(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """The --json output has stable, documented keys."""
        from crackerjack.cli.docs_cli import app

        result = runner.invoke(
            app, ["validate", "--repo-root", str(tmp_path), "--json"]
        )
        payload = json.loads(result.output)
        expected_keys = {
            "success",
            "files_scanned",
            "errors",
            "warnings",
            "duration_ms",
        }
        assert expected_keys.issubset(set(payload.keys()))
        assert isinstance(payload["errors"], list)
        assert isinstance(payload["warnings"], list)

    def test_validate_vocab_path_flag_accepted_in_help(self, runner: CliRunner) -> None:
        """`docs validate --help` advertises the new --vocab-path flag.

        Mirrors the script-entry `frontmatter.main([... --vocab-path ...])`
        flag added in commit 82bd70a1 — without this Typer Option, the user-
        facing CLI silently drops the flag (Typer's default ``no_args_is_help``
        + unknown-option behavior prints a usage error before the validator
        ever sees the call).
        """
        from crackerjack.cli.docs_cli import app

        result = runner.invoke(app, ["validate", "--help"])
        assert result.exit_code == 0, result.output
        assert _mentions(result.output, "--vocab-path")

    def test_validate_vocab_path_propagates_missing_file(
        self, runner: CliRunner, tmp_path: Path
    ) -> None:
        """`docs validate --vocab-path <bogus>` surfaces VocabFileNotFoundError
        via the wrapper's synthetic result and exits non-zero.

        Companion to ``tests/unit/test_validate_frontmatter.py::
        test_wrapper_surfaces_vocab_file_not_found_error`` — same
        contract, exercised at the Typer level so a regression in the
        CLI binding (e.g. dropping the keyword-arg forward) is caught
        before the user sees a "no such option" error from Typer.

        Uses substring assertions rather than ``json.loads(result.output)``
        because the existing docs-CLI tests show that the Rich Console
        wraps the JSON pretty-printer's lines (long tmp_path strings get
        embedded newlines inside JSON values) — substring matching is the
        same approach the operator takes on the terminal, so it stays
        robust against the existing wrap artifact.
        """
        from crackerjack.cli.docs_cli import app

        bogus = tmp_path / "does-not-exist-vocab.md"
        result = runner.invoke(
            app,
            [
                "validate",
                "--repo-root",
                str(tmp_path),
                "--vocab-path",
                str(bogus),
                "--strict",
                "--json",
            ],
        )
        # CLI exits non-zero on validator failure (success=False or strict)
        assert result.exit_code != 0, result.output
        # Rich's Console wraps long string values mid-token in JSON output;
        # normalize by stripping the embedded soft-wrap newlines so
        # substring matches behave the way the operator sees them.
        normalized = result.output.replace("\n", "")
        # And the rendered output names the exception class via the
        # wrapper's synthetic ``vocab_missing`` payload message.
        assert "VocabFileNotFoundError" in normalized, (
            f"expected 'VocabFileNotFoundError' in output; got {result.output!r}"
        )
        assert "vocab_missing" in normalized, (
            f"expected 'vocab_missing' issue code in output; got {result.output!r}"
        )
        # And the bogus path that the operator passed surfaces in output
        # so they can see what was tried.
        assert str(bogus) in normalized, (
            f"expected bogus vocab path in output; got {result.output!r}"
        )
