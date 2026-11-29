"""Guard: the crackerjack MCP server has a run path that runs.

Two defects made the MCP run path unusable, and both failed silently.

**1. The server context was never initialised.**
``MCPServerContext.initialize()`` is what creates the progress
directory, the state manager, the error cache and the rate limiter.
Nothing called it, so the progress directory was never created. Every
progress write then raised ``FileNotFoundError`` inside
``_update_progress`` -- which swallows the exception -- and
``crackerjack_execute`` handed back a job id that
``crackerjack_get_job_progress`` then reported as "not found". The
context was also left without a state manager, so
``crackerjack_session_management`` answered "State manager not
available", and without a rate limiter, so no request was ever rate
limited.

**2. ``crackerjack_run_stage`` ran nothing.** Its body was a literal
``return`` of a Phase 2 error string, reported with ``isError: false``,
so a caller that read only the envelope saw a successful call carrying
a failure payload.

These tests pin the fixes. They are written against the behaviour rather
than the implementation: the lifespan must create the progress
directory, a job id must be findable, and the registered tool must
return a job id instead of the stub.
"""

from __future__ import annotations

import asyncio
import json
import time
import typing as t
from pathlib import Path

import pytest
from fastmcp import FastMCP
from mcp.types import TextContent

from crackerjack.mcp.context import (
    MCPServerConfig,
    MCPServerContext,
    clear_context,
    set_context,
)
from crackerjack.mcp.server_core import _build_fastmcp_app, _server_lifespan
from crackerjack.mcp.tools import core_tools
from crackerjack.mcp.tools.progress_tools import (
    _handle_get_job_progress,
    _update_progress,
)

TERMINAL_STATUSES = frozenset({"completed", "failed"})


@pytest.fixture
def server_context(tmp_path: Path) -> t.Iterator[MCPServerContext]:
    """Install a context whose progress directory does not exist yet.

    The directory is created by ``initialize()``, so leaving it absent
    is what makes the regression observable.
    """
    context = MCPServerContext(
        MCPServerConfig(
            project_path=tmp_path,
            progress_dir=tmp_path / "progress",
            stdio_mode=False,
        ),
    )
    set_context(context)
    try:
        yield context
    finally:
        clear_context()


#: The stages the fake pipeline was asked to run, in order.
_STAGE_CALLS: list[str] = []


class _RecordingPipeline:
    """A stand-in for ``WorkflowPipeline`` that records the stage it ran."""

    def __init__(self, *, pkg_path: Path | None = None, **kwargs: t.Any) -> None:
        self.pkg_path = pkg_path

    async def run_fast_hooks_only(self, options: t.Any) -> bool:
        _STAGE_CALLS.append("fast")
        return True

    async def run_comprehensive_hooks_only(self, options: t.Any) -> bool:
        _STAGE_CALLS.append("comprehensive")
        return True

    def run_testing_phase(self, options: t.Any) -> bool:
        _STAGE_CALLS.append("tests")
        return True

    def run_cleaning_phase(self, options: t.Any) -> bool:
        _STAGE_CALLS.append("cleaning")
        return True


@pytest.fixture
def recording_pipeline(monkeypatch: pytest.MonkeyPatch) -> type[_RecordingPipeline]:
    _STAGE_CALLS.clear()
    monkeypatch.setattr(core_tools, "WorkflowPipeline", _RecordingPipeline)
    return _RecordingPipeline


async def _await_final_progress(job_id: str, timeout: float = 10.0) -> dict[str, t.Any]:
    """Wait for the background job to reach a terminal status.

    The stage runs in its own task, so the test observes it the way a
    client would: by polling the progress file.
    """
    deadline = time.monotonic() + timeout
    payload: dict[str, t.Any] = {}
    while time.monotonic() < deadline:
        raw = _handle_get_job_progress(job_id)
        payload = json.loads(raw)
        if payload.get("status") in TERMINAL_STATUSES:
            return payload
        await asyncio.sleep(0.05)
    msg = f"job {job_id} did not finish within {timeout}s: {payload}"
    raise AssertionError(msg)


