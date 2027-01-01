from __future__ import annotations

import logging
import typing as t
from contextlib import suppress

from .hooks import (
    COMPREHENSIVE_STRATEGY,
    FAST_STRATEGY,
    HookConfigLoader,
    HookDefinition,
    HookStage,
    HookStrategy,
    RetryPolicy,
)
from .loader import (
    load_settings,
    load_settings_async,
    load_settings_for_project,  # noqa: F401  # re-exported for tests/unit/test_config_settings.py
)
from .profile_loader import (
    ProfileConfig,
    ProfileLoader,
    get_profile_loader,
    list_profiles,
    load_profile,
)
from .settings import CrackerjackSettings, EventBridgeSettings

logger = logging.getLogger(__name__)


def get_console_width() -> int:
    with suppress(Exception):
        settings = load_settings(CrackerjackSettings)
        width = getattr(getattr(settings, "console", None), "width", None)
        if isinstance(width, int) and width > 0:
            return width

    with suppress(Exception):
        from pathlib import Path as _P

        import tomli

        pyproj = _P("pyproject.toml")
        if pyproj.exists():
            with pyproj.open("rb") as f:
                data = tomli.load(f)
            width = (
                data.get("tool", {}).get("crackerjack", {}).get("terminal_width", None)
            )
            if isinstance(width, int) and width > 0:
                return width

    return 70


_settings_instance: CrackerjackSettings | None = None


def _load_settings_instance() -> CrackerjackSettings:
    """Build ``settings_instance`` on first access instead of at import.

    ``load_settings`` emits oneiric's config-load events, so calling it at
    module import printed them before any CLI entry point had configured
    logging.
    """
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = load_settings(CrackerjackSettings)
    return _settings_instance


def register_services() -> None:
    logger.info("register_services skipped (legacy DI removed)")


# Lazily-loaded attribute: ``CrackerjackMCPSettings`` requires ``mcp_common``
# (and transitively ``fastmcp`` + ``mcp.types``). The test runner's ``sys.path``
# shim can shadow the real ``mcp`` package, which breaks ``import mcp.types``
# during collection. Keep this attribute lazy so importing any submodule of
# ``crackerjack.config`` does not fail at module load.
_LAZY_EXPORTS: dict[str, str] = {
    "CrackerjackMCPSettings": "crackerjack.config.mcp_settings",
}


def __getattr__(name: str) -> t.Any:
    if name == "settings_instance":
        value = _load_settings_instance()
        globals()[name] = value
        return value

    module_name = _LAZY_EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib

    module = importlib.import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    # ``settings_instance`` is lazy, so it is absent from globals() until the
    # first access; keep listing it.
    return sorted(set(__all__) | set(globals().keys()) | {"settings_instance"})


__all__ = [
    "COMPREHENSIVE_STRATEGY",
    "FAST_STRATEGY",
    "CrackerjackMCPSettings",
    "CrackerjackSettings",
    "EventBridgeSettings",
    "HookConfigLoader",
    "HookDefinition",
    "HookStage",
    "HookStrategy",
    "ProfileConfig",
    "ProfileLoader",
    "RetryPolicy",
    "get_console_width",
    "get_profile_loader",
    "list_profiles",
    "load_profile",
    "load_settings",
    "load_settings_async",
    "register_services",
]
