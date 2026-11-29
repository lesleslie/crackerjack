import asyncio
import json
import logging
import typing as t
import uuid
from pathlib import Path

from crackerjack.config import CrackerjackSettings
from crackerjack.core.workflow_orchestrator import WorkflowPipeline
from crackerjack.mcp.context import (
    MCPServerContext,
    get_context_or_none,
    resolve_project_directory,
)
from crackerjack.mcp.rate_limiter import RateLimitMiddleware
from crackerjack.services.input_validator import (
    SecureInputValidator,
    get_input_validator,
)

from .progress_tools import _update_progress

logger = logging.getLogger(__name__)


async def create_task_with_subagent(
    description: str,
    prompt: str,
    subagent_type: str,
) -> dict[str, t.Any]:
    try:
        validator = get_input_validator()

        desc_result = validator.validate_command_args(description)
        if not desc_result.valid:
            return {
                "success": False,
                "error": f"Invalid description: {desc_result.error_message}",
                "validation_type": desc_result.validation_type,
            }

        prompt_result = validator.validate_command_args(prompt)
        if not prompt_result.valid:
            return {
                "success": False,
                "error": f"Invalid prompt: {prompt_result.error_message}",
                "validation_type": prompt_result.validation_type,
            }

        subagent_result = validator.sanitizer.sanitize_string(
            subagent_type,
            max_length=100,
            strict_alphanumeric=True,
        )
        if not subagent_result.valid:
            return {
                "success": False,
                "error": f"Invalid subagent_type: {subagent_result.error_message}",
                "validation_type": subagent_result.validation_type,
            }

        sanitized_description = desc_result.sanitized_value or description
        sanitized_prompt = prompt_result.sanitized_value or prompt
        sanitized_subagent = subagent_result.sanitized_value

        return {
            "success": True,
            "description": sanitized_description,
            "prompt": sanitized_prompt,
            "subagent_type": sanitized_subagent,
            "result": f"Task would be executed by {sanitized_subagent}: {sanitized_prompt[:100]}...",
            "agent_type": "user"
            if sanitized_subagent
            not in ("general-purpose", "statusline-setup", "output-style-setup")
            else "system",
        }

    except Exception as e:
        return {
            "success": False,
            "error": f"Task creation failed: {e}",
            "description": description,
            "subagent_type": subagent_type,
        }


async def _validate_stage_request(
    context: MCPServerContext | None,
    rate_limiter: RateLimitMiddleware | None,
) -> str | None:
    if not context:
        return '{"error": "Server context not available", "success": false}'

    if rate_limiter and hasattr(rate_limiter, "check_request_allowed"):
        allowed, details = await rate_limiter.check_request_allowed()
        if not allowed:
            return f'{{"error": "Rate limit exceeded: {details.get("reason", "unknown")}", "success": false}}'
    return None


class StageRequestError(ValueError):
    """The stage request could not be parsed.

    The argument validators used to return the stage name and the error
    message as the same type -- both ``str`` -- so a caller could not
    tell an accepted request from a rejected one. The happy path in
    ``_parse_stage_args`` was therefore unreachable: every valid request
    was answered with the bare stage name and the extra keyword
    arguments were never read.

    Raising keeps the two outcomes apart. ``_parse_stage_args`` catches
    this and turns it into the JSON error the tool returns.
    """


def _parse_stage_args(args: str, kwargs: str) -> tuple[str, dict[str, t.Any]] | str:
    """Parse the stage selector and the extra keyword arguments.

    Returns ``(stage, extra_kwargs)`` when the request is accepted, or a
    JSON error string when it is not.
    """
    try:
        validator = get_input_validator()

        stage = _validate_stage_argument(validator, args)
        extra_kwargs = _validate_kwargs_argument(validator, kwargs)

        return stage, extra_kwargs

    except StageRequestError as e:
        # json.dumps, not an f-string: the sanitizer's message can carry
        # a quote, and an interpolated one would emit invalid JSON.
        return json.dumps({"error": str(e), "success": False})
    except Exception as e:
        return json.dumps(
            {"error": f"Stage argument parsing failed: {e}", "success": False},
        )


