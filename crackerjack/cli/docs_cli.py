from __future__ import annotations

import asyncio
import errno
import json
import os
import shutil
import stat
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

import typer
from rich.console import Console
from rich.markup import escape

from crackerjack.documentation.docstring_enricher import (
    DocstringEnricher,
    check_docs_quality,
)
from crackerjack.documentation.zensical_config import (
    ZENSICAL_CONFIG_NAMES,
    find_zensical_config,
)
from crackerjack.models.protocols import SecurityServiceProtocol
from crackerjack.services.frontmatter_validator import (
    FrontmatterValidationError,
    FrontmatterValidator,
)
from crackerjack.services.input_validator import SecureInputValidator
from crackerjack.utils.path_redaction import redact_path

app = typer.Typer(
    name="docs", help="Documentation management commands.", no_args_is_help=True
)
console = Console()

# Creating the scaffold without following a symlink needs POSIX directory
# descriptors, O_NOFOLLOW and O_DIRECTORY. This package is POSIX-only (see
# the classifiers in pyproject.toml), so a platform without them fails
# closed rather than falling back to a check-then-write that can be raced.
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_O_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_SUPPORTS_SAFE_CREATE = (
    os.open in getattr(os, "supports_dir_fd", set())
    and _O_NOFOLLOW != 0
    and _O_DIRECTORY != 0
)


def _resolve_repo_root(value: Path | None) -> Path:
    from crackerjack.tools._git_utils import get_git_root

    if value is not None:
        return value
    detected = get_git_root()
    if detected is None:
        raise typer.BadParameter("not in a git repository; pass --repo-root to specify")
    return detected


_ZENSICAL_TOML_TEMPLATE = """\
[project]
site_name = "{name}"
site_description = "Documentation for {name}"
site_author = ""

[[project.nav]]
Home = "index.md"

[[project.nav]]
"API Reference" = "api/"
"""

_INDEX_MD_TEMPLATE = """\
# {name}

Documentation for {name}.
"""

_API_INDEX_MD_TEMPLATE = """\
# API Reference

Generated API reference for {name}.
"""


def _sanitized_project_name(raw: str) -> str | None:
    """Return *raw* if it is safe to write into generated files, else None.

    The project name comes from the repository's own pyproject.toml and is
    interpolated into a TOML config and into Markdown, so it is validated
    rather than trusted. The validator rejects anything carrying a quote,
    a backslash or whitespace, so a name that passes cannot break out of
    the TOML string it lands in.
    """
    result = SecureInputValidator().validate_project_name(raw)
    if result.valid and result.sanitized_value:
        return str(result.sanitized_value)
    return None


def _project_name(path: Path) -> str:
    """Return the project's name, safe to write into generated files."""
    raw = path.name
    pyproject = path / "pyproject.toml"
    if pyproject.exists():
        import tomllib
        from contextlib import suppress

        with suppress(Exception), pyproject.open("rb") as f:
            candidate = tomllib.load(f).get("project", {}).get("name", path.name)
            raw = candidate if isinstance(candidate, str) else path.name
    sanitized = _sanitized_project_name(raw)
    if sanitized is not None:
        return sanitized
    fallback = _sanitized_project_name(path.name)
    if fallback is not None:
        console.print(
            f"[yellow]Project name {escape(repr(raw))} is not a usable site "
            f"name; using {escape(repr(fallback))} instead.[/yellow]"
        )
        return fallback
    console.print(
        f"[yellow]Project name {escape(repr(raw))} is not a usable site "
        "name; using 'project' instead.[/yellow]"
    )
    return "project"


def _resolve_security_service() -> SecurityServiceProtocol:
    """Return the security service, resolved through its protocol.

    The concrete class is imported here rather than at module scope, per
    the repository's protocol-based dependency injection rule.
    """
    from crackerjack.services.security import SecurityService

    return SecurityService()


def _safe_output(value: object, security: SecurityServiceProtocol | None = None) -> str:
    """Render a value for the terminal, safely.

    zensical echoes repository-controlled file names and source lines into
    its output, so it is untrusted. A source line can carry a credential,
    so the value is masked the way publish_manager masks subprocess
    output; Rich reads a bracketed sequence as a style tag, and a raw
    escape sequence would be handed straight to the terminal. Credentials
    are masked, control characters other than newline are dropped, and the
    markup is escaped, so the value is printed as text.

    The house masker blanks any run of 32 characters, so a commit hash in
    a build warning is masked along with a credential. That is the house
    behaviour and is left alone here; narrowing it is the operator's call.

    *security* lets a caller resolve the service once and reuse it, which
    matters when this runs per line of streamed output.
    """
    service = security if security is not None else _resolve_security_service()
    text = service.mask_tokens(str(value))
    text = "".join(
        character for character in text if character.isprintable() or character == "\n"
    )
    return escape(text)