def _tool_text(result: t.Any) -> str:
    """The text of a tool result.

    ``content`` is a union of MCP content blocks. The run tools answer
    with text, so narrow to it rather than assuming -- a tool that
    answered with an image block would otherwise read as an
    attribute error instead of a failed assertion.
    """
    block = result.content[0]
    assert isinstance(block, TextContent), (
        f"expected a text content block, got {type(block).__name__}"
    )
    return block.text


async def _registered_tool(app: FastMCP, name: str) -> t.Any:
    """The registered tool, or a failure that says which one is missing."""
    tool = await app.get_tool(name)
    assert tool is not None, f"{name} is not registered on the app"
    return tool


@pytest.mark.unit
class TestServerContextLifecycle:
    """The lifespan must initialise the context it owns."""

    async def test_the_lifespan_creates_the_progress_directory(
        self,
        server_context: MCPServerContext,
    ) -> None:
        progress_dir = server_context.progress_dir
        assert not progress_dir.exists()

        async with _server_lifespan(None):
            assert progress_dir.is_dir()

    async def test_the_lifespan_builds_the_context_components(
        self,
        server_context: MCPServerContext,
    ) -> None:
        async with _server_lifespan(None):
            assert server_context.state_manager is not None
            assert server_context.error_cache is not None
            assert server_context.rate_limiter is not None

    async def test_a_job_id_is_findable_once_the_context_is_live(
        self,
        server_context: MCPServerContext,
    ) -> None:
        """The defect in one assertion: the write and the read must meet.

        Before the fix the write raised ``FileNotFoundError`` into a
        bare ``except`` and the read answered "Job not found".
        """
        async with _server_lifespan(None):
            job_id = "abc12345"
            _update_progress(job_id, {"status": "running"}, server_context)

            payload = json.loads(_handle_get_job_progress(job_id))

            assert payload["job_id"] == job_id
            assert payload["status"] == "running"

    async def test_the_app_enters_the_server_lifespan(
        self,
        server_context: MCPServerContext,
    ) -> None:
        """The lifespan has to be *wired*, not merely defined.

        A lifespan that exists but is never attached to the app leaves the
        context uninitialised, which is exactly the defect this file
        guards -- so this test drives the app's own lifespan rather than
        the function directly.

        FastMCP exposes no public accessor for the lifespan; this is the
        same entry point the SDK's own session manager uses.
        """
        app = _build_fastmcp_app()

        async with app._lifespan_manager():
            assert server_context.progress_dir.is_dir()


@pytest.mark.unit
class TestRunStage:
    """``crackerjack_run_stage`` must run a stage, not describe one."""

    async def test_the_stage_runs_and_the_job_is_findable(
        self,
        server_context: MCPServerContext,
        recording_pipeline: type[_RecordingPipeline],
        tmp_path: Path,
    ) -> None:
        async with _server_lifespan(None):
            job = await core_tools.execute_crackerjack_stage(
                "fast",
                {"working_directory": str(tmp_path)},
            )

            assert job["status"] == "running"
            assert job["stage"] == "fast"

            payload = await _await_final_progress(job["job_id"])

            assert payload["status"] == "completed"
            assert _STAGE_CALLS == ["fast"]

    async def test_the_registered_tool_returns_a_job_id(
        self,
        server_context: MCPServerContext,
        recording_pipeline: type[_RecordingPipeline],
        tmp_path: Path,
    ) -> None:
        """The tool body is pinned, not the helper it calls.

        The Phase 2 stub returned an error string; a rename to it would
        have been worse than the stale reference it replaced.
        """
        app = FastMCP("test-crackerjack-mcp")
        core_tools.register_core_tools(app)

        tool = await _registered_tool(app, "crackerjack_run_stage")
        result = await tool.run(
            {
                "args": "fast",
                "kwargs": json.dumps({"working_directory": str(tmp_path)}),
            },
        )

        text = _tool_text(result)
        payload = json.loads(text)

        assert "job_id" in payload
        assert payload["stage"] == "fast"
        assert "Phase 2" not in text

    async def test_an_unknown_stage_is_rejected(
        self,
        server_context: MCPServerContext,
    ) -> None:
        app = FastMCP("test-crackerjack-mcp")
        core_tools.register_core_tools(app)

        tool = await _registered_tool(app, "crackerjack_run_stage")
        result = await tool.run({"args": "nonsense", "kwargs": "{}"})

        payload = json.loads(_tool_text(result))

        assert payload["success"] is False
        assert "Invalid stage" in payload["error"]


