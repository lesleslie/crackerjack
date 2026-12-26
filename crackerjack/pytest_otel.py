"""Opt-in pytest plugin exporting one OpenTelemetry span per test.

The plugin is loaded through the ``pytest11`` entry point so every repo with
crackerjack available can pass ``--otel-test-spans``. It is a complete no-op
until that flag is passed: an unflagged run imports no OpenTelemetry module,
installs no tracer provider, and exports nothing.

When enabled, ``pytest_configure`` installs the process-global tracer provider
before test modules are imported (module-level tracers bind to the provider
they see at import time). Export is HTTP-only through ``SimpleSpanProcessor``:
no batch thread and no gRPC, so xdist's ``subprocess.Popen`` fork children
never inherit a live grpc/c-ares thread.
"""

from __future__ import annotations

import logging
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from collections.abc import Generator, Sequence

logger = logging.getLogger(__name__)

DEFAULT_ENDPOINT = "http://localhost:4318"
TRACES_PATH = "/v1/traces"
SERVICE_NAMESPACE = "bodai"
DEPLOYMENT_ENVIRONMENT = "test"
INSTRUMENTATION_SCOPE = "crackerjack.pytest_otel"
TEST_SPAN_NAME = "pytest.test"

_TRACES_ENDPOINT_ENV = "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"
_ENDPOINT_ENV = "OTEL_EXPORTER_OTLP_ENDPOINT"


@dataclass(slots=True)
class _TestSpanState:
    provider: Any
    tracer: Any
    endpoint: str
    service_name: str


