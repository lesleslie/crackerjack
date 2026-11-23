"""Tests for the async bridge that runs a coroutine from sync code.

req: REQ-GREENBASE-003

The defect this exists for
--------------------------
``asyncio.run`` refuses to start a second event loop in a thread that
already runs one, and it raises *before* awaiting the coroutine it was
handed. The coroutine is dropped, and CPython's collector reports it as
``RuntimeWarning: coroutine 'X' was never awaited`` -- a warning that
fires long after the test that caused it, in a place that looks
unrelated.

The warning is the symptom. The defect is that the work never happened.

What these tests pin
--------------------
- The coroutine runs to completion, from a thread with a running loop
  and from one without.
- The caller's ``contextvars`` context survives the hop to the private
  thread, so a request-scoped binding (a correlation id) is still
  readable inside the coroutine.
- No "never awaited" warning is emitted.
- A ``RuntimeError`` raised *by the coroutine* propagates to the
  caller, rather than being swallowed by the running-loop probe.
"""

from __future__ import annotations

import asyncio
import contextvars
import gc
import warnings

import pytest

from crackerjack.core.async_bridge import run_coroutine

#: A request-scoped binding, the shape a logger's correlation id takes.
_correlation_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "correlation_id", default=""
)


def test_runs_without_a_running_loop() -> None:
    """The ordinary path: no loop in this thread."""

    async def work() -> str:
        return "done"

    assert run_coroutine(work) == "done"


def test_runs_from_inside_a_running_loop() -> None:
    """A thread that already owns a loop still gets the work done.

    This is the case ``asyncio.run`` refuses. Before the bridge, the
    call raised ``RuntimeError: asyncio.run() cannot be called from a
    running event loop`` and the coroutine was orphaned.
    """

    async def work() -> str:
        return "done"

    async def driver() -> str:
        return run_coroutine(work)

    assert asyncio.run(driver()) == "done"


def test_no_never_awaited_warning_is_emitted() -> None:
    """The coroutine must not be left dangling for the collector.

    ``-W error::RuntimeWarning`` cannot catch this class -- the notice
    is raised inside CPython's GC finalizer and swallowed -- so the
    assertion is that the coroutine is *closed*, which is what the
    warning reports on.
    """

    async def work() -> str:
        return "done"

    async def driver() -> str:
        return run_coroutine(work)

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        assert asyncio.run(driver()) == "done"
        gc.collect()

    never_awaited = [
        w
        for w in caught
        if "never awaited" in str(w.message) and issubclass(w.category, RuntimeWarning)
    ]
    assert not never_awaited, (
        f"the bridge left a coroutine un-awaited: {[str(w.message) for w in never_awaited]}"
    )


def test_the_caller_context_survives_the_hop() -> None:
    """A worker thread starts with an empty context; the bridge copies it.

    Without this, a request-scoped binding set by the caller is invisible
    inside the coroutine -- which is how a correlation id goes missing
    from a log line.
    """
    token = _correlation_id.set("req-42")

    async def work() -> str:
        return _correlation_id.get()

    try:

        async def driver() -> str:
            return run_coroutine(work)

        assert asyncio.run(driver()) == "req-42"
    finally:
        _correlation_id.reset(token)


def test_an_error_from_the_coroutine_reaches_the_caller() -> None:
    """The probe must not swallow the coroutine's own error.

    A ``RuntimeError`` raised inside the coroutine is a different thing
    from the ``RuntimeError`` the probe raises when there is no running
    loop. If the probe's ``except`` covered the whole branch, the first
    would be caught by the second and replaced by a louder failure.
    """

    async def work() -> str:
        raise RuntimeError("the coroutine's own failure")

    async def driver() -> str:
        return run_coroutine(work)

    with pytest.raises(RuntimeError, match="the coroutine's own failure"):
        asyncio.run(driver())


def test_the_coroutine_is_awaited_exactly_once() -> None:
    """The factory runs once, and its coroutine is awaited once."""
    calls: list[str] = []

    async def work() -> str:
        calls.append("ran")
        return "done"

    async def driver() -> str:
        return run_coroutine(work)

    assert asyncio.run(driver()) == "done"
    assert calls == ["ran"]
