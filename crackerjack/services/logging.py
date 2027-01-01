from __future__ import annotations

import time
import uuid
from contextvars import ContextVar
from typing import TYPE_CHECKING, Any

import structlog

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path
    from types import TracebackType

_correlation_id_var: ContextVar[str | None] = ContextVar(
    "crackerjack_correlation_id",
    default=None,
)


def add_correlation_id(
    _: Any,
    __: str | None,
    event_dict: dict[str, Any],
) -> dict[str, Any]:
    event_dict.setdefault("correlation_id", get_correlation_id())
    return event_dict


def _generate_correlation_id() -> str:
    return uuid.uuid4().hex[:8]


def get_correlation_id() -> str:
    correlation = _correlation_id_var.get()
    if correlation is None:
        correlation = _generate_correlation_id()
        _correlation_id_var.set(correlation)
    return correlation


def set_correlation_id(correlation_id: str) -> None:
    _correlation_id_var.set(correlation_id)


def _configure_structlog_correlation(*, level: str) -> None:
    import logging as stdlib_logging

    current_cfg = structlog.get_config()
    base_processors = list(current_cfg.get("processors", []))
    if add_correlation_id not in base_processors:
        base_processors.insert(0, add_correlation_id)

    structlog.configure(
        processors=base_processors,
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(stdlib_logging, level.upper(), stdlib_logging.INFO)
        ),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def setup_structured_logging(
    *,
    level: str = "INFO",
    json_output: bool = False,
    log_file: Path | None = None,
) -> None:
    from oneiric.core.logging import LoggingConfig
    from oneiric.core.logging import configure_logging as oneiric_configure

    oneiric_cfg = LoggingConfig(
        level=level.upper(),
        emit_json=json_output,
    )
    oneiric_configure(oneiric_cfg)

    _configure_structlog_correlation(level=level)


# Third-party stdlib loggers quieted for a non-debug CLI run. oneiric's own
# structlog loggers resolve to bare stdlib names (``config``, ``plugins``,
# ``runtime`` ...), which these names cannot reach, so the non-debug path
# configures at WARNING and lets the structlog wrapper filter their INFO
# events. This loop keeps the named loggers at WARNING and stops the oneiric
# ones propagating into the CLI's handlers.
_QUIET_LOGGER_NAMES = (
    "uvicorn",
    "fastapi",
    "httpx",
    "httpcore",
    "oneiric",
    "Oneiric",
    "oneiric.core",
    "oneiric.runtime",
)
_ONEIRIC_LOGGER_NAMES = frozenset(
    {"oneiric", "Oneiric", "oneiric.core", "oneiric.runtime"}
)


def configure_cli_logging(debug: bool) -> None:
    """Configure logging for a crackerjack CLI command.

    Importing ``crackerjack`` no longer touches logging state, so every CLI
    entry point configures it here. A non-debug run configures at WARNING:
    the structlog wrapper then filters INFO events from every logger name,
    including oneiric's bare ``config`` / ``plugins`` / ``runtime`` loggers
    that the stdlib quieting below cannot reach - the floor the removed
    import-time block applied. ``debug`` keeps DEBUG and restores any
    quieting an earlier non-debug configure applied.
    """
    import logging as stdlib_logging

    setup_structured_logging(
        level="DEBUG" if debug else "WARNING",
        json_output=False,
    )

    if debug:
        # The root callback may have configured a non-debug run before ``run``
        # reconfigured with its parsed flag; debug must not inherit that.
        for logger_name in ("crackerjack", *_QUIET_LOGGER_NAMES):
            quieted_logger = stdlib_logging.getLogger(logger_name)
            quieted_logger.setLevel(stdlib_logging.NOTSET)
            quieted_logger.propagate = True
        return

    stdlib_logging.getLogger("crackerjack").setLevel(stdlib_logging.WARNING)

    for logger_name in _QUIET_LOGGER_NAMES:
        noisy_logger = stdlib_logging.getLogger(logger_name)
        noisy_logger.setLevel(stdlib_logging.WARNING)
        if logger_name in _ONEIRIC_LOGGER_NAMES:
            noisy_logger.propagate = False


def get_logger(name: str) -> Any:
    return structlog.get_logger(name)


class LoggingContext:
    def __init__(self, operation: str, **kwargs: Any) -> None:
        self.operation = operation
        self.kwargs = kwargs
        self.correlation_id = _generate_correlation_id()
        self.logger = get_logger("crackerjack.context")
        self.start_time = time.time()

    def __enter__(self) -> str:
        set_correlation_id(self.correlation_id)
        self.logger.info("Operation started", operation=self.operation, **self.kwargs)
        return self.correlation_id

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        _: TracebackType | None,
    ) -> None:
        duration = time.time() - self.start_time

        if exc_type is None:
            self.logger.info(
                "Operation completed",
                operation=self.operation,
                duration_seconds=round(duration, 3),
                **self.kwargs,
            )
        else:
            self.logger.error(
                "Operation failed",
                operation=self.operation,
                duration_seconds=round(duration, 3),
                error=str(exc_val),
                error_type=exc_type.__name__ if exc_type else None,
                **self.kwargs,
            )


def log_performance(
    operation: str,
    **kwargs: Any,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        func_name = getattr(func, "__name__", repr(func))

        def wrapper(*args: Any, **func_kwargs: Any) -> Any:
            logger = get_logger(f"crackerjack.perf.{func_name}")
            start_time = time.time()

            try:
                result = func(*args, **func_kwargs)
                duration = time.time() - start_time
                logger.info(
                    "Function completed",
                    operation=operation,
                    function=func_name,
                    duration_seconds=round(duration, 3),
                    success=True,
                    **kwargs,
                )
                return result
            except Exception as e:
                duration = time.time() - start_time
                logger.exception(
                    "Function failed",
                    operation=operation,
                    function=func_name,
                    duration_seconds=round(duration, 3),
                    success=False,
                    error=str(e),
                    error_type=type(e).__name__,
                    **kwargs,
                )
                raise

        return wrapper

    return decorator


hook_logger = get_logger("crackerjack.hooks")
test_logger = get_logger("crackerjack.tests")
config_logger = get_logger("crackerjack.config")
cache_logger = get_logger("crackerjack.cache")
security_logger = get_logger("crackerjack.security")
performance_logger = get_logger("crackerjack.performance")