_STATE_KEY: pytest.StashKey[_TestSpanState] = pytest.StashKey()
_REPORTS_KEY: pytest.StashKey[list[Any]] = pytest.StashKey()


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register the opt-in flags; neither changes behaviour unless enabled."""
    group = parser.getgroup("otel", "OpenTelemetry test spans")
    group.addoption(
        "--otel-test-spans",
        action="store_true",
        default=False,
        dest="otel_test_spans",
        help=(
            "Export one OpenTelemetry span per test over OTLP/HTTP (off by default)."
        ),
    )
    group.addoption(
        "--otel-test-spans-endpoint",
        action="store",
        default=None,
        dest="otel_test_spans_endpoint",
        metavar="URL",
        help=(
            "OTLP/HTTP endpoint for --otel-test-spans "
            f"(default: {DEFAULT_ENDPOINT}{TRACES_PATH})."
        ),
    )


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    """Install the HTTP-only tracer provider before collection, when enabled."""
    if not _enabled(config):
        return
    try:
        _install_provider(config)
    except Exception as exc:  # noqa: BLE001 - telemetry must not break the run
        logger.warning(
            "crackerjack pytest otel: disabling test span export: %s",
            exc,
        )


def pytest_unconfigure(config: pytest.Config) -> None:
    """Shut down the provider this plugin installed."""
    state = _get_state(config)
    if state is None:
        return
    stash = getattr(config, "stash", None)
    if stash is not None:
        try:
            del stash[_STATE_KEY]
        except KeyError:
            pass
    try:
        state.provider.shutdown()
    except Exception as exc:  # noqa: BLE001 - shutdown must not fail teardown
        logger.warning(
            "crackerjack pytest otel: provider shutdown failed: %s",
            exc,
        )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_protocol(item: Any, nextitem: Any) -> Any:
    """Wrap each test in one root span (one trace per test under xdist)."""
    state = _get_state(item.config)
    if state is None:
        return (yield)
    with _test_span(state, item):
        return (yield)


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: Any, call: Any) -> Any:
    """Collect setup/call/teardown reports for the active test span."""
    report = yield
    if _get_state(item.config) is not None:
        reports = _reports_for(item)
        if reports is not None:
            reports.append(report)
    return report


def _install_provider(config: Any) -> None:
    from opentelemetry import trace
    from opentelemetry.trace import ProxyTracerProvider

    existing = trace.get_tracer_provider()
    if not isinstance(existing, ProxyTracerProvider):
        logger.warning(
            "crackerjack pytest otel: a tracer provider is already installed "
            "(%s); deferring instead of replacing it",
            type(existing).__name__,
        )
        return

    endpoint = _resolve_endpoint(_endpoint_option(config))
    service_name = _service_name(config)
    provider = _build_provider(service_name=service_name, endpoint=endpoint)
    trace.set_tracer_provider(provider)
    tracer = provider.get_tracer(INSTRUMENTATION_SCOPE)
    config.stash[_STATE_KEY] = _TestSpanState(
        provider=provider,
        tracer=tracer,
        endpoint=endpoint,
        service_name=service_name,
    )


def _build_provider(*, service_name: str, endpoint: str) -> Any:
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor

    resource = Resource.create(
        {
            "service.name": service_name,
            "service.namespace": SERVICE_NAMESPACE,
            "deployment.environment": DEPLOYMENT_ENVIRONMENT,
        }
    )
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(SimpleSpanProcessor(_create_span_exporter(endpoint)))
    return provider


def _create_span_exporter(endpoint: str) -> Any:
    """Build the OTLP/HTTP exporter (never the gRPC one)."""
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
        OTLPSpanExporter,
    )

    return OTLPSpanExporter(endpoint=endpoint)


def _resolve_endpoint(cli_endpoint: str | None) -> str:
    candidates = (
        cli_endpoint,
        os.getenv(_TRACES_ENDPOINT_ENV),
        os.getenv(_ENDPOINT_ENV),
        DEFAULT_ENDPOINT,
    )
    for candidate in candidates:
        if candidate and candidate.strip():
            return _normalize_endpoint(candidate)
    return _normalize_endpoint(DEFAULT_ENDPOINT)


def _normalize_endpoint(endpoint: str) -> str:
    stripped = endpoint.strip().rstrip("/")
    if not stripped.lower().startswith(("http://", "https://")):
        raise ValueError(
            f"OTLP/HTTP endpoint must start with http:// or https://: {endpoint!r}"
        )
    if not stripped.endswith(TRACES_PATH):
        return f"{stripped}{TRACES_PATH}"
    return stripped


def _service_name(config: Any) -> str:
    rootpath = getattr(config, "rootpath", None)
    if rootpath is None:
        rootpath = Path.cwd()
    repo_name = Path(rootpath).name or "unknown"
    return f"{repo_name}-tests"


def _enabled(config: Any) -> bool:
    return bool(_getoption(config, "otel_test_spans", False))


def _endpoint_option(config: Any) -> str | None:
    value = _getoption(config, "otel_test_spans_endpoint", None)
    return value if isinstance(value, str) else None


def _getoption(config: Any, name: str, default: Any = None) -> Any:
    getoption = getattr(config, "getoption", None)
    if callable(getoption):
        try:
            return getoption(name, default)
        except AttributeError, ValueError:
            pass
    option = getattr(config, "option", None)
    return getattr(option, name, default)


def _get_state(config: Any) -> _TestSpanState | None:
    stash = getattr(config, "stash", None)
    if stash is None:
        return None
    try:
        state = stash[_STATE_KEY]
    except KeyError:
        return None
    return state if isinstance(state, _TestSpanState) else None


def _reports_for(item: Any) -> list[Any] | None:
    stash = getattr(item, "stash", None)
    if stash is None:
        return None
    try:
        reports = stash[_REPORTS_KEY]
    except KeyError:
        return None
    return reports if isinstance(reports, list) else None


@contextmanager
def _test_span(state: _TestSpanState, item: Any) -> Generator[None]:
    from opentelemetry.trace import Status, StatusCode

    started = time.perf_counter()
    reports: list[Any] = []
    stash = getattr(item, "stash", None)
    if stash is not None:
        stash[_REPORTS_KEY] = reports
    with state.tracer.start_as_current_span(TEST_SPAN_NAME) as span:
        span.set_attribute("test.nodeid", item.nodeid)
        try:
            yield
        finally:
            outcome = _classify_outcome(reports)
            duration_ms = (time.perf_counter() - started) * 1000.0
            span.set_attribute("test.outcome", outcome)
            span.set_attribute("test.duration_ms", duration_ms)
            if outcome == "failed":
                span.set_status(Status(StatusCode.ERROR, "test failed"))
            elif outcome == "passed":
                span.set_status(Status(StatusCode.OK))


def _classify_outcome(reports: Sequence[Any]) -> str:
    outcomes = [getattr(report, "outcome", None) for report in reports]
    if "failed" in outcomes:
        return "failed"
    if "skipped" in outcomes:
        return "skipped"
    if any(
        getattr(report, "when", None) == "call"
        and getattr(report, "outcome", None) == "passed"
        for report in reports
    ):
        return "passed"
    return "unknown"
