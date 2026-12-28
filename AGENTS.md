---
status: active
role: canonical
date: 2026-07-17
last_reviewed: 2026-12-25
superseded_by:
blocks_on: []
topic: lifecycle
---

# Repository Guidelines

This file provides the canonical instructions for working in this repository.
It is host-neutral; `CLAUDE.md` is a pointer to this file for Claude Code, and
Qwen-specific legacy guidance remains in `QWEN.md` until a recorded retirement
decision says otherwise.

**Current Status: v0.97.3** — the released version of this package.

`scripts/stamp_version.py` rewrites that line from `pyproject.toml`, and the
release audit (`crackerjack/checks/release_audit.py`) checks it. If you
change one, change the other — a release moves them together.

## Quick Links

| Want to... | Go to... |
|-------------|----------|
| **Understand codebase** | [Project Overview](#project-overview) → [Critical Architectural Pattern](#critical-architectural-pattern-protocol-based-design) |
| **Start development** | [Most Common Commands](#most-common-commands) → Daily workflow, testing, server management |
| **Run quality checks** | [Quality Process](#quality-process) → Fast vs comprehensive hooks |
| **AI-assisted auto-fix** | [AI-Assisted Auto-Fix (Workflow Tool — not a shell command)](#ai-assisted-auto-fix-workflow-tool--not-a-shell-command) → Workflow script and knobs |
| **Verify architecture** | [Critical Architectural Pattern](#critical-architectural-pattern-protocol-based-design) → Protocol-based DI verification |

## Project Overview

**Crackerjack** is an opinionated Python project management tool unifying UV, Ruff, pytest, and quality tools into a single workflow with AI agent integration via MCP.

**Key Dependencies**: Python 3.13+, UV, pytest

**IMPORTANT**: Crackerjack does **NOT** use pre-commit.com hooks. It runs its own native tool orchestration system that integrates directly with git. When we say "hooks" in crackerjack, we mean **quality tools that run during our workflow** (ruff, pytest, codespell, etc.) - NOT pre-commit.com hooks.

## Project Structure & Module Organization

- Core runtime and CLI entrypoints live in `crackerjack/`; agent orchestration, prompts, and CLI commands sit in subpackages noted by their role.
- Automation helpers live in `scripts/`, with shared fixtures in `tests/conftest.py`.
- Documentation resides in `docs/`, `README.md`, and `AGENTS.md` (with `CLAUDE.md` as a pointer); additional examples are under `examples/`.
- Tests mirror the package layout in `tests/`.

## Core Features

- **🧠 Proactive Quality System**: ~42 MCP-registered tools for hookable quality enforcement
- **⚡ Autonomous Quality**: Intelligent auto-fixing with architectural planning
- **🛡️ Zero-Compromise Standards**: 100% test coverage target, complexity ≤15, security-first patterns
- **🔄 Learning System**: Skills tracking via session-buddy integration for agent recommendations
- **🌟 One Command Excellence**: From setup to PyPI publishing with unified workflow

**Philosophy**: If your code needs fixing after it's written, you're doing it wrong. We prevent problems through intelligent architecture and proactive patterns.

## Build, Test, and Development Commands

- `uv sync --group dev`: install runtime, testing, and MCP dependencies into the active environment.
- `python -m crackerjack run --help`: list available CLI entrypoints when adjusting invocation behavior. **Always invoke crackerjack via `python -m crackerjack …` from this repo's root, not `uv run crackerjack …`.** `uv run` activates `crackerjack/.venv` and shadows worktree edits with whatever's installed there, so in-tree changes (templates/, package data, fresh commits) won't be exercised. `python -m` adds CWD to `sys.path[0]`, so `crackerjack` resolves to the worktree package — that's the code you just edited.
- `/crackerjack:run --debug`: execute the end-to-end multi-agent workflow locally before running isolated modules.
- `uv run pytest --maxfail=1`: run the default test suite, stopping on the first failure during iteration.
- `uv run ruff check --fix && uv run ruff format`: apply lint fixes and enforce formatting, including import ordering.

## Most Common Commands

```bash
# Daily development (quality + tests) - RECOMMENDED
python -m crackerjack run --run-tests

# Quality checks only
python -m crackerjack run

# With tests (no AI)
python -m crackerjack run --run-tests

# Single test
pytest tests/test_file.py::TestClass::test_method -v

# Server management
python -m crackerjack start|stop|restart|status|health

# Full release
python -m crackerjack run --all patch
```

### AI-Assisted Auto-Fix (Workflow Tool — not a shell command)

The ai-fix-loop is invoked through Claude Code's `Workflow` tool, not
the shell. The script lives at `.claude/workflows/ai-fix-loop.js` and
runs `crackerjack run -v` itself, so there's no separate `crackerjack --ai-fix` flag.

Supported knobs (forwarded via `args`):

- `args.maxIterations` — cap on iterations (default 10; clamped to
  a minimum of 10 by the script)
- `args.initialIssueGuard` — abort if baseline issues exceed this
  (default 200)
- `args.auditLogPath` — JSONL output path (default
  `.crackerjack/audit/ai-fix-loop.jsonl`)

```js
// Example invocation (Workflow tool, NOT bash):
Workflow({
  scriptPath: '.claude/workflows/ai-fix-loop.js',
  args: { maxIterations: 10, initialIssueGuard: 200 }
})
```

For the design rationale and contract details, see the **AI Agent
System** section below.

## Role in the Bodai Trunk-Based Workflow

Crackerjack is the **stage-3 merge gate** in the Bodai ecosystem's
trunk-based agent-review dev workflow. The contract lives in the decision
record `~/Projects/mahavishnu/docs/decisions/2026-10-03-trunk-based-agent-review.md`.
The design spec that used to live at
`~/Projects/mahavishnu/docs/specs/2026-10-03-agent-reviewed-trunk-based-dev.md`
was archived — removed from the tree — in `133501a8c`.

When invoked from the workflow — the `mahavishnu_merge_to_main` MCP tool,
its SessionEnd hook, or `mahavishnu/core/merge_to_main.py::run_pipeline()`:

- The gate invocation is **`crackerjack run -v -f`**. NOT `-p`. The `-f`
  flag is **fast-only**: it *replaces* the comprehensive phase rather
  than adding to it, so a green fast gate says nothing about the
  comprehensive hooks. Run `crackerjack run -v -t` when a change
  touches them, the dependency set, or the test suite.
- **`-p` (publish) must never fire from the merge path.** `-p` would
  tag, version-bump, and push, which the workflow explicitly forbids
  at the merge stage. Publish is stage 7, owned by the human.
- A non-zero exit blocks the merge. The workflow is fail-closed.

Any change to `crackerjack run` semantics that could affect the gate
(verbosity contract, exit codes, default-flag drift, etc.) **must** be
reflected back into the mahavishnu spec and its decision doc
(`~/Projects/mahavishnu/docs/decisions/2026-10-03-trunk-based-agent-review.md`)
so the contract stays in sync.

## Critical Architectural Pattern: Protocol-Based Design

Crackerjack uses **protocol-based dependency injection** with constructor injection.

**THE MOST CRITICAL PATTERN**: Always import protocols, never concrete classes

```python
# ✅ GOLD STANDARD: Always import protocols
from crackerjack.models.protocols import Console, TestManagerProtocol


def __init__(
    self,
    console: Console,
    test_manager: TestManagerProtocol,
) -> None:
    """Constructor injection with protocol-based dependencies."""
    self.console = console
    self.test_manager = test_manager


# ❌ WRONG: Direct class imports
from crackerjack.managers.test_manager import TestManager
```

**CLI Handlers**: Use `@depends.inject()` decorator with `Inject[Protocol]` hints
**All other layers**: Constructor injection via `__init__`

**Verification**:

```bash
# Should return empty (all imports use protocols)
grep -r "from crackerjack" crackerjack/ --include="*.py" | grep -v protocols | grep -v __pycache__
```

## Critical Rules

### 1. NEVER MAKE UNAUTHORIZED CHANGES

- **ONLY** modify what is explicitly requested
- **NEVER** change unrelated code
- If you think something else needs changing, **ASK FIRST**

### 2. DEPENDENCY MANAGEMENT IS MANDATORY

- **ALWAYS** update `pyproject.toml` when adding imports
- **NEVER** add import statements without dependencies
- **VERIFY** all dependencies are declared

### 3. NO PLACEHOLDERS - EVER

- **NEVER** use "YOUR_API_KEY", "TODO", or dummy data
- **ALWAYS** use proper variable references or config
- If real values needed, **ASK** explicitly

### 4. QUESTION VS CODE REQUEST DISTINCTION

- **QUESTION** → Provide **ANSWER**, do NOT change code
- Only modify when explicitly requested ("change", "update", "modify", "fix")

### 5. NO ASSUMPTIONS OR GUESSING

- If information missing, **ASK**
- **NEVER** guess versions, APIs, or implementation details
- State clearly what information needed

### 6. SECURITY IS NON-NEGOTIABLE

- **NEVER** put API keys, secrets, or credentials in code
- **ALWAYS** use environment variables for sensitive data
- **ALWAYS** implement input validation and sanitization

### 7. PRESERVE FUNCTIONAL REQUIREMENTS

- **NEVER** change core functionality to "fix" errors
- Fix technical issue, not requirements
- If requirements problematic, **ASK** first

### 8. EVIDENCE-BASED RESPONSES

- When asked if something implemented, **SHOW CODE EVIDENCE**
- Format: `Looking at [filename] (lines X-Y): [code snippet]`
- **NEVER** guess or assume
- If unsure, **SAY SO** and offer to check

## Quality Process

**Workflow Order**:

1. **Fast Tools/Hooks** (~5s): formatting, basic checks → retry once if fail
2. **Full Test Suite**: collect ALL failures (don't stop on first)
3. **Comprehensive Tools/Hooks** (~30s): type checking, security, complexity → collect ALL issues
4. **AI Batch Fixing**: process all failures together (up to 10 iterations)

**Testing**: pytest with asyncio, 300s timeout, auto-detected workers via pytest-xdist
**Coverage**: Ratchet system targeting 100%, never decrease

## Coding Style & Naming Conventions

- Target Python 3.13 with 4-space indentation; annotate public functions and complex helpers with explicit types.
- Keep identifiers concise yet descriptive, using `*Agent` suffixes for agent classes and `test_<feature>.py` naming for tests.
- Respect Ruff complexity guidance (≤15) and rely on `ruff check` to guard style, security, and dead code concerns.

## Testing Guidelines

- Prefer `pytest` fixtures from `tests/conftest.py` and reuse documentation assets from `docs/` when validating rendered output.
- Work toward 100% milestone; consult `coverage.json` or `htmlcov/index.html` after changes. The ratchet enforces "never decrease" against the stored baseline. See [COVERAGE_POLICY.md](docs/reference/COVERAGE_POLICY.md).
- Use markers `chaos`, `ai_generated`, and `breakthrough` to isolate expensive suites; document new fixtures and markers alongside the relevant tests.

## Plan Authoring

Plans live in `docs/plans/YYYY-MM-DD-<feature-name>.md` and follow
[`docs/plans/TEMPLATE.md`](docs/plans/TEMPLATE.md).

Every phase deliverable must include an **Integration Contract** block —
*Triggered from*, *Returns to / updates*, *Demonstrable by*, *Rollback
signal*, *Observability added* — even if it says "no wiring required
(rationale: …)". A deliverable nobody can point a command at is a
deliverable nobody will notice is missing.

Regenerate the plan index after adding a plan:

```bash
python -m crackerjack.tools.plan_index_sync
```

**Do not follow the sibling repo's plan template.** `~/Projects/mahavishnu/docs/plans/TEMPLATE.md`
carries requirements-traceability machinery (`scripts/audit_requirements.py`,
`requirements:` frontmatter, `REQ-NNN` IDs) that crackerjack does not have.
Crackerjack's own template is the one that applies.

## Test Parallelization

Crackerjack uses **pytest-xdist** for intelligent parallel execution:

- `test_workers: 0` (default) → Auto-detect via pytest-xdist
- `test_workers: 1` → Sequential execution (no parallelization)
- `test_workers: N` (N > 1) → Explicit worker count
- `test_workers: -N` (N < 0) → Fractional (e.g., -2 = half cores)

**Safety**: Memory-based limiting (2GB per worker minimum), benchmark auto-skip

**Performance**: 3-4x faster on 8-core systems

## Phase Parallelization

Tests and comprehensive hooks run concurrently by default. Disable with `--no-parallel-phases`:

```bash
python -m crackerjack run --enable-parallel-phases --run-tests -c
```

## AI Agent System

The internal 12-agent auto-fix system (`--ai-fix`) and its session-buddy
skill-tracking integration have been removed. The replacement is an
external `Workflow`-tool loop (`.claude/workflows/ai-fix-loop.js`) that
runs `crackerjack run -v`, dispatches residual issues to a fix agent,
re-verifies, and repeats with SHA-anchored stash snapshots, rollback on
regression, a JSONL audit trail, and best-effort Akosha logging.

For the design rationale and contract details, see:

- `docs/plans/2026-08-06-ai-fix-external-loop.md` (the
  implementation plan; 9 tasks, all completed)

## High-Performance Rust Integration

Ultra-fast static analysis with seamless Python integration:

- **🦅 Skylos** and **🔍 Zuban** are not registered as hooks. Type checking runs through `ty` in the comprehensive stage; no dead-code hook runs
- **🚀 Performance**: Rust-backed tools keep the comprehensive stage fast

**Benefits**: Comprehensive hooks complete faster with Rust-backed tools; AI agents get lower-latency type and dead-code feedback.

## Skills Tracking Integration

Session-buddy skill-tracking for the removed 12-agent system is no
longer active. The replacement external loop ships best-effort
fix-outcome memory to Akosha via `generate_embedding` → `store_memory`
on each successful iteration; see
`docs/plans/2026-08-06-ai-fix-external-loop.md` (Task 7)
for the contract and the deterministic `memory_id` scheme.

## MCP Server Integration

**Note**: Uses global MCP configuration in `~/.claude/.mcp.json`.

**Features**: MCP protocol, real-time progress tracking, job management

```bash
python -m crackerjack start  # Start MCP server
```

## Tool Profile System

Crackerjack's MCP server adopts the `apply_tool_profile()` dispatcher from
[mcp-common](https://github.com/lesleslie/mcp-common) (>=0.18.0). Operators
select a profile tier via the `CRACKERJACK_TOOL_PROFILE` env var (defaults to
`FULL` to preserve the pre-W2a behavior).

| Tier | What registers | Operator profile |
|------|----------------|------------------|
| **MINIMAL** | `health_tools` only | K8s liveness probe, read-only monitoring |
| **STANDARD** | MINIMAL + every register fn used by daily `python -m crackerjack run` (coverage, ruff, pytest, security, formatting, complexity) | Day-to-day dev |
| **FULL** | All tool groups (adds the AI-assisted auto-fix / hooks / jobs surface) | Full power-user |

The discover_tools meta-tool is registered unconditionally so clients can
introspect the active profile at runtime.

**Detailed rationale** (group choices, mandatory-groups set, fix-loop
history): see [docs/architecture/tool-profile-rationale.md](docs/architecture/tool-profile-rationale.md).

## Coverage Status

Current coverage is reported in `coverage.json` (generated by pytest) and
the `htmlcov/index.html` page. The ratchet system enforces "never
decrease" against the `current_minimum` baseline stored alongside
`[tool.coverage.report]` (see `crackerjack.services.coverage_ratchet`).

To read the current value:

```bash
python -c "import json; print(json.load(open('coverage.json'))['totals']['percent_covered'])"
```

See [COVERAGE_POLICY.md](docs/reference/COVERAGE_POLICY.md) for the full policy.

## Commit & Pull Request Guidelines

- Write commits as `type(scope): summary`, referencing tickets or MCP jobs where relevant and grouping related changes tightly.
- PRs should state motivation, implementation notes, validation evidence (commands run, screenshots for docs/UI tweaks), linked issues, and follow-up tasks.
- Run `python -m crackerjack run` before opening PRs to align formatting, linting, and security expectations.

## Agent-Aware Workflow

- Trigger quality sweeps with `/crackerjack:run`, monitor using `crackerjack_get_job_progress`, and verify readiness via `/crackerjack:status`.
- Update `.mcp.json` when wiring new servers, and document fresh agent capabilities in `docs/` plus the MCP manifest.
- Keep structured outputs (`test-results.xml`, `coverage.json`) current to support downstream dashboards and release gates.

## Additional Resources

**For detailed documentation**:

- **[README.md](README.md)**: Complete project documentation
- **[docs/](docs/)**: Implementation plans, ADRs, and reference docs

## Core Reminders

**Quality First**:

- **Take time to do things right first time**: Proper implementation prevents technical debt
- **Check yourself before you wreck yourself**: Always validate work before considering complete
- Run `python -m crackerjack run` to verify
- Don't wait for quality gates to catch preventable mistakes

**Clean Code**:

- Do only what's asked, nothing more
- NEVER create files unless absolutely necessary
- **Exception**: When architectural patterns require it for correctness
- ALWAYS prefer editing existing files
- MAINTAIN coverage ratchet

**Critical Security & Quality Rules** (see sections above):

- Import compliance from `models.protocols.py`
- Constructor injection patterns
- No placeholders or hardcoded secrets
- Evidence-based responses
- Fix failures FIRST before adding features
- Use IDE diagnostics after implementation

## Oneiric action kits

Before writing common primitives (HMAC, token gen, schema validation,
retries, redaction, HTTP probing, serialization, compression, hashing,
data transforms), check `oneiric.actions` — catalog lives at
`docs/action-kits.md` in the oneiric project. Discovery hint:
`mahavishnu/docs/decisions/promote-oneiric-action-kits.md`.

## MCP Backend Wiring Discipline (Bodai-wide)

Every Bodai MCP server's `/health` endpoint must aggregate per-feed state
(`healthy | degraded | dead`) and return 503 when any feed is not healthy.
Every registered tool must have a working data feed exposing
`feed.entities_count`, `feed.last_updated_timestamp`, `feed.errors_total`,
`feed.cycles_total`. Every tool registration requires
`tests/integration/test_<tool>_e2e.py` asserting non-empty results.
End-to-end smoke tests in CI must spin up the server and assert non-empty
responses per tool. Monthly Bodai-wide audit cadence.

Canonical rule: `docs/decisions/mcp-backend-wiring-discipline.md` in the mahavishnu repo
(lives in the mahavishnu repo and is cross-referenced for the ecosystem).

When adding any new MCP tool to this repo:

- [ ] Tool registration includes `tests/integration/test_<tool>_e2e.py`.
- [ ] Data feed exposes the four mandatory metrics.
- [ ] `/health` aggregator includes this feed's state.
- [ ] CI smoke test calls this tool and asserts non-empty response.

# Worktree location preference (per-repo)

Inherit the user-level convention from `~/.claude/CLAUDE.md`. The canonical path for this repo is:

```
~/.local/state/mahavishnu/worktrees/<basename-of-cwd>/
```

The superpowers `using-git-worktrees` skill reads this block before its hard-coded project-local default, so the XDG path wins.

## Merge workflow

The shared merge entry point is `python -m mahavishnu.core.merge_hook`
(invoked by Pax's `session_end` hook in mahavishnu); the per-repository
Claude Code `agent-merge-on-end.py` SessionEnd adapter was removed in
host-integration Phase 5. When the active worktree is on a feature branch
and the merge workflow contract is satisfied, the trigger squashes the
branch into local `main` and clears the worktree. The orchestration module
(`mahavishnu.core.merge_to_main`) and the `mahavishnu_merge_to_main` MCP
tool live in the mahavishnu repo; the `/merge-to-main` slash command was
retired there on 2026-11-28. See
`docs/decisions/2026-10-03-trunk-based-agent-review.md` in the mahavishnu
repo for the full contract and the rationale.

**Push governance:** This repo retains user-controlled push. `git push origin main`
is governed by the user; see
`/Users/les/Projects/mahavishnu/docs/decisions/2026-10-03-mainautopush.md`
for the auto-push pattern that mahavishnu adopted (mahavishnu is the only
Bodai repo with auto-push; this repo does not). Until the user replicates
the decision locally, no `git push` is to be performed by automation.
