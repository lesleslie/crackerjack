# The MCP server owns its context, and its run tools run

**Date:** 2026-11-28

## Context

Two tools on the crackerjack MCP server could not do anything, and both
failed silently.

### 1. The server context was never initialised

`MCPServerContext.initialize()` is what creates the progress directory,
the state manager, the error cache and the rate limiter. Nothing called
it. `_setup_server_context()` built the context and installed it with
`set_context()`; `MCPContextManager` — the async context manager whose
`__aenter__` calls `initialize()` and whose `__aexit__` calls
`shutdown()` — was defined and never used.

The consequences were all quiet:

| Missing | Effect |
|---|---|
| `progress_dir` | never created, so every progress write raised `FileNotFoundError` |
| `state_manager` | `crackerjack_session_management` answered "State manager not available" |
| `error_cache` | never built |
| `rate_limiter` | never built, so no request was ever rate limited |

The progress write is where the silence came from.
`_update_progress()` wraps the whole write in `try/except Exception` and
prints a warning — and `safe_print()` suppresses output whenever
`stdio_mode` is set, which it was, because `_setup_server_context()`
never passed the transport mode. So the write failed, the exception was
swallowed, and the warning went nowhere.

`crackerjack_execute` then handed back a job id that
`crackerjack_get_job_progress` could not find. Measured live over MCP
HTTP on 2026-11-28:

```
crackerjack_execute          -> {"job_id": "75b41521", "status": "running"}
crackerjack_get_job_progress -> {"error": "Job 75b41521 not found"}
```

and `/tmp/crackerjack-mcp-progress` did not exist.

### 2. `crackerjack_run_stage` ran nothing

Its body was a literal `return` of a Phase 2 error string:

```python
return '{"error": "Workflow orchestration removed in Phase 2 ...", "success": false}'
```

The MCP envelope reported `isError: false`, so a caller reading only the
envelope saw a *successful* call carrying a failure payload. The
helpers around it — `_parse_stage_args`, `_configure_stage_options`,
`_execute_stage`, `_execute_init_stage` — were never reached.

### 3. The argument parsers could not tell success from failure

`_validate_stage_argument()` returned the stage name on success and an
error JSON string on failure: **both `str`**. `_parse_stage_args()`
separated them with `isinstance(stage_validation, str)`, which is true
of both, so it returned the stage name as an error every time. The
happy path was unreachable and the extra keyword arguments were never
read. The repository's own tests documented this rather than asserting
it: *"the tuple branch is unreachable until the function is fixed"*.

## Decision rule

**1. The server owns its context for the lifetime of the server.**

`FastMCP(..., lifespan=_server_lifespan)` initialises the context on
startup and shuts it down on exit. The lifespan is the documented
FastMCP integration point (`lifespan=` on the constructor); the SDK
enters it once per server run and reuses the yielded state for every
session. This is the pattern session-buddy and mahavishnu already use.

A failed init must not take the server down. The lifespan logs the
failure and yields anyway: the tools that need the context report the
failure themselves, and `/health` keeps answering.

**2. The transport mode belongs in the context config.**

`MCPServerConfig.stdio_mode` now reflects the transport. In HTTP mode
the console is the server's log and must not be suppressed; in STDIO
mode stdout carries JSON-RPC frames, so the console is buffered away
from it (`Console(file=io.StringIO())`). The previous code built a
`Console` in both branches and threw away a `StringIO` it had just
created — dead code that left the STDIO path one refactor away from
corrupting the protocol stream.

**3. A stage is a background job, like the workflow.**

`crackerjack_run_stage` starts the stage in its own task and returns
its job id, so a long stage — the test phase can take minutes — does
not have to finish inside one MCP call. The job id is the handle
`crackerjack_get_job_progress` already reads. The two run tools now
have one shape: start a job, poll it.

**4. A parser raises; it does not return an error as a value.**

`StageRequestError` separates a rejected request from an accepted one.
`_parse_stage_args()` catches it and turns it into the JSON error the
tool returns, so the tool-facing contract is unchanged. The
alternative — returning an error string and a value as the same type —
is what made the happy path unreachable in the first place.

## What this does not change

The merge gate is still the CLI. `crackerjack run -v -f` is what the
fleet invokes, and prose that tells a model how to run the quality gates
still names the CLI. These tools are an additional path over MCP, not
a replacement for the gate. See
`mahavishnu/docs/decisions/2026-11-28-mcp-run-tools-are-not-callable.md`.

## Verification

- `tests/unit/mcp/test_run_path.py` — the lifespan creates the progress
  directory and the context components; a job id is findable once the
  context is live; the stage runs and the job is findable; the
  registered tool returns a job id rather than the stub.
- `tests/test_mcp_core_tools.py` — the parser tests now assert the
  tuple branch, and the validator tests assert the raise.

## Cross-references

- `crackerjack/mcp/context.py` — `initialize()`, `shutdown()`,
  `get_context_or_none()`.
- `crackerjack/mcp/server_core.py` — `_server_lifespan`,
  `_setup_server_context`.
- `crackerjack/mcp/tools/core_tools.py` — `execute_crackerjack_stage`,
  `StageRequestError`.
- `crackerjack/mcp/tools/progress_tools.py` — `_update_progress`,
  `_handle_get_job_progress`.
