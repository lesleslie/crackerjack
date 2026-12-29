"""Oneiric runtime-facts push helper (Plan 16 Task 12).

Boot-pushes the FastMCP tool registry summary to Oneiric through
``mcp_common``'s :class:`CommonMCPClient`, presenting the per-component
bearer token that ``resolve_service_token("crackerjack")`` resolves.
Oneiric unavailability MUST NOT block Crackerjack boot — every code path
is wrapped in try/except.

Design rules:

* No direct oneiric imports. Crackerjack does NOT depend on oneiric at
  the package level; the push is a contract-only call against Oneiric's
  MCP surface on port 8681, made through the shared client.
* ``oneiric_report_runtime`` takes exactly five arguments — ``domain``,
  ``key``, ``provider``, ``runtime_facts``, ``caller_component`` — and is
  fail-closed on Oneiric's side, so the token is mandatory. The token is
  never logged, never placed in a URL, and never written to disk here.
* The boot path is fire-and-forget: a daemon thread runs the async
  helper so the main() event loop / blocking call proceeds
  immediately.
* All exceptions are caught and logged — the function NEVER raises
  to its caller.
"""

from __future__ import annotations

import asyncio
import logging
import re
import threading
from typing import TYPE_CHECKING

from mcp_common.auth.local_token import resolve_service_token
from mcp_common.clients import CommonMCPClient, tool_result_payload

if TYPE_CHECKING:
    from mcp_common.fastmcp import FastMCP


logger = logging.getLogger(__name__)


ONEIRIC_DEFAULT_URL = "http://127.0.0.1:8681/mcp"
ONEIRIC_DEFAULT_TOOL = "oneiric_report_runtime"
PUSH_TIMEOUT_SECONDS = 5.0
DAEMON_THREAD_NAME = "crackerjack-oneiric-runtime-push"

#: Canonical component id: ``component/crackerjack/crackerjack``.
COMPONENT = "crackerjack"

# A failure reason is rendered from an exception whose text we do not
# control (a transport error, a JSON-RPC error envelope), so anything
# token-shaped is stripped before it reaches a log line.
_TOKEN_PATTERN = re.compile(r"onr_[A-Za-z0-9_-]+")
_BEARER_PATTERN = re.compile(r"(?i)bearer\s+\S+")
_MAX_REASON_CHARS = 300


def _safe_reason(exc: BaseException) -> str:
    """Render ``exc`` as a log-safe reason that cannot carry a token."""
    text = f"{type(exc).__name__}: {exc}".strip()
    text = _TOKEN_PATTERN.sub("***", text)
    text = _BEARER_PATTERN.sub("Bearer ***", text)
    if len(text) > _MAX_REASON_CHARS:
        text = f"{text[:_MAX_REASON_CHARS]}..."
    return text


async def _push_async(
    app: FastMCP,
    url: str,
    tool_name: str,
) -> bool:
    """Async body: enumerate tools and report them to Oneiric.

    Returns True on success. Raises on every consumed error channel —
    missing or unsafe token, loopback guard, session-open failure,
    connection, timeout, HTTP 5xx, JSON-RPC error, or a rejected report
    — so the thread boundary can log ``status=fail``.
    """
    from crackerjack.core.runtime_facts import RuntimeFactsBuilder

    facts = RuntimeFactsBuilder(app).build_all()
    token = await asyncio.to_thread(resolve_service_token, COMPONENT)
    async with CommonMCPClient(
        url, timeout=PUSH_TIMEOUT_SECONDS, token=token
    ) as client:
        result = await client.call_tool(
            tool_name,
            {
                "domain": "component",
                "key": COMPONENT,
                "provider": COMPONENT,
                "runtime_facts": facts,
                "caller_component": COMPONENT,
            },
            timeout=PUSH_TIMEOUT_SECONDS,
        )
        ok, payload = tool_result_payload(result)
    if not ok:
        raise RuntimeError(f"oneiric rejected the report: {payload!r}")
    return True


def report_runtime_to_oneiric(
    app: FastMCP,
    *,
    url: str = ONEIRIC_DEFAULT_URL,
    tool_name: str = ONEIRIC_DEFAULT_TOOL,
) -> None:
    """Fire-and-forget push of the FastMCP tool registry to Oneiric.

    The entire body is wrapped in try/except — Oneiric unavailability
    MUST NOT block Crackerjack boot. Logs at WARNING level on failure.

    The async helper runs on a daemon thread so the synchronous
    main() boot path can return immediately. The thread terminates
    when the asyncio.run coroutine completes (success or failure).
    """
    thread = threading.Thread(
        target=_run_in_thread,
        args=(app, url, tool_name),
        name=DAEMON_THREAD_NAME,
        daemon=True,
    )
    thread.start()


def _run_in_thread(app: FastMCP, url: str, tool_name: str) -> None:
    """Thread entry point: run the async push and swallow all errors.

    Consumed channels: ``LocalTokenNotFoundError`` and
    ``LocalTokenFilePermissionError`` (no safe token), ``ValueError``
    (loopback guard), ``MCPError`` (JSON-RPC error envelope),
    ``MCPClientError`` (timeout, HTTP 5xx, connection) and session-open
    failures. Nothing escapes and no log line carries the token.
    """
    try:
        asyncio.run(_push_async(app, url=url, tool_name=tool_name))
        logger.info(
            "runtime-push component=crackerjack adapter=%s status=ok",
            tool_name,
        )
    except Exception as exc:
        logger.warning(
            "runtime-push component=crackerjack adapter=%s status=fail reason=%s",
            tool_name,
            _safe_reason(exc),
        )