def _validate_stage_argument(validator: SecureInputValidator, args: str) -> str:
    """Return the validated stage name.

    Raises :class:`StageRequestError` when the argument is not one of
    the runnable stages.
    """
    stage_result = validator.sanitizer.sanitize_string(
        args.strip(),
        max_length=50,
        strict_alphanumeric=True,
    )
    if not stage_result.valid:
        msg = f"Invalid stage argument: {stage_result.error_message}"
        raise StageRequestError(msg)

    stage: str = str(stage_result.sanitized_value).lower()
    valid_stages = {"fast", "comprehensive", "tests", "cleaning", "init"}

    if stage not in valid_stages:
        msg = f"Invalid stage: {stage}. Valid stages: {valid_stages}"
        raise StageRequestError(msg)

    return stage


def _validate_kwargs_argument(
    validator: SecureInputValidator,
    kwargs: str,
) -> dict[str, t.Any]:
    """Return the validated extra keyword arguments.

    Raises :class:`StageRequestError` when the payload is not a JSON
    object.
    """
    if not kwargs.strip():
        return {}

    kwargs_result = validator.validate_json_payload(kwargs.strip())
    if not kwargs_result.valid:
        msg = f"Invalid JSON in kwargs: {kwargs_result.error_message}"
        raise StageRequestError(msg)

    extra_kwargs = kwargs_result.sanitized_value

    if not isinstance(extra_kwargs, dict):
        msg = f"kwargs must be a JSON object, got {type(extra_kwargs).__name__}"
        raise StageRequestError(msg)

    return extra_kwargs


def _configure_stage_options(
    stage: str,
    project_root: Path | None = None,
) -> CrackerjackSettings:
    from crackerjack.config import load_settings, load_settings_for_project

    if project_root is not None:
        # The stage runs against another project, so the settings have
        # to be anchored there -- the one-pass CWD load would read the
        # *server's* project instead.
        base_settings = load_settings_for_project(project_root, CrackerjackSettings)
    else:
        base_settings = load_settings(CrackerjackSettings)

    settings_dict = base_settings.model_dump()

    if stage in {"fast", "comprehensive"}:
        settings_dict["skip_hooks"] = False
    elif stage == "tests":
        settings_dict["run_tests"] = True
    elif stage == "cleaning":
        settings_dict["clean"] = True
    elif stage == "init":
        settings_dict["skip_hooks"] = True

    return CrackerjackSettings(**settings_dict)


async def _execute_stage(
    orchestrator: WorkflowPipeline,
    stage: str,
    settings: CrackerjackSettings,
) -> bool:
    adapted_options = _adapt_settings_to_protocol(settings)

    if stage == "fast":
        return await orchestrator.run_fast_hooks_only(adapted_options)
    if stage == "comprehensive":
        return await orchestrator.run_comprehensive_hooks_only(adapted_options)
    if stage == "tests":
        return orchestrator.run_testing_phase(adapted_options)
    if stage == "cleaning":
        return orchestrator.run_cleaning_phase(adapted_options)
    return False


def _adapt_settings_to_protocol(settings: CrackerjackSettings) -> t.Any:
    return _AdaptedOptions(settings)


class _AdaptedOptions:
    def __init__(self, settings: CrackerjackSettings) -> None:
        self.settings = settings

    @property
    def commit(self) -> bool:
        return self.settings.git.commit

    @property
    def create_pr(self) -> bool:
        return self.settings.git.create_pr

    @property
    def interactive(self) -> bool:
        return self.settings.execution.interactive

    @property
    def no_config_updates(self) -> bool:
        return self.settings.execution.no_config_updates

    @property
    def verbose(self) -> bool:
        return self.settings.console.verbose

    @property
    def async_mode(self) -> bool:
        return self.settings.execution.async_mode

    @property
    def test(self) -> bool:
        return self.settings.testing.test

    @property
    def benchmark(self) -> bool:
        return self.settings.testing.benchmark

    @property
    def test_workers(self) -> int:
        return self.settings.testing.test_workers

    @property
    def test_timeout(self) -> int:
        return self.settings.testing.test_timeout

    @property
    def publish(self) -> t.Any | None:
        return self.settings.publishing.publish

    @property
    def bump(self) -> t.Any | None:
        return self.settings.publishing.bump

    @property
    def all(self) -> t.Any | None:
        return self.settings.publishing.all

    @property
    def no_git_tags(self) -> bool:
        return self.settings.publishing.no_git_tags

    @property
    def skip_version_check(self) -> bool:
        return self.settings.publishing.skip_version_check

    @property
    def ai_agent(self) -> bool:
        return self.settings.ai.ai_agent

    @property
    def start_mcp_server(self) -> bool:
        return self.settings.ai.start_mcp_server

    @property
    def skip_hooks(self) -> bool:
        return self.settings.hooks.skip_hooks

    @property
    def experimental_hooks(self) -> bool:
        return self.settings.hooks.experimental_hooks

    @property
    def enable_pyrefly(self) -> bool:
        return self.settings.hooks.enable_pyrefly

    @property
    def enable_ty(self) -> bool:
        return self.settings.hooks.enable_ty

    @property
    def clean(self) -> bool:
        return self.settings.cleaning.clean

    @property
    def track_progress(self) -> bool:
        return self.settings.progress.track_progress

    @property
    def cleanup(self) -> t.Any | None:
        return None

    @property
    def cleanup_pypi(self) -> bool:
        return False

    @property
    def coverage(self) -> bool:
        return self.settings.testing.coverage

    @property
    def keep_releases(self) -> int:
        return 10

    @property
    def fast(self) -> bool:
        return False