class _SymlinkRefused(Exception):
    """A symlink was found where a scaffold file was expected."""

    def __init__(self, path: Path) -> None:
        super().__init__(str(path))
        self.path = path


class _UnsafePlatform(Exception):
    """The platform cannot create the scaffold without following a symlink."""


def _open_dir(path: Path, dir_fd: int | None = None, *, follow: bool = False) -> int:
    """Open a directory, refusing to follow a symlink in its last component."""
    flags = os.O_RDONLY | _O_DIRECTORY
    if not follow:
        flags |= _O_NOFOLLOW
    if dir_fd is None:
        return os.open(path, flags)
    return os.open(path, flags, dir_fd=dir_fd)


def _descend_dir(parent_fd: int, name: str) -> int:
    """Open the directory *name* under *parent_fd*, creating it if absent."""
    try:
        return _open_dir(Path(name), dir_fd=parent_fd)
    except FileNotFoundError:
        pass
    try:
        os.mkdir(name, 0o755, dir_fd=parent_fd)
    except FileExistsError:
        pass
    return _open_dir(Path(name), dir_fd=parent_fd)


def _is_symlink_at(name: str, dir_fd: int) -> bool:
    """Whether *name* under *dir_fd* is a symlink."""
    try:
        info = os.stat(name, dir_fd=dir_fd, follow_symlinks=False)
    except OSError:
        return False
    return stat.S_ISLNK(info.st_mode)


def _create_scaffold_file(root: Path, relative: Path, content: str) -> bool:
    """Create *relative* under *root* with *content*, atomically.

    Returns False when the file already exists.

    Every directory below *root* is opened O_DIRECTORY|O_NOFOLLOW and
    walked with a directory descriptor, and the file itself is created
    relative to the final descriptor with O_CREAT|O_EXCL|O_NOFOLLOW. A
    symlink substituted for the file or for any directory below the root
    therefore fails the operation instead of redirecting the write out of
    the repository, and there is no gap between a check and the write for
    a substitution to land in.
    """
    if not _SUPPORTS_SAFE_CREATE:
        raise _UnsafePlatform(
            "creating the docs scaffold without following symlinks needs "
            "POSIX directory descriptors, O_NOFOLLOW and O_DIRECTORY"
        )

    parent_fd = _open_dir(root, follow=True)
    walked: list[str] = []
    try:
        for part in relative.parent.parts:
            walked.append(part)
            try:
                child_fd = _descend_dir(parent_fd, part)
            except OSError as exc:
                # A symlinked directory is refused with ELOOP on Linux and
                # ENOTDIR on macOS; a path component that is a plain file
                # gives ENOTDIR too, and neither can receive the scaffold.
                if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise _SymlinkRefused(root / Path(*walked)) from exc
                raise
            os.close(parent_fd)
            parent_fd = child_fd

        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | _O_NOFOLLOW
        try:
            file_fd = os.open(relative.name, flags, 0o644, dir_fd=parent_fd)
        except FileExistsError:
            # An existing file is left alone; a symlink in its place is
            # refused, so the scaffold never adopts or writes through it.
            if _is_symlink_at(relative.name, parent_fd):
                raise _SymlinkRefused(root / relative) from None
            return False
        try:
            handle = os.fdopen(file_fd, "w", encoding="utf-8")
        except BaseException:
            # fdopen takes ownership of the descriptor only once it
            # succeeds, so a failure here would leak it. The close is
            # suppressed because fdopen may have closed it already, and
            # that error must not replace the original one. The file is
            # removed as well: the open above created it, and an empty
            # config left behind would stop init from running again.
            with suppress(OSError):
                os.close(file_fd)
            with suppress(OSError):
                os.unlink(relative.name, dir_fd=parent_fd)
            raise
        try:
            with handle:
                handle.write(content)
        except BaseException:
            with suppress(OSError):
                os.unlink(relative.name, dir_fd=parent_fd)
            raise
        return True
    finally:
        os.close(parent_fd)


