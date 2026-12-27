"""Unit tests for the CommonMCPClient runtime push (Plan 16 Task 12).

Covers the swap from the hand-rolled JSON-RPC ``tools/call`` POST to
``mcp_common``'s :class:`CommonMCPClient`:

* the push sends exactly the five ``oneiric_report_runtime`` arguments
  (no envelope) with a per-component token and a per-call timeout;
* ``report_runtime_to_oneiric`` keeps its signature, keeps the daemon
  thread, never lets an exception escape on any consumed error channel,
  and never logs the token;
* the envelope / JSON-RPC payload builders and the raw POST are gone.

No test in this module touches the network: the token resolver and the
client are replaced with fakes (or, for the loopback guard, the real
client constructor, which raises before any I/O).
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import logging
import threading
from typing import Any, Self

import pytest
from mcp.shared.exceptions import MCPError
from mcp_common.auth.exceptions import (
    LocalTokenFilePermissionError,
    LocalTokenNotFoundError,
)
from mcp_common.clients import (
    MCPClientConnectionError,
    MCPClientHTTPError,
    MCPClientTimeoutError,
)

from crackerjack.mcp import oneiric_runtime as mod

SENTINEL_TOKEN = "onr_sentinelid_SENTINEL-SECRET-VALUE"
NON_LOOPBACK_URL = "http://oneiric.invalid/mcp"


class _FakeTool:
    """Minimal stand-in for a FastMCP ``Tool``."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.description = f"{name} description"
        self.parameters = {"type": "object", "properties": {}}


class _FakeToolManager:
    def __init__(self, tools: dict[str, Any]) -> None:
        self._tools = tools


class _FakeApp:
    """Minimal stand-in for a ``FastMCP`` app with a sync tool registry."""

    def __init__(self) -> None:
        self._tool_manager = _FakeToolManager(
            {"crackerjack_run": _FakeTool("crackerjack_run")}
        )


def _make_app() -> Any:
    """Build the stand-in app, typed ``Any`` so it satisfies ``app: FastMCP``."""
    return _FakeApp()


class _FakeResult:
    """Minimal stand-in for a ``CallToolResult``."""

    def __init__(self, payload: dict[str, Any], *, is_error: bool = False) -> None:
        self.structured_content = payload
        self.content: list[Any] = []
        self.is_error = is_error


class _FakeClient:
    """Records how the push constructs and uses ``CommonMCPClient``."""

    def __init__(
        self,
        base_url: str,
        timeout: float = 30.0,
        token: str | None = None,
        *,
        open_error: BaseException | None = None,
        call_error: BaseException | None = None,
        result: Any | None = None,
    ) -> None:
        self.base_url = base_url
        self.timeout = timeout
        self.token = token
        self.calls: list[tuple[str, dict[str, Any], float | None]] = []
        self.entered = False
        self.exited = False
        self._open_error = open_error
        self._call_error = call_error
        self._result = result if result is not None else _FakeResult({"success": True})

    async def __aenter__(self) -> Self:
        if self._open_error is not None:
            raise self._open_error
        self.entered = True
        return self

    async def __aexit__(self, *_exc: object) -> bool:
        self.exited = True
        return False

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        timeout: float | None = 5.0,
    ) -> Any:
        self.calls.append((name, arguments, timeout))
        if self._call_error is not None:
            raise self._call_error
        return self._result


class _LogCollector(logging.Handler):
    """Collects the module logger's rendered messages."""

    def __init__(self) -> None:
        super().__init__(level=logging.DEBUG)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


@contextlib.contextmanager
def _collect_logs():
    collector = _LogCollector()
    previous_level = mod.logger.level
    mod.logger.addHandler(collector)
    mod.logger.setLevel(logging.DEBUG)
    try:
        yield collector
    finally:
        mod.logger.removeHandler(collector)
        mod.logger.setLevel(previous_level)


