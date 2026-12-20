from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from crackerjack.config.tool_commands import get_tool_command


class HookStage(Enum):
    FAST = "fast"
    COMPREHENSIVE = "comprehensive"


class RetryPolicy(Enum):
    NONE = "none"
    FORMATTING_ONLY = "formatting_only"
    ALL_HOOKS = "all_hooks"


class SecurityLevel(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class HookDefinition:
    """Configuration for a single hook.

    Note on the ``stage`` field: its effect depends on how the hook is
    registered.

    - **Builtin hooks** (entries in :data:`FAST_HOOKS` or
      :data:`COMPREHENSIVE_HOOKS` below): ``stage`` is *documentary metadata
      only*. Execution is driven by which list the entry lives in, not by
      the field. The convention is to set ``stage`` to match the list
      placement (``HookStage.FAST`` for ``FAST_HOOKS``,
      ``HookStage.COMPREHENSIVE`` for ``COMPREHENSIVE_HOOKS``), but no
      runtime check enforces this — drift between list and field is a
      silent inconsistency.
    - **Plugin-defined hooks** (see
      :meth:`crackerjack.plugins.hooks.CustomHookDefinition.to_hook_definition`):
      ``stage`` drives ``auto_run`` via the rule
      ``auto_run = stage != HookStage.COMPREHENSIVE``.

    The bifurcation exists because the two registration paths share this
    dataclass but derive execution semantics differently.
    """

    name: str
    command: list[str] = field(default_factory=list)
    timeout: int = 60
    stage: HookStage = HookStage.FAST
    description: str | None = None
    retry_on_failure: bool = False
    is_formatting: bool = False
    auto_run: bool = True
    config_path: Path | None = None
    security_level: SecurityLevel = SecurityLevel.MEDIUM
    accepts_file_paths: bool = False
    # When True the hook's base command already carries its own source
    # target, so build_command must NOT append a file list on top of it.
    # Mypy-backed tools need this: passing both a package directory and a
    # file inside it makes mypy report "Duplicate module named", and a
    # file-only scan drops the sibling modules from the build set, so
    # type-aware rules lose their type information. Refurb sets this.
    scans_own_target: bool = False
    disabled: bool = False
    run_schedule: str | None = None
    allow_unsafe_fixes: bool = False
    _direct_cmd_cache: list[str] | None = field(default=None, init=False, repr=False)

    def get_command(self) -> list[str]:
        if self.command:
            return self.command

        if self._direct_cmd_cache is None:
            try:
                self._direct_cmd_cache = get_tool_command(
                    self.name,
                    pkg_path=Path.cwd(),
                )
            except KeyError as exc:
                msg = f"Hook '{self.name}' is not registered for direct execution."
                raise ValueError(msg) from exc

        return self._direct_cmd_cache

    def build_command(self, files: list[Path] | None = None) -> list[str]:
        # Copy the cached list: get_command() returns the cache itself, and
        # these HookDefinition objects are module-level singletons, so
        # mutating it would leak this call's targets into every later call.
        base_cmd = self.get_command().copy()

        if files and self.accepts_file_paths and not self.scans_own_target:
            targets = [str(f) for f in files]
        elif self.scans_own_target:
            # The base command already names the source target; adding a
            # file list would either duplicate the module (mypy) or narrow
            # the scan and lose type precision.
            targets = []
        else:
            targets = ["crackerjack/"]

        # Refurb forwards everything after "--" to Mypy, so source targets
        # have to be inserted BEFORE the separator. Mypy's positional is
        # nargs="*": a path after "--" is reported as an unrecognized
        # argument and the hook fails with zero findings.
        separator = base_cmd.index("--") if "--" in base_cmd else len(base_cmd)
        return base_cmd[:separator] + targets + base_cmd[separator:]


@dataclass
class HookStrategy:
    name: str
    hooks: list[HookDefinition]
    timeout: int = 300
    retry_policy: RetryPolicy = RetryPolicy.NONE
    parallel: bool = False
    max_workers: int = 3


FAST_HOOKS = [
    HookDefinition(
        name="validate-regex-patterns",
        command=[],
        is_formatting=True,
        timeout=120,
        retry_on_failure=True,
        security_level=SecurityLevel.HIGH,
    ),
    HookDefinition(
        name="trailing-whitespace",
        command=[],
        is_formatting=True,
        timeout=120,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="end-of-file-fixer",
        command=[],
        is_formatting=True,
        timeout=120,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-yaml",
        command=[],
        timeout=60,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-toml",
        command=[],
        timeout=150,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-json",
        command=[],
        timeout=90,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-ast",
        command=[],
        timeout=90,
        security_level=SecurityLevel.HIGH,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="format-json",
        command=[],
        is_formatting=True,
        timeout=120,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-added-large-files",
        command=[],
        timeout=90,
        security_level=SecurityLevel.HIGH,
    ),
    HookDefinition(
        name="uv-lock",
        command=[],
        timeout=60,
        security_level=SecurityLevel.HIGH,
    ),
    HookDefinition(
        name="codespell",
        command=[],
        is_formatting=True,
        timeout=150,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="ruff-check",
        command=[],
        is_formatting=True,
        timeout=240,
        retry_on_failure=True,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="ruff-format",
        command=[],
        is_formatting=True,
        timeout=240,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="mdformat",
        command=[],
        is_formatting=True,
        timeout=180,
        retry_on_failure=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="check-local-links",
        command=[],
        timeout=60,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=True,
        description="Fast local link validation (file references and anchors only)",
    ),
    HookDefinition(
        name="mcp-surface-guard",
        command=[],
        timeout=120,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=False,
        description=(
            "MCP tool-surface guard: runs the repository's own "
            "scripts/check_mcp_tool_surface.py against the checked-in "
            "tools/list snapshot, so a duplicate bare tool name fails the "
            "build instead of waiting to be found. Skipped quietly when the "
            "repository ships no guard. See "
            "crackerjack.tools.mcp_surface_guard."
        ),
    ),
    HookDefinition(
        name="osv-scanner",
        command=[],
        timeout=180,
        retry_on_failure=True,
        security_level=SecurityLevel.CRITICAL,
        accepts_file_paths=False,
        description="Dependency vulnerability scanning via osv-scanner (uses uv.lock; OSV.dev backend). Skipped gracefully if the osv-scanner binary is not on PATH.",
    ),
    HookDefinition(
        name="tc-refs",
        timeout=300,
        description=(
            "Detects TYPE_CHECKING-only imports referenced at runtime outside "
            "annotation context. Catches a latent bug class where `from "
            "__future__ import annotations` + `if TYPE_CHECKING:` imports a "
            "name that's then used at runtime, causing NameError at import. "
            "See crackerjack.tools.audit_type_checking_runtime_refs. "
            "Promoted to fast hook 2026-08-31 — all Bodai repos pass cleanly."
        ),
    ),
    HookDefinition(
        name="no-conflict-markers",
        timeout=120,
        description=(
            "Detects git merge conflict markers (`<<<<<<<`, `=======`, "
            "`>>>>>>>`) in every tracked `*.md` / `*.markdown` file in the "
            "current git repo. Fails the run (exit 1) if any marker line is "
            "found. This is the belt for the procedural rule in "
            "docs/decisions/2026-10-14-bypass-gate-parallel-sessions.md "
            "Rule 2; that decision's Rule 1 is the operator-level "
            "`--no-consolidation-gate` parallel-session pre-condition. "
            "Trigger: the 2026-10-14 `fd9b61ed` commit landed 1.5K lines "
            "of conflict markers on main because a parallel session's "
            "stash was popped into a conflicting main tree. This hook "
            "would have caught those markers on the first run. "
            "See crackerjack.tools.no_conflict_markers."
        ),
    ),
    HookDefinition(
        name="check-ble001-justification",
        timeout=120,
        description=(
            "Fails when a newly added `noqa: BLE001` suppression (added "
            "lines of changed non-test Python files in `main...HEAD`) has "
            "no recognised justification: a `TICKET-<TEAM>-<N>` token or "
            "one of the contract names `cli_top_level`, "
            "`mcp_tool_handler`, `tui_handler`, `health_probe`, "
            "`background_task`. Pre-existing suppressions are ignored; "
            "exits 0 quietly when `main` is not resolvable. "
            "See crackerjack.tools.check_ble001_justification."
        ),
    ),
]

COMPREHENSIVE_HOOKS = [
    HookDefinition(
        name="ty",
        command=[],
        timeout=120,
        stage=HookStage.COMPREHENSIVE,
        auto_run=False,
        security_level=SecurityLevel.HIGH,
        accepts_file_paths=True,
        description=(
            "Primary type checker. Active by default via "
            "settings.hooks.enable_ty; the runnable entry is appended by "
            "_build_opt_in_type_hooks(), so this entry stays auto_run=False."
        ),
    ),
    HookDefinition(
        name="ty-ignore-syntax",
        command=[],
        timeout=60,
        stage=HookStage.COMPREHENSIVE,
        auto_run=False,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=False,
        description=(
            "Reject bare `# type: ignore` and mypy/ruff-syntax "
            "`# type: ignore[<code>]` directives (ty does not interpret them). "
            "On by default; turn off with "
            "`hooks.enable_ty_ignore_syntax: false`."
        ),
    ),
    HookDefinition(
        name="semgrep",
        command=[],
        timeout=480,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.CRITICAL,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="pyscn",
        command=[],
        timeout=300,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.HIGH,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="betterleaks",
        command=[],
        timeout=180,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.CRITICAL,
        disabled=False,
        description=(
            "Secrets detection (primary gate — requires the betterleaks Go binary "
            "from https://github.com/betterleaks/betterleaks on PATH)"
        ),
    ),
    HookDefinition(
        name="gitleaks",
        command=[],
        timeout=180,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.CRITICAL,
        disabled=True,
        description=(
            "Secrets detection (FALLBACK: only enable if betterleaks is unavailable; "
            "see betterleaks entry for the install-then-activate flow)"
        ),
    ),
    HookDefinition(
        name="refurb",
        command=[],
        timeout=1800,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
        scans_own_target=True,
    ),
    HookDefinition(
        name="creosote",
        command=[],
        timeout=600,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.HIGH,
    ),
    HookDefinition(
        name="complexipy",
        command=[],
        timeout=900,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=True,
        run_schedule="weekly",
        disabled=True,
        description=(
            "Cognitive complexity analysis (DISABLED 2026-06-29 — too slow at "
            "~10 min vs pyscn's ~60s; pyscn handles cyclomatic complexity in "
            "comp hooks via JSON output. Cognitive signal not load-bearing.)"
        ),
    ),
    HookDefinition(
        name="cohesion",
        command=[],
        timeout=300,
        stage=HookStage.COMPREHENSIVE,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=False,
        description="Class cohesion measurement (GPL-3.0, CLI-only invocation)",
    ),
    HookDefinition(
        name="pymetrica",
        command=[],
        timeout=1200,
        stage=HookStage.COMPREHENSIVE,
        security_level=SecurityLevel.MEDIUM,
        accepts_file_paths=False,
        description="Halstead Volume, Primitive Obsession, Instability, Maintainability Cost",
    ),
    HookDefinition(
        name="check-jsonschema",
        command=[],
        timeout=180,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.HIGH,
        accepts_file_paths=True,
    ),
    HookDefinition(
        name="linkcheckmd",
        command=[],
        timeout=300,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=False,
        description="Comprehensive link validation (local + external URLs)",
    ),
    HookDefinition(
        name="lychee",
        command=[],
        timeout=300,
        stage=HookStage.COMPREHENSIVE,
        auto_run=True,
        security_level=SecurityLevel.LOW,
        accepts_file_paths=False,
        description="Comprehensive async link checker (Markdown, HTML, reStructuredText, text files with URLs)",
    ),
]


def _build_opt_in_type_hooks() -> list[HookDefinition]:

    optional_hooks: list[HookDefinition] = []

    with suppress(Exception):
        from crackerjack.config import CrackerjackSettings, load_settings

        settings = load_settings(CrackerjackSettings)
        adapter_timeouts = getattr(settings, "adapter_timeouts", None)

        if getattr(settings.hooks, "enable_pyrefly", False):
            optional_hooks.append(
                HookDefinition(
                    name="pyrefly",
                    command=[],
                    timeout=getattr(adapter_timeouts, "pyrefly_timeout", 120),
                    stage=HookStage.COMPREHENSIVE,
                    auto_run=True,
                    security_level=SecurityLevel.HIGH,
                    accepts_file_paths=True,
                    description="Opt-in Pyrefly type checking",
                )
            )

        if getattr(settings.hooks, "enable_ty", False):
            optional_hooks.append(
                HookDefinition(
                    name="ty",
                    command=[],
                    timeout=getattr(adapter_timeouts, "ty_timeout", 120),
                    stage=HookStage.COMPREHENSIVE,
                    auto_run=True,
                    security_level=SecurityLevel.HIGH,
                    accepts_file_paths=True,
                    description="Primary ty type checking (default-on)",
                )
            )

        if getattr(settings.hooks, "enable_ty_ignore_syntax", False):
            optional_hooks.append(
                HookDefinition(
                    name="ty-ignore-syntax",
                    command=[],
                    timeout=60,
                    stage=HookStage.COMPREHENSIVE,
                    auto_run=True,
                    security_level=SecurityLevel.MEDIUM,
                    accepts_file_paths=False,
                    description=(
                        "Reject bare `# type: ignore` and mypy/ruff-syntax "
                        "directives (enforces the ty: ignore policy). "
                        "On by default; turn off with "
                        "`hooks.enable_ty_ignore_syntax: false`."
                    ),
                )
            )

    return optional_hooks


def _build_comprehensive_hooks() -> list[HookDefinition]:
    hooks = COMPREHENSIVE_HOOKS.copy()
    hooks.extend(_build_opt_in_type_hooks())

    hooks = [h for h in hooks if h.auto_run and not h.disabled]
    return hooks


FAST_STRATEGY = HookStrategy(
    name="fast",
    hooks=FAST_HOOKS,
    timeout=300,
    retry_policy=RetryPolicy.NONE,
    parallel=True,
    max_workers=6,
)


COMPREHENSIVE_STRATEGY = HookStrategy(
    name="comprehensive",
    hooks=[h for h in COMPREHENSIVE_HOOKS if h.auto_run and not h.disabled],
    timeout=1800,
    retry_policy=RetryPolicy.NONE,
    parallel=True,
    max_workers=6,
)


def _update_hook_timeouts_from_settings(hooks: list[HookDefinition]) -> None:
    with suppress(Exception):
        from crackerjack.config import CrackerjackSettings, load_settings

        settings = load_settings(CrackerjackSettings)

        for hook in hooks:
            # Schema uses snake_case field names; hook names use kebab-case
            # (e.g. ``check-jsonschema``). Try both forms so operators can
            # set either ``check_jsonschema_timeout`` or
            # ``check-jsonschema_timeout`` and have it take effect.
            candidates = [hook.name, hook.name.replace("-", "_")]
            for candidate in candidates:
                attr = f"{candidate}_timeout"
                if hasattr(settings.adapter_timeouts, attr):
                    hook.timeout = getattr(settings.adapter_timeouts, attr)
                    break


class HookConfigLoader:
    @staticmethod
    def load_strategy(name: str, _: Path | None = None) -> HookStrategy:
        if name == "fast":
            _update_hook_timeouts_from_settings(FAST_HOOKS)
            return FAST_STRATEGY
        if name == "comprehensive":
            hooks = _build_comprehensive_hooks()
            _update_hook_timeouts_from_settings(hooks)
            return HookStrategy(
                name="comprehensive",
                hooks=hooks,
                timeout=1800,
                retry_policy=RetryPolicy.NONE,
                parallel=True,
                max_workers=6,
            )
        msg = f"Unknown hook strategy: {name}"
        raise ValueError(msg)