def _resolve_zensical_binary() -> str:
    """Resolve the zensical executable to invoke, or exit with guidance.

    Prefer the executable installed alongside the running interpreter, so
    ``python -m crackerjack`` drives the zensical from its own environment
    rather than whichever one happens to be first on ``PATH``. zensical is a
    dev-group dependency, so a runtime install may not have it at all, and
    the sibling is only trusted when it is actually executable.
    """
    sibling = Path(sys.executable).parent / "zensical"
    if sibling.is_file() and os.access(sibling, os.X_OK):
        return str(sibling)
    if shutil.which("zensical"):
        return "zensical"
    console.print(
        "[red]zensical is not installed.[/red] "
        "Install it with: uv sync --group dev "
        "(or pip install 'zensical>=0.0.67')"
    )
    raise typer.Exit(1)


def _run_zensical(
    args: list[str], path: Path, *, capture_output: bool = True
) -> subprocess.CompletedProcess[str]:
    """Run a zensical subcommand with *path* as the working directory."""
    return subprocess.run(
        [_resolve_zensical_binary(), *args],
        cwd=path,
        capture_output=capture_output,
        text=True,
        check=False,
    )


def _zensical_failure_detail(
    args: list[str], result: subprocess.CompletedProcess[str]
) -> str:
    """Summarise a failed zensical run for the operator.

    zensical reports Python-level failures (a malformed markdown extension,
    a missing dependency) as a traceback on stderr. The exception is on the
    last line, so the tail carries the diagnosis and the head is import
    noise; the full traceback buries the one line the operator needs.

    The text comes from a subprocess, so it is untrusted and is made safe
    for the terminal here rather than at the print site, so that every
    caller inherits the protection.
    """
    output = (result.stderr or "").strip() or (result.stdout or "").strip()
    if not output:
        return f"zensical {' '.join(args)} exited {result.returncode} with no output"
    return _safe_output("\n".join(output.splitlines()[-15:]))