def _install_token(
    monkeypatch: pytest.MonkeyPatch, *, error: BaseException | None = None
) -> list[str]:
    """Patch the token resolver; return the list of components it was asked for."""
    seen: list[str] = []

    def _resolver(component: str) -> str:
        seen.append(component)
        if error is not None:
            raise error
        return SENTINEL_TOKEN

    monkeypatch.setattr(mod, "resolve_service_token", _resolver)
    return seen


def _install_client(
    monkeypatch: pytest.MonkeyPatch,
    *,
    open_error: BaseException | None = None,
    call_error: BaseException | None = None,
    result: Any | None = None,
) -> list[_FakeClient]:
    """Patch ``CommonMCPClient``; return the list of clients the push constructs."""
    created: list[_FakeClient] = []

    def _factory(
        base_url: str, timeout: float = 30.0, token: str | None = None
    ) -> _FakeClient:
        client = _FakeClient(
            base_url,
            timeout=timeout,
            token=token,
            open_error=open_error,
            call_error=call_error,
            result=result,
        )
        created.append(client)
        return client

    monkeypatch.setattr(mod, "CommonMCPClient", _factory)
    return created


def _run_thread_body(
    monkeypatch: pytest.MonkeyPatch,
    *,
    url: str = mod.ONEIRIC_DEFAULT_URL,
    token_error: BaseException | None = None,
    open_error: BaseException | None = None,
    call_error: BaseException | None = None,
    result: Any | None = None,
    real_client: bool = False,
) -> list[str]:
    """Run ``_run_in_thread`` once and return the log messages it emitted.

    ``_run_in_thread`` is the daemon thread's body, so "no exception
    escapes the wrapper" means this call returns ``None`` instead of
    raising. The real client is left in place only for the loopback
    guard, whose constructor raises before any I/O.
    """
    _install_token(monkeypatch, error=token_error)
    if not real_client:
        _install_client(
            monkeypatch,
            open_error=open_error,
            call_error=call_error,
            result=result,
        )
    with _collect_logs() as logs:
        assert (
            mod._run_in_thread(  # the daemon thread's body, under test
                _make_app(),
                url=url,
                tool_name=mod.ONEIRIC_DEFAULT_TOOL,
            )
            is None
        )
    return logs.messages


# (channel, how the failure is raised)
_CHANNELS: list[tuple[str, dict[str, Any]]] = [
    (
        "missing-token",
        {
            "token_error": LocalTokenNotFoundError(
                "no local token for component 'crackerjack'"
            )
        },
    ),
    (
        "token-permission",
        {"token_error": LocalTokenFilePermissionError("token file is group-readable")},
    ),
    (
        "loopback-guard",
        {"real_client": True, "url": NON_LOOPBACK_URL},
    ),
    (
        "session-open-connection",
        {
            "open_error": MCPClientConnectionError(
                "MCP connect to http://127.0.0.1:8681/mcp failed"
            )
        },
    ),
    (
        "session-open-runtime",
        {"open_error": RuntimeError("session open failed")},
    ),
    (
        "mcp-error",
        {"call_error": MCPError(-32000, "authentication required")},
    ),
    (
        "timeout",
        {
            "call_error": MCPClientTimeoutError(
                "MCP tool call 'oneiric_report_runtime' timed out after 5.0 seconds"
            )
        },
    ),
    (
        "http-5xx",
        {
            "call_error": MCPClientHTTPError(
                "MCP server returned HTTP 503", status_code=503
            )
        },
    ),
    (
        "connection",
        {
            "call_error": MCPClientConnectionError(
                "MCP tool call failed: transport error"
            )
        },
    ),
    (
        "token-echoing-error",
        {
            "call_error": MCPClientHTTPError(
                f"MCP server returned HTTP 500 for Authorization: Bearer {SENTINEL_TOKEN}",
                status_code=500,
            )
        },
    ),
    (
        "rejected-result",
        {
            "result": _FakeResult(
                {"success": False, "error": "authentication required"},
                is_error=True,
            )
        },
    ),
]


