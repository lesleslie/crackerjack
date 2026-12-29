import asyncio
import os
import signal
import sys
import time
import typing as t
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from importlib.metadata import version as pkg_version
from pathlib import Path
from typing import Final

try:
    __version__ = pkg_version("crackerjack")
except Exception:
    __version__ = "0.0.0-unknown"

import mcp_common
from mcp_common.ui import ServerPanels
from rich.console import Console

from crackerjack.runtime import (
    RuntimeHealthSnapshot,
    read_pid_file,
    write_pid_file,
    write_runtime_health,
)

console = Console()

try:
    import tomli
except ImportError:
    tomli = None  # ty: ignore[invalid-assignment]

try:
    from mcp_common.fastmcp import FastMCP

    _mcp_available = True
except ImportError:
    _mcp_available = False
    FastMCP = None  # ty: ignore[invalid-assignment]


try:
    from mcp_common.fastmcp import RateLimitingMiddleware

    RATE_LIMITING_AVAILABLE = True
except ImportError:
    RATE_LIMITING_AVAILABLE = False

MCP_AVAILABLE: Final[bool] = _mcp_available

from crackerjack.utils.path_redaction import redact_path

from .context import (
    MCPServerConfig,
    MCPServerContext,
    clear_context,
    get_context_or_none,
    set_context,
)
from .oneiric_runtime import report_runtime_to_oneiric
from .rate_limiter import RateLimitConfig


def _load_mcp_config(project_path: Path) -> dict[str, t.Any]:
    pyproject_path = project_path / "pyproject.toml"

    if not pyproject_path.exists() or not tomli:
        return {
            "http_port": 8676,
            "http_host": "127.0.0.1",
            "http_enabled": False,
        }

    try:
        with pyproject_path.open("rb") as f:
            pyproject_data = tomli.load(f)

        crackerjack_config = pyproject_data.get("tool", {}).get("crackerjack", {})

        return {
            "http_port": crackerjack_config.get("mcp_http_port", 8676),
            "http_host": crackerjack_config.get("mcp_http_host", "127.0.0.1"),
            "http_enabled": crackerjack_config.get("mcp_http_enabled", False),
        }
    except Exception as e:
        console.print(
            f"[yellow]Warning: Failed to load MCP config from pyproject.toml: {e}[/yellow]",
        )
        return {
            "http_port": 8676,
            "http_host": "127.0.0.1",
            "http_enabled": False,
        }


class MCPOptions:
    def __init__(self, **kwargs: t.Any) -> None:
        self.commit: bool = False
        self.interactive: bool = False
        self.no_config_updates: bool = False
        self.verbose: bool = False
        self.clean: bool = False
        self.test: bool = False
        self.autofix: bool = True
        self.skip_hooks: bool = False
        self.ai_agent: bool = False
        self.ai_debug: bool = False
        self.publish: str | None = None
        self.bump: str | None = None
        self.create_pr: bool = False
        self.testing: bool = False

        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)


def _validate_job_id(job_id: str) -> bool:
    if not job_id or not isinstance(job_id, str):
        return False
    if len(job_id) > 50:
        return False

    from crackerjack.services.regex_patterns import is_valid_job_id

    return is_valid_job_id(job_id)


@asynccontextmanager
async def _server_lifespan(app: t.Any) -> t.AsyncGenerator[None]:
    """Own the MCP server context for the lifetime of the server.

    ``MCPServerContext.initialize()`` is what creates the progress
    directory, the state manager, the error cache and the rate limiter.
    Before this lifespan existed, nothing called it: the progress
    directory was never created, so every progress write raised
    ``FileNotFoundError`` inside ``_update_progress`` -- which swallows
    the exception -- and ``crackerjack_execute`` handed back job ids
    that ``crackerjack_get_job_progress`` then reported as "not found".
    The context was also left without a state manager, so
    ``crackerjack_session_management`` answered "State manager not
    available", and without a rate limiter, so no request was ever
    rate limited.

    A failed init must not take the server down: the tools that need
    the context report the failure themselves, and ``/health`` keeps
    answering.
    """
    context = get_context_or_none()
    if context is None:
        yield
        return

    try:
        await context.initialize()
    except Exception as exc:
        console.print(f"[yellow]Warning: MCP context init failed: {exc}[/yellow]")
        yield
        return

    try:
        yield
    finally:
        await context.shutdown()


