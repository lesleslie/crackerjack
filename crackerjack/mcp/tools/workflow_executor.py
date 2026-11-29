import asyncio
import contextlib
import logging
import time
import typing as t
import uuid
from pathlib import Path

from crackerjack.mcp.context import get_context, resolve_project_directory

from .progress_tools import _update_progress

logger = logging.getLogger(__name__)


async def execute_crackerjack_workflow(
    args: str,
    kwargs: dict[str, t.Any],
) -> dict[str, t.Any]:
    job_id = uuid.uuid4().hex

    context = get_context()

    _update_progress(
        job_id,
        {"status": "started", "args": args, "timestamp": time.time()},
        context,
        1,
        5,
        0,
        "initialization",
        0,
        "Crackerjack execution started",
    )

    asyncio.create_task(_execute_crackerjack_background(job_id, args, kwargs, context))

    return {
        "job_id": job_id,
        "status": "running",
        "message": (
            "Execution started. Use crackerjack_get_job_progress(job_id) "
            "to monitor progress."
        ),
        "timestamp": time.time(),
    }


async def _execute_crackerjack_background(
    job_id: str,
    args: str,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> None:
    try:
        result = await _execute_crackerjack_sync(job_id, args, kwargs, context)
        status = result.get("status", "completed")
        # The progress record keeps a summary, not the internals: the
        # outcome and any reason go in the message, and the detail
        # stays in the server log.
        detail = str(result.get("error") or f"Execution {status}")

        _update_progress(
            job_id,
            {
                "status": status,
                "message": detail,
                "timestamp": time.time(),
                "final": True,
            },
            context,
            1,
            5,
            100,
            "completed",
            100,
            detail,
        )
    except Exception:
        # The detail stays in the server log. The progress record is
        # readable by the MCP client, so it carries a fixed summary and
        # the job id -- enough to correlate with the log -- rather than
        # the text of an exception the server did not write.
        logger.exception("Crackerjack execution failed for job %s", job_id)
        summary = f"Execution failed; see the server log for job {job_id}"

        _update_progress(
            job_id,
            {
                "status": "failed",
                "error": summary,
                "job_id": job_id,
                "timestamp": time.time(),
                "final": True,
            },
            context,
            1,
            5,
            -1,
            "failed",
            -1,
            summary,
        )


async def _execute_crackerjack_sync(
    job_id: str,
    args: str,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> dict[str, t.Any]:
    setup_result = await _initialize_execution(job_id, args, kwargs, context)
    if setup_result.get("status") == "failed":
        return setup_result

    orchestrator_result = await _setup_orchestrator(
        job_id,
        args,
        kwargs,
        setup_result["working_dir"],
        context,
    )
    if orchestrator_result.get("status") == "failed":
        return orchestrator_result

    orchestrator = orchestrator_result["orchestrator"]

    return await _run_workflow_iterations(job_id, orchestrator, kwargs, context)


async def _initialize_execution(
    job_id: str,
    args: str,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> dict[str, t.Any]:
    _update_progress(
        job_id,
        {
            "type": "initialization",
            "status": "starting",
            "message": "Initializing crackerjack execution...",
        },
        context,
    )

    working_dir = kwargs.get("working_directory", ".")

    # The quality gates mutate files, so the client must not be able to
    # aim them at an arbitrary directory. The path has to stay inside
    # the server's own project.
    project_root = context.config.project_path if context else Path.cwd()
    try:
        working_path = resolve_project_directory(project_root, working_dir)
    except ValueError as e:
        return {
            "status": "failed",
            "error": str(e),
            "job_id": job_id,
        }

    if not working_path.is_dir():
        return {
            "status": "failed",
            "error": f"Working directory does not exist: {working_dir}",
            "job_id": job_id,
        }

    _update_progress(
        job_id,
        {
            "type": "initialization",
            "status": "ready",
            "working_directory": str(working_path.absolute()),
        },
        context,
    )

    return {
        "status": "initialized",
        "working_dir": working_path.absolute(),
        "job_id": job_id,
    }


async def _setup_orchestrator(
    job_id: str,
    args: str,
    kwargs: dict[str, t.Any],
    working_dir: t.Any,
    context: t.Any,
) -> dict[str, t.Any]:
    _update_progress(
        job_id,
        {
            "type": "setup",
            "status": "creating_orchestrator",
            "message": "Setting up workflow orchestrator...",
        },
        context,
    )

    use_advanced = kwargs.get("advanced_orchestration", False)

    try:
        if use_advanced:
            orchestrator = await _create_advanced_orchestrator(
                working_dir,
                kwargs,
                context,
            )
        else:
            orchestrator = _create_standard_orchestrator(working_dir, kwargs)

        return {
            "status": "ready",
            "orchestrator": orchestrator,
            "job_id": job_id,
        }

    except Exception:
        # The exception text stays in the server log; the record the
        # client reads carries a fixed summary.
        logger.exception("Failed to create orchestrator for job %s", job_id)
        return {
            "status": "failed",
            "error": "Failed to create the orchestrator; see the server log.",
            "job_id": job_id,
        }


async def _create_advanced_orchestrator(
    working_dir: t.Any,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> t.Any:
    from crackerjack.core.workflow_orchestrator import WorkflowPipeline

    return WorkflowPipeline(pkg_path=working_dir)


def _create_standard_orchestrator(
    working_dir: t.Any,
    kwargs: dict[str, t.Any],
) -> t.Any:
    from crackerjack.core.workflow_orchestrator import WorkflowPipeline

    return WorkflowPipeline(pkg_path=working_dir)


async def _register_core_services(container: t.Any, working_dir: t.Any) -> None:
    from crackerjack.config import CrackerjackSettings, load_settings_for_project
    from crackerjack.core.console import CrackerjackConsole
    from crackerjack.managers.async_hook_manager import AsyncHookManager
    from crackerjack.managers.publish_manager import PublishManagerImpl
    from crackerjack.managers.test_manager import TestManagementImpl
    from crackerjack.models.protocols import (
        FileSystemInterface,
        HookManager,
        PublishManager,
        TestManagerProtocol,
    )
    from crackerjack.services.enhanced_filesystem import EnhancedFileSystemService

    console = CrackerjackConsole()

    # Pull publish_url from settings so private repos thread to their own
    # index. The MCP workflow executor doesn't accept a CLI flag (no
    # Typer) — settings YAML + BODAI_ECOSYSTEM_CONFIG synthesis are the
    # only sources on this path. Mirrors PhaseCoordinator's init-time
    # threading so the two paths stay symmetric.
    settings = load_settings_for_project(working_dir, CrackerjackSettings)
    publish_url = settings.publishing.publish_url

    container.register_singleton(
        HookManager,
        factory=lambda: AsyncHookManager(console, working_dir),
    )

    container.register_singleton(
        TestManagerProtocol,
        factory=lambda: TestManagementImpl(console, working_dir),
    )

    container.register_singleton(
        PublishManager,
        factory=lambda: PublishManagerImpl(
            console=console,
            pkg_path=working_dir,
            publish_url=publish_url,
        ),
    )

    container.register_singleton(
        FileSystemInterface,
        factory=EnhancedFileSystemService,
    )


async def _run_workflow_iterations(
    job_id: str,
    orchestrator: t.Any,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> dict[str, t.Any]:
    options = _create_workflow_options(kwargs)
    max_iterations = kwargs.get("max_iterations", 5)

    keep_alive_task = asyncio.create_task(_keep_alive_heartbeat(job_id, context))

    try:
        return await _execute_iterations_loop(
            job_id,
            orchestrator,
            options,
            kwargs,
            max_iterations,
            context,
        )
    finally:
        await _cleanup_keep_alive_task(keep_alive_task)


async def _execute_iterations_loop(
    job_id: str,
    orchestrator: t.Any,
    options: t.Any,
    kwargs: dict[str, t.Any],
    max_iterations: int,
    context: t.Any,
) -> dict[str, t.Any]:
    for iteration in range(max_iterations):
        _update_iteration_progress(job_id, iteration, max_iterations, context)

        try:
            success = await _execute_single_iteration(
                job_id,
                orchestrator,
                options,
                iteration,
                context,
            )

            if success:
                return await _handle_iteration_success(
                    job_id,
                    iteration,
                    orchestrator,
                    kwargs,
                    context,
                )

            if iteration < max_iterations - 1:
                await _handle_iteration_retry(job_id, iteration, context)

        except Exception as e:
            return await _handle_iteration_error(job_id, iteration, e, context)

    return _create_failure_result(job_id, max_iterations, context)


def _update_iteration_progress(
    job_id: str,
    iteration: int,
    max_iterations: int,
    context: t.Any,
) -> None:
    _update_progress(
        job_id,
        {
            "type": "iteration",
            "iteration": iteration + 1,
            "max_iterations": max_iterations,
            "status": "running",
        },
        context,
    )


async def _handle_iteration_success(
    job_id: str,
    iteration: int,
    orchestrator: t.Any,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> dict[str, t.Any]:
    coverage_result = None
    if kwargs.get("boost_coverage", False):
        coverage_result = await _attempt_coverage_improvement(
            job_id,
            orchestrator,
            context,
        )
    return _create_success_result(job_id, iteration + 1, context, coverage_result)


async def _cleanup_keep_alive_task(keep_alive_task: asyncio.Task[t.Any]) -> None:
    if not keep_alive_task.cancelled():
        keep_alive_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await keep_alive_task


async def _keep_alive_heartbeat(job_id: str, context: t.Any) -> None:
    try:
        while True:
            await asyncio.sleep(60)
            _update_progress(
                job_id,
                {
                    "type": "keep_alive",
                    "status": "heartbeat",
                    "timestamp": time.time(),
                    "message": "Keep-alive heartbeat to prevent connection timeout",
                },
                context,
            )
    except asyncio.CancelledError:
        _update_progress(
            job_id,
            {
                "type": "keep_alive",
                "status": "cancelled",
                "timestamp": time.time(),
            },
            context,
        )


def _create_workflow_options(kwargs: dict[str, t.Any]) -> t.Any:
    from types import SimpleNamespace

    options = SimpleNamespace()

    options.commit = kwargs.get("commit", False)
    options.interactive = kwargs.get("interactive", False)
    options.no_config_updates = kwargs.get("no_config_updates", False)
    options.verbose = kwargs.get("verbose", True)
    options.strip_code = kwargs.get("clean", False)
    options.run_tests = kwargs.get("test_mode", True)
    options.benchmark = kwargs.get("benchmark", False)
    options.skip_hooks = kwargs.get("skip_hooks", False)
    options.ai_agent = kwargs.get("ai_agent", True)
    options.async_mode = kwargs.get("async_mode", True)

    options.test_workers = kwargs.get("test_workers", 0)
    options.test_timeout = kwargs.get("test_timeout", 0)

    options.publish = kwargs.get("publish")
    options.bump = kwargs.get("bump")
    options.all = kwargs.get("all")
    options.create_pr = kwargs.get("create_pr", False)
    options.no_git_tags = kwargs.get("no_git_tags", False)
    options.skip_version_check = kwargs.get("skip_version_check", False)
    options.cleanup_pypi = kwargs.get("cleanup_pypi", False)
    options.keep_releases = kwargs.get("keep_releases", 10)

    options.start_mcp_server = kwargs.get("start_mcp_server", False)

    options.experimental_hooks = kwargs.get("experimental_hooks", False)
    options.enable_pyrefly = kwargs.get("enable_pyrefly", False)
    options.enable_ty = kwargs.get("enable_ty", False)

    options.cleanup = kwargs.get("cleanup")

    options.coverage = kwargs.get("coverage", False)
    options.track_progress = kwargs.get("track_progress", False)

    options.fast = kwargs.get("fast", False)
    options.comp = kwargs.get("comp", False)

    return options


async def _execute_single_iteration(
    job_id: str,
    orchestrator: t.Any,
    options: t.Any,
    iteration: int,
    context: t.Any,
) -> bool:
    try:
        method_name = _detect_orchestrator_method(orchestrator)
        result = _invoke_orchestrator_method(orchestrator, method_name, options)

        if method_name == "run":
            return result

        _validate_awaitable_result(result, method_name, orchestrator)
        return await result
    except Exception as e:
        msg = f"Error in _execute_single_iteration (iteration {iteration}): {e}"
        raise RuntimeError(
            msg,
        ) from e


def _detect_orchestrator_method(orchestrator: t.Any) -> str:
    method_priority = [
        "run_complete_workflow_async",
        "run_complete_workflow",
        "execute_workflow",
        "run",
    ]

    for method_name in method_priority:
        if hasattr(orchestrator, method_name):
            return method_name

    available_methods = [m for m in dir(orchestrator) if not m.startswith("_")]
    msg = (
        f"Orchestrator {type(orchestrator).__name__} has no recognized workflow execution method. "
        f"Available methods: {available_methods}"
    )
    raise ValueError(
        msg,
    )


def _invoke_orchestrator_method(
    orchestrator: t.Any,
    method_name: str,
    options: t.Any,
) -> t.Any:
    method = getattr(orchestrator, method_name)
    result = method(options)

    if result is None:
        msg = (
            f"Method {method_name} returned None instead of expected result. "
            f"Orchestrator type: {type(orchestrator).__name__}"
        )
        raise ValueError(
            msg,
        )

    return result


def _validate_awaitable_result(
    result: t.Any,
    method_name: str,
    orchestrator: t.Any,
) -> None:
    if not hasattr(result, "__await__"):
        msg = (
            f"Method {method_name} returned non-awaitable object: {type(result).__name__}. "
            f"Orchestrator: {type(orchestrator).__name__}"
        )
        raise ValueError(
            msg,
        )


def _create_success_result(
    job_id: str,
    iterations: int,
    context: t.Any,
    coverage_result: dict[str, t.Any] | None = None,
) -> dict[str, t.Any]:
    result = {
        "job_id": job_id,
        "status": "completed",
        "iterations": iterations,
        "result": "All quality checks passed successfully",
        "timestamp": time.time(),
        "success": True,
    }

    if coverage_result:
        result["coverage_improvement"] = coverage_result

    return result


async def _handle_iteration_retry(job_id: str, iteration: int, context: t.Any) -> None:
    _update_progress(
        job_id,
        {
            "type": "iteration",
            "iteration": iteration + 1,
            "status": "retrying",
            "message": f"Issues found in iteration {iteration + 1}, retrying...",
        },
        context,
    )

    await asyncio.sleep(1)


async def _handle_iteration_error(
    job_id: str,
    iteration: int,
    error: Exception,
    context: t.Any,
) -> dict[str, t.Any]:
    # The exception text stays in the server log; the progress record
    # is readable by the MCP client, so it carries a fixed summary and
    # the job id rather than the text of an exception the server did
    # not write.
    #
    # The exception is passed explicitly rather than relying on
    # ``sys.exc_info()``: this helper is also called from tests, where
    # there is no ambient exception to pick up.
    logger.error(
        "Iteration %d failed for job %s",
        iteration + 1,
        job_id,
        exc_info=error,
    )
    summary = f"Iteration {iteration + 1} failed; see the server log for job {job_id}"

    _update_progress(
        job_id,
        {
            "type": "error",
            "iteration": iteration + 1,
            "error": summary,
            "status": "failed",
        },
        context,
    )

    return {
        "job_id": job_id,
        "status": "failed",
        "error": summary,
        "timestamp": time.time(),
        "success": False,
    }


async def _attempt_coverage_improvement(
    job_id: str,
    orchestrator: t.Any,
    context: t.Any,
) -> dict[str, t.Any]:
    # TODO(phase-3): Re-enable coverage improvement orchestrator once the
    # ``crackerjack.orchestration.coverage_improvement`` module is restored.
    # Currently removed in Phase 2 — see git history for the prior body that
    # imported ``create_coverage_improvement_orchestrator`` and dispatched
    # via ``AgentContext``.

    try:
        _update_progress(
            job_id,
            {
                "type": "coverage_improvement",
                "status": "skipped",
                "message": "Coverage improvement module not available (removed in Phase 2)",
            },
            context,
        )

        return {
            "status": "skipped",
            "reason": "Coverage improvement module not available (removed in Phase 2)",
        }

    except Exception:
        # The exception text stays in the server log; the progress
        # record is readable by the MCP client.
        logger.exception("Coverage improvement failed for job %s", job_id)
        summary = f"Coverage improvement failed; see the server log for job {job_id}"

        _update_progress(
            job_id,
            {
                "type": "coverage_improvement",
                "status": "failed",
                "error": summary,
                "message": summary,
            },
            context,
        )

        return {
            "status": "failed",
            "error": summary,
            "fixes_applied": [],
            "files_modified": [],
        }


def _create_failure_result(
    job_id: str,
    max_iterations: int,
    context: t.Any,
) -> dict[str, t.Any]:
    return {
        "job_id": job_id,
        "status": "failed",
        "error": f"Maximum iterations ({max_iterations}) reached without success",
        "timestamp": time.time(),
        "success": False,
    }