from crackerjack.services.filesystem import FileSystemService
from crackerjack.services.git import GitService
from crackerjack.services.initialization import InitializationService


def _execute_init_stage(orchestrator: WorkflowPipeline) -> bool:
    try:
        from pathlib import Path

        pkg_path = orchestrator.pkg_path

        from rich.console import Console

        console = Console()

        filesystem = FileSystemService()
        git_service = GitService(pkg_path)

        init_service = InitializationService(console, filesystem, git_service, pkg_path)

        results = init_service.initialize_project_full(target_path=Path.cwd())

        success_result: bool = bool(results.get("success", False))
        return success_result

    except Exception as e:
        if hasattr(orchestrator, "console"):
            orchestrator.console.print(f"[red]❌[/red] Initialization failed: {e}")
        return False


async def execute_crackerjack_stage(
    stage: str,
    kwargs: dict[str, t.Any],
) -> dict[str, t.Any]:
    """Start one named stage as a background job.

    The stage runs in its own task so a long stage -- the test phase can
    take minutes -- does not have to finish inside one MCP call. The
    returned job id is the handle ``crackerjack_get_job_progress`` reads.

    Returns the job envelope; the stage's own outcome is reported
    through the progress file.
    """
    job_id = uuid.uuid4().hex
    context = get_context_or_none()

    _update_progress(
        job_id,
        {
            "status": "started",
            "type": stage,
            "message": f"Stage {stage} started",
        },
        context,
        1,
        1,
        0,
        stage,
        0,
        f"Stage {stage} started",
    )

    asyncio.create_task(_run_stage_in_background(job_id, stage, kwargs, context))

    return {
        "job_id": job_id,
        "status": "running",
        "stage": stage,
        "message": (
            f"Stage {stage} started. Use "
            "crackerjack_get_job_progress(job_id) to monitor progress."
        ),
    }