def _build_fastmcp_app() -> t.Any:
    """Build the FastMCP app with the server's lifespan attached.

    The lifespan is what initialises the MCP server context -- without it
    the progress directory is never created and every progress write
    fails. See ``_server_lifespan``.
    """
    if FastMCP is None:
        # The import is guarded, so this is reachable only when
        # fastmcp is not installed. Callers check MCP_AVAILABLE before
        # reaching here; the guard makes that explicit for the type
        # checker and for a direct call.
        msg = "fastmcp is not installed; the MCP server cannot start"
        raise RuntimeError(msg)

    return FastMCP(
        "crackerjack-mcp-server",
        version=__version__,
        lifespan=_server_lifespan,
    )


async def create_mcp_server(config: dict[str, t.Any] | None = None) -> t.Any | None:
    if not MCP_AVAILABLE or FastMCP is None:
        return None

    if config is None:
        config = {"http_port": 8676, "http_host": "127.0.0.1"}

    # Initialize the skills_signer feed state (Phase 1.5 of
    # docs/plans/2026-09-09-bodai-skill-agent-distribution.md).
    # The server owns a FastMCP lifespan, but that lifespan owns the
    # MCP *context* -- not the process-wide singletons below. The
    # signer feed and the task manager stay on the mahavishnu
    # no-lifespan singleton pattern (plan §10.3.2 option c) and are
    # built here, at create_mcp_server() time. The failure is logged
    # but does NOT crash server startup — the static /health route
    # below falls back to 503 if init failed.
    try:
        from crackerjack.mcp.signer_feed import init_signer_feed_state

        init_signer_feed_state()
    except Exception as e:
        console.print(
            f"[yellow]Warning: skills_signer init failed: {e}[/yellow]",
        )

    # Wire the AsyncTaskManager (C-WIRE Task 6). The server's FastMCP
    # lifespan owns the MCP context, not this manager: it is a
    # process-wide singleton, built at create_mcp_server() time before
    # tool registration runs (same pattern as the skills_signer feed
    # above). The constructed manager is published via
    # ``set_task_manager`` so the async_task_tools registrar's tool
    # closure can reach it (mcp_common's _apply_tool_profile only
    # forwards ``(server,)``, so the tool cannot receive kwargs
    # directly — the module-level holder is the documented escape
    # hatch).
    try:
        from crackerjack.config import CrackerjackSettings, load_settings
        from crackerjack.mcp.persistence import (
            AsyncTaskStore,
            migrate_legacy_async_task_store,
        )
        from crackerjack.mcp.task_manager import AsyncTaskManager
        from crackerjack.mcp.tools.async_task_tools import (
            set_task_manager,
        )

        settings = load_settings(CrackerjackSettings)
        migrate_legacy_async_task_store(settings.async_task.storage_path)
        store = AsyncTaskStore(settings.async_task.storage_path)
        task_manager = AsyncTaskManager(
            max_concurrent_tasks=10,
            store=store,
            settings=settings,
        )
        await task_manager.start()
        set_task_manager(task_manager)
        console.print(
            f"[green]🎯 AsyncTaskManager wired "
            f"(storage_path={redact_path(settings.async_task.storage_path)})[/green]",
        )
    except Exception as e:
        console.print(
            f"[yellow]Warning: AsyncTaskManager init failed: {e}[/yellow]",
        )

    mcp_app = _build_fastmcp_app()

    @mcp_app.custom_route("/health", methods=["GET"])
    async def health_check(request: t.Any) -> t.Any:
        from time import perf_counter

        from mcp_common.health.metrics import update_health_metrics
        from prometheus_client import REGISTRY
        from starlette.responses import JSONResponse

        from crackerjack.mcp.health import (
            HEALTH_METRICS_REPO,
            build_health_snapshot,
            collect_tool_annotations_check,
            get_health_feed_halflife_seconds,
            health_snapshot_to_envelope,
            health_status_to_http_code,
            merge_tool_annotations_entry,
        )

        # REQ-005: surface the launcher version so MCP clients can verify
        # which startup path the server actually used. Read at request time
        # (not module-import) so editable-install version drift doesn't lie.
        base = {
            "service": "crackerjack",
            "version": __version__,
            "launcher": f"mcp_common.server.launcher@{mcp_common.__version__}",
        }

        # Feed-state reads touch SQLite; run them off the event loop so a
        # slow index read cannot stall /mcp and /health for every client.
        start = perf_counter()
        snap = await asyncio.to_thread(build_health_snapshot)
        duration_ms = (perf_counter() - start) * 1000.0

        envelope = health_snapshot_to_envelope(snap) if snap is not None else None
        if envelope is None:
            # Pre-init warm-up window OR init failed inside
            # create_mcp_server. Return 503 per the plan §10.3.2
            # warm-up contract.
            return JSONResponse(
                base
                | {
                    "status": "degraded",
                    "checks": {
                        "skills_signer": {
                            "ok": False,
                            "healthy": False,
                            "status": "failed",
                            "reason_codes": ["not_initialized"],
                            "error": "not initialized",
                            "entities_count": 0,
                            "last_updated_timestamp": None,
                            "cycles_total": 0,
                            "errors_total": 0,
                        },
                    },
                    "degraded_feeds": ["skills_signer"],
                },
                status_code=503,
            )

        # REQ-FLEETMEM-004 Phase 4: report ToolAnnotations coverage over
        # the served tools/list. The counter lands on the same registry
        # the aggregator metrics use.
        annotation_entry = await collect_tool_annotations_check(
            mcp_app,
            registry=REGISTRY,
            repo=HEALTH_METRICS_REPO,
        )
        envelope = merge_tool_annotations_entry(envelope, annotation_entry)
        http_code = health_status_to_http_code(envelope["status"])

        # Update prometheus metrics with the aggregator's verdict so
        # the alerts in config/prometheus/health_aggregator_alerts.yml
        # fire live. Never let metrics failure break the health route.
        if snap is not None:
            try:
                update_health_metrics(
                    registry=REGISTRY,
                    snap=snap,
                    repo="crackerjack",
                    halflife_seconds=get_health_feed_halflife_seconds(),
                    duration_ms=duration_ms,
                )
            except Exception as metrics_exc:
                console.print(
                    f"[yellow]Warning: health metrics update failed: {metrics_exc}[/yellow]",
                )

        return JSONResponse(base | envelope, status_code=http_code)

    @mcp_app.custom_route("/healthz", methods=["GET"])
    async def healthz_check(request: t.Any) -> t.Any:
        from starlette.responses import JSONResponse

        return JSONResponse({"status": "ok"})

    if RATE_LIMITING_AVAILABLE:
        rate_limiter = RateLimitingMiddleware(
            max_requests_per_second=12.0,
            burst_capacity=35,
            global_limit=True,
        )

        mcp_app.add_middleware(rate_limiter)

    from crackerjack.slash_commands import get_slash_command_path

    @mcp_app.prompt(
        "run",
        description="Run Crackerjack quality checks with customizable options (hooks, tests, AI fixing)",
    )
    async def get_crackerjack_run_prompt() -> str:
        try:
            command_path = get_slash_command_path("run")
            return command_path.read_text()
        except Exception as e:
            msg = f"Failed to read run command: {e}"
            raise ValueError(msg)

    @mcp_app.prompt(
        "init",
        description="Initialize Crackerjack in a new project (creates pyproject.toml config, pre-commit hooks)",
    )
    async def get_crackerjack_init_prompt() -> str:
        try:
            command_path = get_slash_command_path("init")
            return command_path.read_text()
        except Exception as e:
            msg = f"Failed to read init command: {e}"
            raise ValueError(msg)

    @mcp_app.prompt(
        "status",
        description="Get comprehensive Crackerjack status (hooks, coverage, git state, server health)",
    )
    async def get_crackerjack_status_prompt() -> str:
        try:
            command_path = get_slash_command_path("status")
            return command_path.read_text()
        except Exception as e:
            msg = f"Failed to read status command: {e}"
            raise ValueError(msg)

    # MCP Tool Registration — 4-step pipeline (per spec MCP F1, dd9d9c05).
    #
    # Adding a new tool group (e.g., "language_tools" in Phase 2) requires ALL
    # FOUR of these steps. Skipping any step silently produces invisible tools.
    #
    #   1. CREATE  crackerjack/mcp/tools/<group>_tools.py exporting
    #              register_<group>_tools(mcp_app: FastMCP) -> None. Each
    #              tool is a nested `async def` decorated with @mcp_app.tool().
    #
    #   2. REGISTER in _build_registration_map() below: add an entry
    #              "<group>": <group>_tools.register_<group>_tools.
    #
    #   3. ASSIGN TIER in crackerjack/mcp/tools/profiles.py: add "<group>"
    #              to FULL_REGISTRATIONS, STANDARD_REGISTRATIONS, or
    #              MINIMAL_REGISTRATIONS (depending on the tools' risk).
    #
    #   4. TEST the new tool by:
    #              a) starting the MCP server: `mahavishnu mcp start`
    #              b) calling discover_tools() to confirm registration
    #              c) exercising the tool end-to-end via the FastMCP client
    #
    # Phase 1 of the multi-language extension lands the language_tools
    # group in Phase 2 (Swift); Kotlin/Web groups in Phases 3-4.

    # W2a: Apply ToolProfile dispatch via the W0 helper from mcp-common 0.18.0.
    #
    # Replaces the legacy per-group register_* block above. PROFILE_REGISTRATIONS
    # routes the per-tier lists to per-group callables in REGISTRATION_MAP;
    # CRACKERJACK_MANDATORY_GROUPS guarantees health probes are reachable from
    # any profile tier. ``discovery_fn=crackerjack_discovery`` preserves the
    # historical query-filter behavior from the deleted crackerjack_discovery
    # module (crackerjack/mcp/tools/discover_tools.py was deleted in W2a).
    from mcp_common.tools.dispatch import _apply_tool_profile

    from crackerjack.mcp.tools.discover_query import crackerjack_discovery
    from crackerjack.mcp.tools.profiles import (
        CRACKERJACK_MANDATORY_GROUPS,
        PROFILE_REGISTRATIONS,
        REGISTRATION_MAP,
        register_all_tool_groups,
    )

    await _apply_tool_profile(
        mcp_app,
        profile_env_var="CRACKERJACK_TOOL_PROFILE",
        registrations=PROFILE_REGISTRATIONS,
        registration_map=REGISTRATION_MAP,
        register_all_fn=register_all_tool_groups,
        mandatory_groups=CRACKERJACK_MANDATORY_GROUPS,
        essential_tool_names=set(),
        discovery_fn=crackerjack_discovery,
        yaml_loader=None,
    )

    # Bodai canonical baseline tools (discover_tools, get_liveness,
    # get_readiness, health_check_all) are already registered at every
    # profile tier by the wiring above:
    #   - discover_tools: registered by _apply_tool_profile using
    #     crackerjack_discovery (preserves the `group` field per
    #     tests/fixtures/_tool_groups_mapping.json).
    #   - get_liveness / get_readiness / health_check_all: registered
    #     by register_crackerjack_health via mcp_common.register_health_tools,
    #     invoked from CRACKERJACK_MANDATORY_GROUPS = {"health_tools"}.
    # `bootstrap_baseline_tools(mcp)` is intentionally NOT called here:
    # adding it would either double-register get_liveness/get_readiness/
    # health_check_all (shadowing the more comprehensive health tools
    # also registered by register_health_tools) or replace the custom
    # crackerjack_discovery-backed discover_tools with the default
    # discovery, losing the per-tool `group` label that load balancers
    # and orchestrators rely on. See
    # docs/plans/2026-08-20-bodai-mcp-surface-standardization.md for
    # the full audit.

    return mcp_app


