"""Tests for the opt-in pytest OpenTelemetry plugin.

Covers the four Phase 2 contract points: inert by default, option parsing,
configure/export lifecycle with a fake exporter, and deferral to an existing
tracer provider.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

import pytest

from crackerjack import pytest_otel

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence


class _FakeConfig:
    def __init__(
        self,
        *,
        enabled: bool = False,
        endpoint: str | None = None,
        rootpath: Path | None = None,
    ) -> None:
        self.option = SimpleNamespace(
            otel_test_spans=enabled,
            otel_test_spans_endpoint=endpoint,
        )
        self.rootpath = rootpath or Path("/tmp/example-repo")
        self.stash = pytest.Stash()

    def getoption(self, name: str, default: Any = None) -> Any:
        attr = name.lstrip("-").replace("-", "_")
        return getattr(self.option, attr, default)


class _FakeOptionGroup:
    def __init__(self) -> None:
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    def addoption(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append((args, kwargs))


class _FakeParser:
    def __init__(self) -> None:
        self.groups: list[tuple[str, str | None, _FakeOptionGroup]] = []

    def getgroup(self, name: str, description: str | None = None) -> _FakeOptionGroup:
        group = _FakeOptionGroup()
        self.groups.append((name, description, group))
        return group


class _FakeExporter:
    def __init__(self, endpoint: str = "") -> None:
        self.endpoint = endpoint
        self.spans: list[Any] = []
        self.export_calls = 0
        self.shutdown_calls = 0

    def export(self, spans: Sequence[Any]) -> Any:
        from opentelemetry.sdk.trace.export import SpanExportResult

        self.export_calls += 1
        self.spans.extend(spans)
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        self.shutdown_calls += 1

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return True


@pytest.fixture(autouse=True)
def _clear_otel_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
        "OTEL_EXPORTER_OTLP_ENDPOINT",
        "OTEL_EXPORTER_OTLP_PROTOCOL",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def reset_tracer_provider() -> Iterator[None]:
    """Restore the write-once global provider and its Once() after a test."""
    from opentelemetry import trace
    from opentelemetry.util._once import Once

    original_provider = trace._TRACER_PROVIDER
    original_once = trace._TRACER_PROVIDER_SET_ONCE
    trace._TRACER_PROVIDER = None
    trace._TRACER_PROVIDER_SET_ONCE = Once()
    try:
        yield
    finally:
        trace._TRACER_PROVIDER = original_provider
        trace._TRACER_PROVIDER_SET_ONCE = original_once


def _report(when: str, outcome: str) -> SimpleNamespace:
    return SimpleNamespace(when=when, outcome=outcome)


def _item(config: _FakeConfig, nodeid: str) -> SimpleNamespace:
    return SimpleNamespace(nodeid=nodeid, config=config, stash=pytest.Stash())


def _drive_hooks(
    item: Any,
    reports: Sequence[Any],
    *,
    inner_result: Any = True,
) -> Any:
    """Drive the wrapper hooks the way pluggy does for one test."""
    protocol = pytest_otel.pytest_runtest_protocol(item, None)
    assert next(protocol) is None
    for report in reports:
        hook = pytest_otel.pytest_runtest_makereport(item, None)
        assert next(hook) is None
        with pytest.raises(StopIteration) as stopped:
            hook.send(report)
        assert stopped.value.value is report
    with pytest.raises(StopIteration) as stopped:
        protocol.send(inner_result)
    return stopped.value.value


def test_pyproject_declares_pytest11_entry_point() -> None:
    import tomllib

    root = Path(__file__).resolve().parents[2]
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    entry_points = pyproject["project"]["entry-points"]["pytest11"]
    assert entry_points["crackerjack-otel-test-spans"] == ("crackerjack.pytest_otel")


def test_addoption_registers_only_the_opt_in_http_flags() -> None:
    parser = _FakeParser()

    pytest_otel.pytest_addoption(parser)  # type: ignore[arg-type]

    assert len(parser.groups) == 1
    _, _, group = parser.groups[0]
    flags = [args[0] for args, _ in group.calls]
    assert flags == ["--otel-test-spans", "--otel-test-spans-endpoint"]
    kwargs_by_flag = {args[0]: kwargs for args, kwargs in group.calls}

    flag = kwargs_by_flag["--otel-test-spans"]
    assert flag["action"] == "store_true"
    assert flag["default"] is False
    assert flag["dest"] == "otel_test_spans"

    endpoint = kwargs_by_flag["--otel-test-spans-endpoint"]
    assert endpoint["action"] == "store"
    assert endpoint["default"] is None
    assert endpoint["dest"] == "otel_test_spans_endpoint"

    rendered = repr(group.calls).lower()
    assert "grpc" not in rendered
    assert "protocol" not in rendered


def test_resolve_endpoint_precedence_and_path(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert pytest_otel._resolve_endpoint(None) == "http://localhost:4318/v1/traces"
    assert (
        pytest_otel._resolve_endpoint("http://collector:4318")
        == "http://collector:4318/v1/traces"
    )
    assert (
        pytest_otel._resolve_endpoint("http://collector:4318/v1/traces/")
        == "http://collector:4318/v1/traces"
    )

    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://generic:4318")
    assert pytest_otel._resolve_endpoint(None) == "http://generic:4318/v1/traces"

    monkeypatch.setenv(
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
        "http://specific:4318/v1/traces",
    )
    assert pytest_otel._resolve_endpoint(None) == "http://specific:4318/v1/traces"
    assert (
        pytest_otel._resolve_endpoint("http://cli:4318") == "http://cli:4318/v1/traces"
    )
    with pytest.raises(ValueError, match="http"):
        pytest_otel._resolve_endpoint("grpc://collector:4317")


def test_plugin_is_inert_without_flag(
    monkeypatch: pytest.MonkeyPatch,
    reset_tracer_provider: None,
) -> None:
    from opentelemetry import trace

    called = False

    def fail_create(endpoint: str) -> Any:
        nonlocal called
        called = True
        raise AssertionError("exporter must not be created when disabled")

    monkeypatch.setattr(pytest_otel, "_create_span_exporter", fail_create)
    config = _FakeConfig(enabled=False, endpoint="http://collector:4318")
    before = trace.get_tracer_provider()

    pytest_otel.pytest_configure(config)  # type: ignore[arg-type]

    assert called is False
    assert trace.get_tracer_provider() is before
    assert pytest_otel._get_state(config) is None

    item = _item(config, "tests/test_demo.py::test_inert")
    assert (
        _drive_hooks(
            item,
            [_report("setup", "passed"), _report("call", "passed")],
        )
        is True
    )
    assert called is False
    assert pytest_otel._get_state(config) is None


def test_configure_export_lifecycle_with_fake_exporter(
    monkeypatch: pytest.MonkeyPatch,
    reset_tracer_provider: None,
    tmp_path: Path,
) -> None:
    from opentelemetry import trace
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.trace import StatusCode

    exporter = _FakeExporter()
    created_endpoints: list[str] = []

    def fake_create(endpoint: str) -> _FakeExporter:
        created_endpoints.append(endpoint)
        exporter.endpoint = endpoint
        return exporter

    monkeypatch.setattr(pytest_otel, "_create_span_exporter", fake_create)
    config = _FakeConfig(
        enabled=True,
        endpoint="http://collector:4318",
        rootpath=tmp_path / "demo-repo",
    )

    pytest_otel.pytest_configure(config)  # type: ignore[arg-type]

    state = pytest_otel._get_state(config)
    assert state is not None
    assert created_endpoints == ["http://collector:4318/v1/traces"]
    assert state.endpoint == "http://collector:4318/v1/traces"
    assert state.service_name == "demo-repo-tests"
    assert trace.get_tracer_provider() is state.provider
    attrs = state.provider.resource.attributes
    assert attrs["service.name"] == "demo-repo-tests"
    assert attrs["service.namespace"] == "bodai"
    assert attrs["deployment.environment"] == "test"
    processors = state.provider._active_span_processor._span_processors
    assert [type(processor) for processor in processors] == [SimpleSpanProcessor]

    passing = _item(config, "tests/test_demo.py::test_passes")
    failed = _item(config, "tests/test_demo.py::test_fails")
    _drive_hooks(
        passing,
        [
            _report("setup", "passed"),
            _report("call", "passed"),
            _report("teardown", "passed"),
        ],
    )
    _drive_hooks(
        failed,
        [
            _report("setup", "passed"),
            _report("call", "failed"),
            _report("teardown", "passed"),
        ],
    )

    assert exporter.export_calls == 2
    assert len(exporter.spans) == 2
    pass_span, fail_span = exporter.spans

    assert pass_span.name == pytest_otel.TEST_SPAN_NAME
    assert pass_span.instrumentation_scope.name == pytest_otel.INSTRUMENTATION_SCOPE
    assert pass_span.attributes["test.nodeid"] == passing.nodeid
    assert pass_span.attributes["test.outcome"] == "passed"
    assert pass_span.attributes["test.duration_ms"] >= 0.0
    assert pass_span.status.status_code == StatusCode.OK

    assert fail_span.attributes["test.nodeid"] == failed.nodeid
    assert fail_span.attributes["test.outcome"] == "failed"
    assert fail_span.attributes["test.duration_ms"] >= 0.0
    assert fail_span.status.status_code == StatusCode.ERROR

    pass_context = pass_span.get_span_context()
    fail_context = fail_span.get_span_context()
    assert pass_context.trace_id != fail_context.trace_id
    assert pass_span.parent is None
    assert fail_span.parent is None

    pytest_otel.pytest_unconfigure(config)  # type: ignore[arg-type]
    assert exporter.shutdown_calls == 1
    assert pytest_otel._get_state(config) is None

    pytest_otel.pytest_unconfigure(config)  # type: ignore[arg-type]
    assert exporter.shutdown_calls == 1


def test_configure_defers_to_existing_provider(
    monkeypatch: pytest.MonkeyPatch,
    reset_tracer_provider: None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider

    existing = TracerProvider()
    trace.set_tracer_provider(existing)

    def fail_create(endpoint: str) -> Any:
        raise AssertionError("must not create an exporter when deferring")

    monkeypatch.setattr(pytest_otel, "_create_span_exporter", fail_create)
    config = _FakeConfig(enabled=True, endpoint="http://collector:4318")

    with caplog.at_level("WARNING"):
        pytest_otel.pytest_configure(config)  # type: ignore[arg-type]

    assert trace.get_tracer_provider() is existing
    assert pytest_otel._get_state(config) is None
    assert "deferring" in caplog.text

    item = _item(config, "tests/test_demo.py::test_inert")
    assert (
        _drive_hooks(
            item,
            [_report("setup", "passed"), _report("call", "passed")],
        )
        is True
    )

    pytest_otel.pytest_unconfigure(config)  # type: ignore[arg-type]
    existing.shutdown()


def test_configure_survives_invalid_endpoint(
    monkeypatch: pytest.MonkeyPatch,
    reset_tracer_provider: None,
    caplog: pytest.LogCaptureFixture,
) -> None:
    from opentelemetry import trace

    config = _FakeConfig(enabled=True, endpoint="grpc://collector:4317")
    before = trace.get_tracer_provider()

    with caplog.at_level("WARNING"):
        pytest_otel.pytest_configure(config)  # type: ignore[arg-type]

    assert trace.get_tracer_provider() is before
    assert pytest_otel._get_state(config) is None
    assert "disabling test span export" in caplog.text


def test_span_exporter_is_http_only() -> None:
    exporter = pytest_otel._create_span_exporter("http://localhost:4318/v1/traces")
    try:
        assert type(exporter).__module__.startswith(
            "opentelemetry.exporter.otlp.proto.http"
        )
    finally:
        exporter.shutdown()


@pytest.mark.parametrize(
    ("reports", "expected"),
    [
        ([], "unknown"),
        ([_report("setup", "passed"), _report("call", "passed")], "passed"),
        (
            [
                _report("setup", "passed"),
                _report("call", "passed"),
                _report("teardown", "failed"),
            ],
            "failed",
        ),
        (
            [
                _report("setup", "passed"),
                _report("call", "skipped"),
                _report("teardown", "passed"),
            ],
            "skipped",
        ),
        ([_report("setup", "failed")], "failed"),
    ],
)
def test_classify_outcome(reports: Sequence[Any], expected: str) -> None:
    assert pytest_otel._classify_outcome(reports) == expected