def _stream_zensical(args: list[str], path: Path) -> int:
    """Run a zensical subcommand, relaying its output safely to the terminal.

    The child's output is untrusted: zensical echoes source lines from the
    repository into its build warnings, so it is captured and re-emitted
    through the same sanitiser as the failure path rather than handed to
    the terminal directly. Returns the child's exit code.
    """
    # The service is resolved before the child starts: a failure here
    # would otherwise orphan an already-running zensical serve.
    security = _resolve_security_service()
    process = subprocess.Popen(
        [_resolve_zensical_binary(), *args],
        cwd=path,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    try:
        if process.stdout is not None:
            for line in process.stdout:
                console.print(_safe_output(line.rstrip("\n"), security))
    except KeyboardInterrupt:
        process.terminate()
        raise
    finally:
        process.wait()
    return process.returncode


def _require_zensical_config(path: Path) -> Path:
    """Return the config zensical will use, or exit with guidance.

    The returned path is absolute. The child process runs with *path* as
    its working directory, so a relative config path would be resolved
    against that directory instead of the one the command ran from.
    """
    config = find_zensical_config(path)
    if config is None:
        console.print(
            f"[red]No zensical config in {redact_path(path)}[/red]"
            " — run: crackerjack docs init"
        )
        raise typer.Exit(1)
    return config.resolve()


@app.command()
def init(
    path: Path = typer.Option(Path.cwd(), "--path", help="Repo root to scaffold"),
) -> None:
    existing = find_zensical_config(path)
    if existing is not None:
        console.print(
            f"[yellow]{existing.name} already exists at {redact_path(existing)}[/yellow]"
        )
        raise typer.Exit(0)
    # A name that is present but is not a regular file -- a directory,
    # say -- is not a config. Scaffolding around one would leave a
    # repository that `docs build` refuses while `docs init` keeps
    # reporting it as fine, so say what is in the way instead.
    for name in ZENSICAL_CONFIG_NAMES:
        occupied = path / name
        if occupied.exists():
            console.print(
                f"[red]{name} exists but is not a regular file[/red] — "
                "remove it or rename it, then run: crackerjack docs init"
            )
            raise typer.Exit(1)
    if not path.is_dir():
        console.print(f"[red]{redact_path(path)} is not a directory[/red]")
        raise typer.Exit(1)
    name = _project_name(path)
    pages_created: list[str] = []
    config_created = False
    try:
        # zensical's docs_dir defaults to "docs" and a missing one is
        # fatal (zensical/config.py), so scaffold the pages the nav points
        # at. A scaffold that cannot build is not a scaffold.
        for relative, template in (
            (Path("docs") / "index.md", _INDEX_MD_TEMPLATE),
            (Path("docs") / "api" / "index.md", _API_INDEX_MD_TEMPLATE),
        ):
            if _create_scaffold_file(path, relative, template.format(name=name)):
                pages_created.append(redact_path(path / relative))
        # The config is written last: it is what makes `init` refuse to run
        # again, so a scaffold that failed part way must not leave one
        # behind to strand the repository.
        config_created = _create_scaffold_file(
            path, Path("zensical.toml"), _ZENSICAL_TOML_TEMPLATE.format(name=name)
        )
    except _SymlinkRefused as exc:
        console.print(
            f"[red]refusing to scaffold through {redact_path(exc.path)}[/red]"
        )
        raise typer.Exit(1) from None
    except _UnsafePlatform as exc:
        console.print(f"[red]cannot scaffold safely here:[/red] {exc}")
        raise typer.Exit(1) from None

    created = (
        [redact_path(path / "zensical.toml")] if config_created else []
    ) + pages_created
    if created:
        console.print("[green]Created[/green] " + ", ".join(created))
    else:
        console.print("[green]Documentation scaffold already in place.[/green]")


@app.command()
def build(
    path: Path = typer.Option(
        Path.cwd(),
        "--path",
        help="Repo root with a zensical config (zensical.toml, mkdocs.yml or mkdocs.yaml)",
    ),
) -> None:
    config = _require_zensical_config(path)
    result = _run_zensical(["build", "-f", str(config)], path)
    if result.returncode != 0:
        console.print(
            f"[red]zensical build failed:[/red]\n"
            f"{_zensical_failure_detail(['build'], result)}"
        )
        raise typer.Exit(1)
    console.print("[green]Documentation built successfully.[/green]")


@app.command()
def serve(
    path: Path = typer.Option(
        Path.cwd(),
        "--path",
        help="Repo root with a zensical config (zensical.toml, mkdocs.yml or mkdocs.yaml)",
    ),
) -> None:
    config = _require_zensical_config(path)
    console.print("[cyan]Serving documentation — press Ctrl-C to stop.[/cyan]")
    try:
        returncode = _stream_zensical(["serve", "-f", str(config)], path)
    except KeyboardInterrupt:
        console.print("[green]Documentation server stopped.[/green]")
        raise typer.Exit(0) from None
    if returncode != 0:
        console.print(f"[red]zensical serve failed with exit code {returncode}[/red]")
        raise typer.Exit(1)
    console.print("[green]Documentation server stopped.[/green]")


@app.command()
def check(
    path: Path = typer.Option(Path.cwd(), "--path", help="Repo root to check"),
) -> None:
    result = check_docs_quality(path)
    pct = result.coverage_pct * 100
    console.print(
        f"Docstring coverage: {result.documented_apis}/{result.total_public_apis} "
        f"({pct:.1f}%)"
    )
    # The quality check already knows whether the repository holds a
    # config zensical would pick up, so a repository that has a
    # mkdocs.yml is not told to run init (which would refuse, because a
    # config is already there).
    if not result.zensical_config_present:
        console.print(
            "[red]No zensical config found — run: crackerjack docs init[/red]"
        )
        raise typer.Exit(1)
    console.print("[green]Docs check passed.[/green]")


@app.command(name="ai-fix")
def ai_fix(
    path: Path = typer.Option(Path.cwd(), "--path", help="Repo root to enrich"),
) -> None:
    enricher = DocstringEnricher()
    py_files = [f for f in path.rglob("*.py") if "__pycache__" not in str(f)]

    total_enriched = 0
    report_only: list[str] = []

    async def run() -> None:
        nonlocal total_enriched
        for py_file in py_files:
            result = await enricher.enrich(py_file)
            total_enriched += result.enriched
            report_only.extend(result.report_only)

    asyncio.run(run())

    console.print(f"[green]Enriched {total_enriched} docstrings.[/green]")
    if report_only:
        console.print(
            f"[yellow]Low-confidence (report only): {', '.join(report_only)}[/yellow]"
        )


@app.command()
def validate(
    *,
    strict: bool = typer.Option(False, "--strict", help="Treat warnings as errors."),
    store: str | None = typer.Option(
        None, "--store", help="Limit scan to a single store (e.g. docs/plans/)."
    ),
    validate_links: bool = typer.Option(
        True,
        "--validate-links",
        help="Cross-reference resolution is on by default; pass --no-validate-links to skip.",
    ),
    json_output: bool = typer.Option(
        False, "--json", help="Emit JSON instead of human-readable."
    ),
    repo_root: Path = typer.Option(
        None,
        "--repo-root",
        callback=_resolve_repo_root,
        help="Repo root to validate. Defaults to git toplevel of cwd.",
    ),
    allow_nonstandard: bool = typer.Option(
        True,
        "--allow-nonstandard/--strict-frontmatter",
        help=(
            "Tolerate non-standard content (default true). "
            "Use --strict-frontmatter to reject missing-frontmatter."
        ),
    ),
    vocab_path: Path | None = typer.Option(
        None,
        "--vocab-path",
        metavar="PATH",
        help=(
            "Override the topic vocabulary file location. Default: "
            "packaged oneiric vocabulary merged with "
            "docs/schemas/topic-vocabulary-v1.md under the repo root. "
            "Use this to point at a non-default location when you need "
            "to override the merged vocabulary (the most common symptom "
            "is VocabFileNotFoundError causing the run to exit non-zero)."
        ),
    ),
) -> None:
    if repo_root and not repo_root.is_dir():
        raise typer.BadParameter(f"{repo_root} is not a directory")

    validator = FrontmatterValidator(pkg_path=repo_root)
    try:
        result = validator.validate(
            strict=strict,
            allow_nonstandard=allow_nonstandard,
            validate_links=validate_links,
            store=store,
            vocab_path=vocab_path,
        )
    except FrontmatterValidationError as exc:
        if json_output:
            if exc.result is not None:
                payload = {
                    "success": exc.result.success,
                    "files_scanned": exc.result.files_scanned,
                    "errors": [e.__dict__ for e in exc.result.errors],
                    "warnings": [w.__dict__ for w in exc.result.warnings],
                    "error_count": exc.result.error_count,
                    "warning_count": exc.result.warning_count,
                    "duration_ms": exc.result.duration_ms,
                    "reason": exc.reason,
                }
            else:
                payload = {
                    "success": False,
                    "reason": exc.reason,
                }
            console.print(json.dumps(payload, indent=2))
        else:
            console.print(f"[red]validator failed:[/red] {exc}")
        raise typer.Exit(1) from exc

    if json_output:
        payload = {
            "success": result.success,
            "files_scanned": result.files_scanned,
            "errors": [e.__dict__ for e in result.errors],
            "warnings": [w.__dict__ for w in result.warnings],
            "error_count": result.error_count,
            "warning_count": result.warning_count,
            "duration_ms": result.duration_ms,
        }
        console.print(json.dumps(payload, indent=2))
    else:
        status = "[green]OK[/green]" if result.success else "[yellow]WARN[/yellow]"
        console.print(
            f"{status} {result.files_scanned} files scanned: "
            f"{result.error_count} errors, {result.warning_count} warnings "
            f"({result.duration_ms} ms)"
        )
        for issue in result.errors:
            console.print(
                f" [red]ERROR[/red] {redact_path(issue.file)}:{issue.line} "
                f"{issue.code}: {issue.message}"
            )
        for issue in result.warnings:
            console.print(
                f" [yellow]WARN[/yellow] {redact_path(issue.file)}:{issue.line} "
                f"{issue.code}: {issue.message}"
            )

    if not result.success or (strict and result.warning_count > 0):
        raise typer.Exit(1)


@app.command(name="check-mermaid")
def check_mermaid(
    repo_root: Path = typer.Option(
        None,
        "--repo-root",
        callback=_resolve_repo_root,
        help="Repo root to scan. Defaults to git toplevel of cwd.",
    ),
    json_output: bool = typer.Option(
        False, "--json", help="Emit JSON instead of human-readable output."
    ),
) -> None:
    """Validate every fenced ```mermaid block in the repo.

    Uses `mermaid.parse()` via Node.js (no Chrome/Puppeteer needed). Catches
    syntax errors like the 3 broken diagrams fixed in wave-8. The companion
    pytest test is `tests/unit/test_mermaid_renders.py`; this CLI is the
    developer-facing entry point that runs the same validator.
    """
    from crackerjack.services.mermaid_renderer import (
        find_broken_mermaid_blocks,
        print_errors,
    )

    errors = find_broken_mermaid_blocks(root=repo_root)
    if json_output:
        import json as _json

        console.print(
            _json.dumps(
                [{"file": e.relpath, "line": e.line, "error": e.error} for e in errors],
                indent=2,
            )
        )
    else:
        print_errors(errors)

    if errors:
        raise typer.Exit(1)