_default_config = {"http_port": 8676, "http_host": "127.0.0.1"}
_default_mcp_app: t.Any | None = None


def _get_default_mcp_app() -> t.Any | None:
    """Lazily build the module-level default FastMCP instance.

    Deferred from module-import time so that test runners (which start an
    event loop during collection) do not collide with ``asyncio.run()``.
    Callers must NOT assume the result is cached — it is rebuilt each call.
    """
    global _default_mcp_app
    if _default_mcp_app is None:
        _default_mcp_app = asyncio.run(create_mcp_server(_default_config))
    return _default_mcp_app


http_app = None  # populated lazily via _get_default_mcp_app().http_app


def handle_mcp_server_command(
    start: bool = False,
    stop: bool = False,
    restart: bool = False,
    http_mode: bool = False,
    http_port: int | None = None,
) -> None:
    if stop or restart:
        _stop_mcp_servers()
        if stop:
            return
        time.sleep(2)

    if start or restart:
        _start_mcp_server(http_mode, http_port)


def _stop_mcp_servers() -> None:
    console.print("[yellow]Stopping MCP servers...[/yellow]")

    pid_file = Path(".oneiric_cache") / "server.pid"
    pid = read_pid_file(pid_file)

    if pid is None:
        console.print("[dim]No MCP servers were running (no PID file)[/dim]")
        return

    _terminate_mcp_process(pid)