@pytest.mark.unit
class TestRunToolBoundaries:
    """The run tools must not hand the client an unbounded capability.

    The quality gates mutate files -- ``ruff --fix`` rewrites sources,
    ``mdformat`` rewrites documents -- so where they run, and what the
    client learns about a failure, are both part of the tool's
    contract.
    """

    async def test_a_working_directory_outside_the_project_is_rejected(
        self,
        server_context: MCPServerContext,
        tmp_path: Path,
    ) -> None:
        """A stage may not be aimed at an arbitrary directory.

        The server's project is the boundary. A path outside it is
        refused rather than run.
        """
        outside = tmp_path.parent

        async with _server_lifespan(None):
            job = await core_tools.execute_crackerjack_stage(
                "fast",
                {"working_directory": str(outside)},
            )

            payload = await _await_final_progress(job["job_id"])

            assert payload["status"] == "failed"
            assert "outside the server's project" in payload["message"]

    async def test_a_working_directory_inside_the_project_is_accepted(
        self,
        server_context: MCPServerContext,
        recording_pipeline: type[_RecordingPipeline],
    ) -> None:
        """A relative path resolves inside the project and is allowed."""
        async with _server_lifespan(None):
            job = await core_tools.execute_crackerjack_stage(
                "fast",
                {"working_directory": "."},
            )

            payload = await _await_final_progress(job["job_id"])

            assert payload["status"] == "completed"
            assert _STAGE_CALLS == ["fast"]

    async def test_the_job_id_carries_a_full_uuid(
        self,
        server_context: MCPServerContext,
        recording_pipeline: type[_RecordingPipeline],
    ) -> None:
        """The job id is the client's only handle on the run.

        Eight hex characters is 32 bits -- short enough to guess by
        brute force. The full UUID is 128 bits.
        """
        async with _server_lifespan(None):
            job = await core_tools.execute_crackerjack_stage("fast", {})

            job_id = job["job_id"]

            assert len(job_id) == 32
            assert all(char in "0123456789abcdef" for char in job_id)

    async def test_a_failure_does_not_publish_the_traceback(
        self,
        server_context: MCPServerContext,
        recording_pipeline: type[_RecordingPipeline],
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
    ) -> None:
        """The progress record is client-readable, so it stays summary.

        Neither the traceback nor the text of an exception the server
        did not write reaches the client; the record carries a fixed
        summary and the job id, which is enough to find the entry in
        the server log.

        The assertion is made on the data the background task hands to
        ``_update_progress``, not only on the file: the progress
        builder copies a fixed set of keys, so a traceback dropped
        there would be invisible in the file even though it was
        published.
        """
        captured: list[dict[str, t.Any]] = []
        real_update = core_tools._update_progress

        def _capture(
            job_id: str,
            progress_data: dict[str, t.Any] | str | None = None,
            context: t.Any = None,
            *args: t.Any,
            **kwargs: t.Any,
        ) -> None:
            if isinstance(progress_data, dict):
                captured.append(progress_data)
            real_update(job_id, progress_data, context, *args, **kwargs)

        def _boom(self: t.Any, options: t.Any) -> bool:
            msg = "the hooks exploded"
            raise RuntimeError(msg)

        monkeypatch.setattr(core_tools, "_update_progress", _capture)
        monkeypatch.setattr(
            core_tools.WorkflowPipeline,
            "run_fast_hooks_only",
            _boom,
        )

        async with _server_lifespan(None):
            job = await core_tools.execute_crackerjack_stage(
                "fast",
                {"working_directory": str(tmp_path)},
            )

            payload = await _await_final_progress(job["job_id"])

        assert payload["status"] == "failed"
        assert "the hooks exploded" not in payload["message"]
        assert job["job_id"] in payload["message"]
        assert captured, "no progress data was published"
        for data in captured:
            assert "traceback" not in data
            assert "the hooks exploded" not in json.dumps(data)
