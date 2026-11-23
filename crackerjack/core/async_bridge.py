"""Run a coroutine to completion from a synchronous caller.

Why this module exists
----------------------
``asyncio.run`` refuses to start a second event loop in a thread that
already runs one:

    RuntimeError: asyncio.run() cannot be called from a running event loop

It raises **before** awaiting the coroutine it was handed, so the
coroutine is dropped on the way out. CPython's collector notices that
the coroutine was never awaited and reports it as

    RuntimeWarning: coroutine 'X' was never awaited

That warning is the visible symptom of a real defect: the work the
caller asked for did not happen, and the caller's own error was
replaced by a louder one from the event loop.

The fix has to run the coroutine somewhere that owns a fresh loop. This
module runs it on a private thread and carries the caller's
``contextvars`` context across explicitly -- a worker thread starts with
an empty context, and the request-scoped bindings a logger reads (the
correlation id) live in the *caller's* context, not in the thread's.

Two rules make this correct, and both are easy to get wrong:

1. **The probe covers the probe ALONE.** Wrapping the whole branch in
   ``except RuntimeError`` also swallows a ``RuntimeError`` raised by
   the coroutine itself, and then masks it behind a second, louder
   failure from the event loop. The original error is then lost, and a
   second coroutine is orphaned on the way out.
2. **The factory is called in the thread that awaits it.** Passing an
   already-created coroutine means the coroutine object exists in a
   thread that never awaits it. The factory form removes the window
   entirely.

req: REQ-GREENBASE-003
"""

from __future__ import annotations

import asyncio
import concurrent.futures
import contextvars
import typing as t


def run_coroutine[T](coro_factory: t.Callable[[], t.Coroutine[t.Any, t.Any, T]]) -> T:
    """Run a coroutine to completion and return its result.

    Works from a thread that runs an event loop and from one that does
    not.

    Args:
        coro_factory: A callable that **creates** the coroutine. The
            factory form matters: the coroutine must be created in the
            thread that will await it, or it is created and then
            dropped un-awaited.

    Returns:
        The coroutine's result.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        # No loop is running in this thread: the ordinary path.
        return asyncio.run(coro_factory())

    # A loop IS running in this thread, so the coroutine has to go to a
    # private thread that owns a fresh loop. The caller's context is
    # carried over explicitly, because a worker thread starts with an
    # empty contextvars context.
    context = contextvars.copy_context()

    def _driver() -> T:
        with asyncio.Runner() as runner:
            return runner.run(coro_factory(), context=context)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(_driver).result()


__all__ = ["run_coroutine"]