def _terminate_mcp_process(pid: int) -> None:
    try:
        os.kill(pid, signal.SIGTERM)
        console.print(f"[yellow]Sent SIGTERM to MCP server (PID: {pid})[/yellow]")
        _wait_for_process_termination(pid)
    except ProcessLookupError:
        console.print("[dim]MCP server was not running[/dim]")
    except PermissionError:
        console.print(f"[red]Permission denied stopping MCP server (PID: {pid})[/red]")
    except Exception as e:
        console.print(f"[red]Error stopping MCP server: {e}[/red]")


def _wait_for_process_termination(pid: int) -> None:
    for _ in range(20):
        time.sleep(0.1)
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            console.print("[green]✅ MCP servers stopped gracefully[/green]")
            return

    _force_kill_process(pid)


def _force_kill_process(pid: int) -> None:
    console.print("[yellow]Server did not stop gracefully, forcing...[/yellow]")
    os.kill(pid, signal.SIGKILL)
    time.sleep(0.5)
    console.print("[green]✅ MCP servers stopped (forced)[/green]")


def _start_mcp_server(http_mode: bool, http_port: int | None) -> None:
    console.print("[green]Starting MCP server...[/green]")
    try:
        main(".", http_mode, http_port)
    except Exception as e:
        console.print(f"[red]Failed to start MCP server: {e}[/red]")


