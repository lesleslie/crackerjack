"""``crackerjack run`` must forward the opt-in pytest OpenTelemetry flags.

Phase 2 of the pytest-OTel plan ships the ``pytest11`` plugin shell
(``crackerjack/pytest_otel.py``): it registers ``--otel-test-spans`` and
``--otel-test-spans-endpoint`` and is a complete no-op until the first one is
passed. This module pins the caller side -- ``crackerjack run`` can ask for
spans, and only when it asks. An unflagged run has to build exactly the pytest
command it built before, so no CI run emits spans unless the caller opts in
(plan §6.2, §9 decisions 4 and 5).
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import typer
from typer.testing import CliRunner

from crackerjack.__main__ import app
from crackerjack.cli.options import CLI_OPTIONS, Options, create_options
from crackerjack.managers.test_command_builder import TestCommandBuilder

runner = CliRunner()

SPANS_FLAG = "--otel-test-spans"
ENDPOINT_FLAG = "--otel-test-spans-endpoint"
ENDPOINT = "http://localhost:4318"


@pytest.fixture
def builder(tmp_path: Path) -> TestCommandBuilder:
    return TestCommandBuilder(pkg_path=tmp_path)


def _options(**overrides: Any) -> SimpleNamespace:
    base: dict[str, Any] = {
        "incremental_tests": True,
        "test_workers": 1,
        "benchmark": False,
        "verbose": False,
    }
    base.update(overrides)
    return SimpleNamespace(**base)


class TestOptionParsing:
    """The flags are registered on the ``run`` command, not merely declared.

    Typer rejects an unregistered flag before it reaches ``--help``, so an
    exit code of 0 is proof the flag exists on the command.
    """

    @pytest.mark.unit
    def test_run_accepts_the_otel_test_spans_flag(self) -> None:
        result = runner.invoke(app, ["run", SPANS_FLAG, "--help"])
        assert result.exit_code == 0, result.output

    @pytest.mark.unit
    def test_run_accepts_the_endpoint_flag(self) -> None:
        result = runner.invoke(app, ["run", ENDPOINT_FLAG, ENDPOINT, "--help"])
        assert result.exit_code == 0, result.output

    @pytest.mark.unit
    def test_run_help_lists_both_flags(self) -> None:
        # Rich truncates long option names at the runner's default width, so
        # the terminal is widened for this one.
        result = runner.invoke(app, ["run", "--help"], env={"COLUMNS": "200"})
        assert result.exit_code == 0, result.output
        assert SPANS_FLAG in result.output
        assert ENDPOINT_FLAG in result.output

    @pytest.mark.unit
    def test_the_options_are_declared_in_the_shared_table(self) -> None:
        for name in ("otel_test_spans", "otel_test_spans_endpoint"):
            assert name in CLI_OPTIONS
            assert isinstance(CLI_OPTIONS[name], typer.models.OptionInfo)

    @pytest.mark.unit
    def test_create_options_carries_the_values(self) -> None:
        options = create_options(
            commit=False,
            interactive=False,
            no_config_updates=False,
            verbose=False,
            debug=False,
            publish=None,
            bump=None,
            benchmark=False,
            test_workers=0,
            test_timeout=0,
            skip_hooks=False,
            fast=False,
            comp=False,
            otel_test_spans=True,
            otel_test_spans_endpoint=ENDPOINT,
        )

        assert options.otel_test_spans is True
        assert options.otel_test_spans_endpoint == ENDPOINT


class TestDefaultIsOff:
    """An unflagged run is byte-for-byte the run that existed before."""

    @pytest.mark.unit
    def test_the_options_model_defaults_are_off(self) -> None:
        options = Options()

        assert options.otel_test_spans is False
        assert options.otel_test_spans_endpoint is None

    @pytest.mark.unit
    def test_an_unflagged_run_carries_neither_flag(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        cmd = builder.build_command(_options())

        assert SPANS_FLAG not in cmd
        assert ENDPOINT_FLAG not in cmd

    @pytest.mark.unit
    def test_options_without_the_attributes_carry_neither_flag(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        """A caller that builds its own options object is unaffected.

        ``crackerjack.api`` builds an ad-hoc options class that never carries
        these attributes, so the builder has to read them defensively.
        """
        options = SimpleNamespace(
            incremental_tests=True,
            test_workers=1,
            benchmark=False,
            verbose=False,
        )

        cmd = builder.build_command(options)

        assert SPANS_FLAG not in cmd
        assert ENDPOINT_FLAG not in cmd

    @pytest.mark.unit
    def test_a_blank_endpoint_is_not_forwarded(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        cmd = builder.build_command(
            _options(otel_test_spans=True, otel_test_spans_endpoint="   ")
        )

        assert SPANS_FLAG in cmd
        assert ENDPOINT_FLAG not in cmd


class TestForwarding:
    """A requested flag reaches pytest; nothing else does."""

    @pytest.mark.unit
    def test_the_spans_flag_reaches_pytest(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        cmd = builder.build_command(_options(otel_test_spans=True))

        assert SPANS_FLAG in cmd

    @pytest.mark.unit
    def test_the_endpoint_reaches_pytest_as_a_pair(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        cmd = builder.build_command(
            _options(otel_test_spans=True, otel_test_spans_endpoint=ENDPOINT)
        )

        assert cmd[cmd.index(ENDPOINT_FLAG) + 1] == ENDPOINT

    @pytest.mark.unit
    def test_both_flags_reach_a_full_run(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        cmd = builder.build_command(
            _options(
                incremental_tests=False,
                otel_test_spans=True,
                otel_test_spans_endpoint=ENDPOINT,
            )
        )

        assert SPANS_FLAG in cmd
        assert cmd[cmd.index(ENDPOINT_FLAG) + 1] == ENDPOINT

    @pytest.mark.unit
    def test_the_endpoint_alone_does_not_enable_spans(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        """The plugin owns inertness: naming an endpoint is not opting in."""
        cmd = builder.build_command(_options(otel_test_spans_endpoint=ENDPOINT))

        assert SPANS_FLAG not in cmd
        assert cmd[cmd.index(ENDPOINT_FLAG) + 1] == ENDPOINT

    @pytest.mark.unit
    def test_the_test_path_stays_last(
        self,
        builder: TestCommandBuilder,
    ) -> None:
        (builder.pkg_path / "tests").mkdir()

        cmd = builder.build_command(
            _options(otel_test_spans=True, otel_test_spans_endpoint=ENDPOINT)
        )

        assert str(cmd[-1]) == str(builder.pkg_path / "tests")