def test_push_async_calls_common_mcp_client_with_exact_arguments_and_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The push sends five arguments, a crackerjack token and a per-call timeout."""
    from crackerjack.core.runtime_facts import RuntimeFactsBuilder

    app = _make_app()
    expected_facts = RuntimeFactsBuilder(app).build_all()

    token_components = _install_token(monkeypatch)
    clients = _install_client(monkeypatch)

    asyncio.run(
        mod._push_async(  # the coroutine under test
            app,
            url=mod.ONEIRIC_DEFAULT_URL,
            tool_name=mod.ONEIRIC_DEFAULT_TOOL,
        )
    )

    assert token_components == ["crackerjack"]

    assert len(clients) == 1
    client = clients[0]
    assert client.base_url == mod.ONEIRIC_DEFAULT_URL
    assert client.timeout == mod.PUSH_TIMEOUT_SECONDS
    assert client.token == SENTINEL_TOKEN
    assert client.entered is True
    assert client.exited is True

    assert len(client.calls) == 1
    tool_name, arguments, call_timeout = client.calls[0]
    assert tool_name == mod.ONEIRIC_DEFAULT_TOOL
    assert call_timeout == mod.PUSH_TIMEOUT_SECONDS

    assert set(arguments) == {
        "domain",
        "key",
        "provider",
        "runtime_facts",
        "caller_component",
    }
    assert "envelope" not in arguments
    assert arguments["domain"] == "component"
    assert arguments["key"] == "crackerjack"
    assert arguments["provider"] == "crackerjack"
    assert arguments["caller_component"] == "crackerjack"
    assert arguments["runtime_facts"] == expected_facts


def test_report_runtime_to_oneiric_signature_and_thread_fail_soft(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Signature is unchanged and no consumed error channel escapes the wrapper."""
    signature = inspect.signature(mod.report_runtime_to_oneiric)
    assert list(signature.parameters) == ["app", "url", "tool_name"]
    assert signature.parameters["app"].kind is inspect.Parameter.POSITIONAL_OR_KEYWORD
    assert signature.parameters["url"].kind is inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["url"].default == mod.ONEIRIC_DEFAULT_URL
    assert signature.parameters["tool_name"].kind is inspect.Parameter.KEYWORD_ONLY
    assert signature.parameters["tool_name"].default == mod.ONEIRIC_DEFAULT_TOOL

    for channel, kwargs in _CHANNELS:
        with monkeypatch.context() as patcher:
            messages = _run_thread_body(patcher, **kwargs)

        assert any("status=fail" in message for message in messages), channel
        assert not any(SENTINEL_TOKEN in message for message in messages), channel


def test_report_runtime_to_oneiric_runs_the_push_on_a_daemon_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The sync wrapper returns immediately and the daemon thread logs ``status=ok``."""
    started: list[threading.Thread] = []
    real_thread = threading.Thread

    class _RecordingThread(real_thread):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            started.append(self)

    monkeypatch.setattr(mod.threading, "Thread", _RecordingThread)
    _install_token(monkeypatch)
    _install_client(monkeypatch)

    thread_errors: list[BaseException] = []
    previous_hook = threading.excepthook

    def _hook(args: Any) -> None:
        thread_errors.append(args.exc_value)

    threading.excepthook = _hook
    try:
        with _collect_logs() as logs:
            assert mod.report_runtime_to_oneiric(_make_app()) is None
            # ``asyncio.to_thread`` also builds a default-executor thread
            # (``asyncio_0``), so only the push thread is counted here.
            push_threads = [
                thread for thread in started if thread.name == mod.DAEMON_THREAD_NAME
            ]
            assert len(push_threads) == 1
            thread = push_threads[0]
            assert thread.daemon is True
            thread.join(timeout=10)
            assert thread.is_alive() is False
    finally:
        threading.excepthook = previous_hook

    assert thread_errors == []
    assert any("status=ok" in message for message in logs.messages)
    assert not any(SENTINEL_TOKEN in message for message in logs.messages)


def test_envelope_builders_removed() -> None:
    """The envelope / JSON-RPC payload builders and the raw POST are gone."""
    assert not hasattr(mod, "_build_envelope")
    assert not hasattr(mod, "_build_jsonrpc_payload")
    assert not hasattr(mod, "_post_to_oneiric")