async def _run_stage_in_background(
    job_id: str,
    stage: str,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> None:
    try:
        result = await _execute_stage_job(job_id, stage, kwargs, context)
        status = result.get("status", "completed")
        # The progress record keeps a summary, not the internals: the
        # stage's own outcome goes in the message, and the detail stays
        # in the server log.
        detail = str(result.get("error") or f"Stage {stage} {status}")
        _update_progress(
            job_id,
            {
                "status": status,
                "type": stage,
                "message": detail,
                "final": True,
            },
            context,
            1,
            1,
            100,
            stage,
            100,
            detail,
        )
    except Exception:
        # The detail stays in the server log. The progress record is
        # readable by the MCP client, so it carries a fixed summary and
        # the job id -- enough to correlate with the log -- rather than
        # the text of an exception the server did not write.
        logger.exception("Stage %s failed for job %s", stage, job_id)
        summary = f"Stage {stage} failed; see the server log for job {job_id}"

        _update_progress(
            job_id,
            {
                "status": "failed",
                "type": stage,
                "error": summary,
                "job_id": job_id,
                "final": True,
            },
            context,
            1,
            1,
            -1,
            stage,
            -1,
            summary,
        )


def _resolve_project_root(working_dir: str, context: t.Any) -> Path:
    """Resolve the working directory inside the server's project.

    The quality gates mutate files, so the client must not be able to
    aim them at an arbitrary directory. See
    ``crackerjack.mcp.context.resolve_project_directory``.
    """
    if context is not None:
        return context.resolve_project_path(working_dir)
    return resolve_project_directory(Path.cwd(), working_dir)


async def _execute_stage_job(
    job_id: str,
    stage: str,
    kwargs: dict[str, t.Any],
    context: t.Any,
) -> dict[str, t.Any]:
    working_dir = kwargs.get("working_directory", ".")

    try:
        project_root = _resolve_project_root(working_dir, context)
    except ValueError as e:
        return {
            "status": "failed",
            "stage": stage,
            "job_id": job_id,
            "error": str(e),
        }

    if not project_root.is_dir():
        return {
            "status": "failed",
            "stage": stage,
            "job_id": job_id,
            "error": f"Working directory does not exist: {working_dir}",
        }

    _update_progress(
        job_id,
        {
            "type": stage,
            "status": "running",
            "message": f"Running stage {stage}",
        },
        context,
    )

    settings = _configure_stage_options(stage, project_root)
    orchestrator = WorkflowPipeline(pkg_path=project_root)

    if stage == "init":
        success = _execute_init_stage(orchestrator)
    else:
        success = await _execute_stage(orchestrator, stage, settings)

    return {
        "status": "completed" if success else "failed",
        "stage": stage,
        "success": success,
        "job_id": job_id,
        "working_directory": str(project_root),
    }


def register_core_tools(mcp_app: t.Any) -> None:
    @mcp_app.tool(name="crackerjack_run_stage")
    async def run_crackerjack_stage(args: str, kwargs: str) -> str:
        """Run a named Crackerjack quality stage through the MCP server.

        Starts the stage as a background job and returns its job id, so a
        long stage -- the test phase can take minutes -- does not have to
        finish inside a single MCP call. Poll
        ``crackerjack_get_job_progress`` with the returned id for the
        status, the stage and the result.

        Parameters
        ----------
        args
            Stage selector: one of ``fast``, ``comprehensive``, ``tests``,
            ``cleaning`` or ``init``.
        kwargs
            JSON object string of extra keyword arguments for the stage.
            ``working_directory`` selects the project to run in and
            defaults to the server's working directory.

        Returns
        -------
        str
            JSON string carrying ``job_id``, ``status`` and ``stage``, or
            an ``error`` when the request was not accepted.
        """
        context = get_context_or_none()
        rate_limiter = context.rate_limiter if context else None

        validation_error = await _validate_stage_request(context, rate_limiter)
        if validation_error:
            return validation_error

        parsed = _parse_stage_args(args, kwargs)
        if isinstance(parsed, str):
            return parsed
        stage, extra_kwargs = parsed

        job = await execute_crackerjack_stage(stage, extra_kwargs)
        return json.dumps(job, indent=2)


def _get_error_patterns() -> list[tuple[str, str]]:
    return [
        ("type_error", r"TypeError: | type object .* has no attribute"),
        ("import_error", r"ImportError: | ModuleNotFoundError: "),
        ("attribute_error", r"AttributeError: "),
        ("syntax_error", r"SyntaxError: | invalid syntax"),
        ("test_failure", r"FAILED | AssertionError: "),
        ("hook_failure", r"hook .* failed"),
    ]


def _get_error_suggestion(error_type: str) -> str:
    suggestions = {
        "type_error": "Check type annotations and ensure proper imports",
        "import_error": "Verify module exists and is properly installed",
        "test_failure": "Review test assertions and expected behavior",
        "hook_failure": "Run hooks individually to identify specific failures",
    }
    return suggestions.get(error_type) or "No specific suggestion available"


def _detect_errors_and_suggestions(
    text: str,
    include_suggestions: bool,
) -> tuple[list[str], list[str]]:
    import re

    detected_errors: list[str] = []
    suggestions: list[str] = []

    for error_type, pattern in _get_error_patterns():
        if re.search(pattern, text, re.IGNORECASE):
            detected_errors.append(error_type)
            if include_suggestions:
                suggestions.append(_get_error_suggestion(error_type))

    return detected_errors, suggestions