def _initialize_context(context: MCPServerContext) -> None:
    set_context(context)

    context.safe_print("MCP Server context initialized")


def _merge_config_with_args(
    mcp_config: dict[str, t.Any],
    http_port: int | None,
    http_mode: bool,
) -> dict[str, t.Any]:
    if http_port:
        mcp_config["http_port"] = http_port
    if http_mode:
        mcp_config["http_enabled"] = True
    return mcp_config


def _setup_server_context(
    project_path: Path,
    http_mode: bool = False,
) -> MCPServerContext:
    config = MCPServerConfig(
        project_path=project_path.resolve(),
        rate_limit_config=RateLimitConfig(),
        # HTTP mode owns no stdout, so the context's console output is
        # the server's log and must not be suppressed. STDIO mode owns
        # stdout for JSON-RPC frames, so the console is buffered away
        # from it (see MCPServerContext._setup_console).
        stdio_mode=not http_mode,
    )

    context = MCPServerContext(config)
    context.console = console

    _initialize_context(context)
    return context


def _print_server_info(
    project_path: Path,
    mcp_config: dict[str, t.Any],
    http_mode: bool,
) -> None:
    if mcp_config.get("http_enabled", False) or http_mode:
        mode = "HTTP"
        http_endpoint = (
            f"http://{mcp_config['http_host']}:{mcp_config['http_port']}/mcp"
        )
    else:
        mode = "STDIO"
        http_endpoint = None

    items: dict[str, str] = {
        "Project": project_path.name,
        "Mode": mode,
    }
    if http_endpoint:
        items["HTTP"] = http_endpoint
    ServerPanels.info(
        title="Server Configuration",
        message="Starting Crackerjack MCP Server...",
        items=items,
    )


def _run_mcp_server(
    mcp_app: t.Any,
    mcp_config: dict[str, t.Any],
    http_mode: bool,
) -> None:
    """Run the FastMCP server via mcp_common.server.launcher (REQ-001..007, REQ-013).

    HTTP mode → delegated to the canonical launcher. STDIO mode stays local
    because the launcher's ``launch()`` is HTTP-only.
    """
    console.print("[yellow]MCP app created, about to run...[/yellow]")

    try:
        if not (mcp_config.get("http_enabled", False) or http_mode):
            # Launcher is HTTP-only; STDIO path stays as-is.
            mcp_app.run()
            return

        host = mcp_config.get("http_host", "127.0.0.1")
        port = mcp_config.get("http_port", 8676)

        # REQ-014: explicit SIGTERM handler so the wrapper exits 0 (not -15)
        # on cooperative shutdown. vanilla FastMCP/uvicorn exits with -15
        # without this; see cookbook "Failure modes" row.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))

        from mcp_common.server import launch

        def build_server() -> t.Any:
            """Return the pre-built FastMCP app.

            ``mcp_app`` is built upstream in ``main()`` via
            ``_create_and_validate_server`` (``asyncio.run(create_mcp_server(...))``)
            before this function is called, so the closure has no async work
            to do. This sidesteps the nested-event-loop trap that cookbook
            Example 4 hits with ``asyncio.get_event_loop().run_until_complete(...)``.
            """
            return mcp_app

        asyncio.run(
            launch(
                build_server=build_server,
                component_name="crackerjack",
                # cj has no auth subsystem → no secrets.env pre-bind (REQ-002):
                secrets_path=None,
                # cj has no settings.yaml → launcher skips warm_settings_feed
                # (REQ-004); the per-component skills_signer feed still
                # satisfies the wire-up contract.
                settings_path=None,
                host=host,
                port=port,
            )
        )
    except Exception as e:
        console.print(f"[red]MCP run failed: {e}[/red]")
        import traceback

        traceback.print_exc()
        raise


def _initialize_project_and_config(
    project_path_arg: str,
    http_port: int | None,
    http_mode: bool,
) -> tuple[Path, dict[str, t.Any]]:
    project_path = Path(project_path_arg).resolve()
    mcp_config = _load_mcp_config(project_path)
    mcp_config = _merge_config_with_args(mcp_config, http_port, http_mode)
    return project_path, mcp_config


def _create_and_validate_server(mcp_config: dict[str, t.Any]) -> t.Any | None:
    mcp_app = asyncio.run(create_mcp_server(mcp_config))
    if not mcp_app:
        console.print("[red]Failed to create MCP server[/red]")
    return mcp_app


def _show_server_startup_info(
    project_path: Path,
    mcp_config: dict[str, t.Any],
    http_mode: bool,
) -> None:
    _print_server_info(project_path, mcp_config, http_mode)

    if mcp_config.get("http_enabled", False) or http_mode:
        http_endpoint = (
            f"http://{mcp_config['http_host']}:{mcp_config['http_port']}/mcp"
        )
    else:
        http_endpoint = None

    ServerPanels.startup_success(
        server_name="Crackerjack MCP",
        endpoint=http_endpoint,
    )


def main(
    project_path_arg: str = ".",
    http_mode: bool = False,
    http_port: int | None = None,
) -> None:
    if not MCP_AVAILABLE:
        return

    runtime_dir = Path(".oneiric_cache")

    try:
        project_path, mcp_config = _initialize_project_and_config(
            project_path_arg,
            http_port,
            http_mode,
        )

        _setup_server_context(
            project_path,
            http_mode=bool(mcp_config.get("http_enabled", False) or http_mode),
        )

        mcp_app = _create_and_validate_server(mcp_config)
        if not mcp_app:
            return

        _show_server_startup_info(project_path, mcp_config, http_mode)

        pid = os.getpid()
        snapshot = RuntimeHealthSnapshot(
            orchestrator_pid=pid,
            watchers_running=True,
            lifecycle_state={
                "server_status": "running",
                "start_time": datetime.now(UTC).isoformat(),
                "http_mode": http_mode,
                "http_port": mcp_config.get("http_port") if http_mode else None,
            },
        )
        write_runtime_health(runtime_dir / "runtime_health.json", snapshot)
        write_pid_file(runtime_dir / "server.pid", pid)

        # Plan 1 Phase 3 — fire-and-forget push of the FastMCP tool
        # registry to Oneiric. Runs on a daemon thread; never blocks
        # the boot path or the blocking _run_mcp_server call below.
        report_runtime_to_oneiric(mcp_app)

        _run_mcp_server(mcp_app, mcp_config, http_mode)

    except KeyboardInterrupt:
        console.print("Server stopped by user")
    except Exception as e:
        console.print(f"Server error: {e}")
        import traceback

        traceback.print_exc()
    finally:
        with suppress(Exception):
            snapshot = RuntimeHealthSnapshot(
                orchestrator_pid=os.getpid(),
                watchers_running=False,
                lifecycle_state={
                    "server_status": "stopped",
                    "shutdown_time": datetime.now(UTC).isoformat(),
                },
            )
            write_runtime_health(runtime_dir / "runtime_health.json", snapshot)

        clear_context()


if __name__ == "__main__":
    import sys

    project_path = "."
    http_mode = "--http" in sys.argv
    http_port = None

    non_flag_args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if non_flag_args:
        project_path = non_flag_args[0]

    if "--http-port" in sys.argv:
        port_idx = sys.argv.index("--http-port")
        if port_idx + 1 < len(sys.argv):
            http_port = int(sys.argv[port_idx + 1])

    main(project_path, http_mode, http_port)
