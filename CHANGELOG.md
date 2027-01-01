---
title: Crackerjack Changelog
generated: 2026-09-09
status: active
role: canonical
date: 2026-09-09
last_reviewed: 2026-09-09
superseded_by:
blocks_on: []
topic: changelog
---

## [0.98.0] - 2027-01-01

### Changed

- Feat/crackerjack-annotations-health-2026-12-29 -> main
- Feat/tool-annotations-2026-12-28 -> main
- Fix/dead-claude-links-2026-12-28 -> main

### Fixed

- Remove import-time logging configuration and make the logging shim configure-free

### Internal

- hostint: Remove Claude merge adapter for Phase 5
- instructions: Remove repository-level CLAUDE.md/QWEN.md files

## [0.97.3] - 2026-12-27

### Fixed

- mcp: Keep /health feed read off the event loop and skip blob scan
- tools: Skip runtime state dirs when scanning gitignore files

### Internal

- deps: Raise oneiric floor to >=0.43.0

## [0.97.2] - 2026-12-27

### Changed

- ai: Delete unused fixer and source provider metadata from routing catalogue
- ai: Source embedding model from Oneiric contract
- Exec-index/plan16-task12-runtime-client -> main

### Fixed

- config: Use suppress for catalogue fallback

### Build

- deps: Require Oneiric 0.42.3 and Crackerjack 0.97.1

## [0.97.1] - 2026-12-27

### Changed

- deps: Update Oneiric observability imports and adapter names
- Move adapters package to languages

### Testing

- overseer: Use DeepSeek-Flash instead of deprecated MiniMax-M3
- Rename language adapter tests after languages move (Plan 6 §5.4)

### Build

- deps: Require Oneiric 0.42.2

## [0.97.0] - 2026-12-26

### Added

- semantic: Run search embeddings at fleet width on real vectors

### Changed

- adapters: Rename crackerjack wrapper modules (Plan 6 Phase 5.3)
- Chore/hostint-p4-followups-cj -> main
- events: Rename eventbridge adapter to publisher (Plan 6 Phase 5.1)
- Feat/ble001-justification-gate -> main
- Feat/cj-pytest-otel-plugin -> main
- Feat/cj-pytest-otel-run-flag -> main
- Feat/cj-vector-space-id -> main
- Feat/hostint-p1-cj-adapter -> main
- Feat/hostint-p3-signer-cj -> main
- Feat/hostint-p4-instructions-crackerjack -> main
- Fix/cj-betterleaks-dirs -> main
- Fix/cj-comprehensive-hooks -> main
- Fix/fleet-health-feed-b -> main
- Fix/greenbase-wheel-data-cj -> main
- Fix/hostint-p4-crackerjack-real -> main
- Rename shell adapter module to component (Plan 6 Phase 4)
- Ruff-phases-3-8 -> main
- Ruff-ruf012-phase2 -> main

### Fixed

- semantic: Fall back to operator secrets store for OpenAI key

### Internal

- gitignore: Ignore project-local .mcp.json fleet-wide
- gitignore: Untrack project-local .mcp.json

## [0.96.7] - 2026-12-19

### Documentation

- betterleaks: Document explicit config override policy

### Internal

- gitignore: Ignore pyscn and cache outputs fleet-wide

## [0.96.6] - 2026-12-14

### Changed

- Docs/osv-ignore-list-stale-references -> main
- Fix/docs-review-followups -> main
- Fix/docs-review-guard-tests -> main
- Fix/fallback-embedder-width -> main
- Fix/overseer-model-id -> main
- Fix/zensical-docs-wiring -> main
- Refactor/osv-scanner-ignore-list -> main
- Test/cli-semantic-dimension-row -> main

### Documentation

- Correct stale Claude Code configuration found by prompt audit
- Correct what the Crackerjack hooks run

### Internal

- Drop unused quality-tool dependencies and pin mcp-common/oneiric floors
- Sync uv.lock to the 0.96.5 version bump

## [0.96.5] - 2026-12-04

### Fixed

- format: A generated document is owned by its generator

## [0.96.4] - 2026-12-04

### Added

- hooks: Run a repository's MCP surface guard as a fast hook

### Fixed

- audit: A runtime module member is not a TYPE_CHECKING reference
- hooks: A symlinked guard fails the hook rather than skipping it
- hooks: The surface guard rejects symlinks and non-blob objects
- hooks: The surface guard runs committed code and reads committed data
- hooks: The surface guard runs the bytes HEAD holds
- The SessionEnd hook merges but does not push

### Build

- The lock names the version the project declares

## [0.96.3] - 2026-11-29

### Fixed

- docs-cleanup: A record store is not a work product

### Internal

- The merge gate's own churn

## [0.96.2] - 2026-11-29

### Changed

- Docs/adapter-naming-exempt-marker -> main
- Fix/gitignore-repos-yaml -> main
- Fix/phantom-slash-command-catalogue -> main
- Fix/private-repo-leak-scrub -> main

### Fixed

- Clear three failures the gate was already red on
- hooks: Narrow the loop probe, and let the orchestration branch run
- hooks: Run hook coroutines where the loop can actually await them
- mcp: Give the server a run path that runs
- models: Keep pytest from collecting the Test\* classes
- packaging: Ship the runtime data files the wheel was dropping
- tests: Restore the asyncio import the decorator test needs
- types: Drop three casts the ty gate was already red on
- warnings: Clear six easily-resolvable warning classes
- warnings: Release the awaitables the timeout and runtime paths drop
- warnings: Run the coroutines the resource manager and the mocks drop
- watchdog: Do not build a coroutine when there is no running loop

### Testing

- bodai: Guard the registry by its own consistency, not a row count
- Close the coroutine a patched async entry point receives
- config: Restore the hidden-directory exclusion to norecursedirs
- Remove the warning classes the fleet no longer wants

## [0.96.1] - 2026-11-21

### Changed

- Docs/dead-subsystem-records -> main
- docs: Format the fleet's markdown for the first time

### Fixed

- agent: Quote the description so the frontmatter parses as YAML
- Format frontmatter documents and preserve list numbering
- format: Close three holes the frontmatter lift left open
- format: Stop the rollout from corrupting YAML streams and GFM tables
- Preserve YAML frontmatter in the mdformat hook

### Documentation

- Add the plan for lifting the mdformat frontmatter skip
- Correct the churn estimate in the mdformat lift plan
- Correct the mdformat lift plan after a post-execution review
- Correct the plan's claims after the review of the lift
- plan: Check the table claims against mdformat's source, and record the plugin census
- plan: Correct the marker condition and record Phase 1's findings
- plan: Name the two operator steps the rollout still needs
- plan: Record how the hook invokes the wrapper, and what it sees
- plan: Record the fleet rollout as complete
- plan: Record what the fleet rollout found, and correct the census
- State --number's actual semantics and record the lookalike check
- test: Correct the cross-reference to the formatter's frontmatter rule
- The Crackerjack surface of the fleet feature inventory

## [0.96.0] - 2026-11-17

### Added

- coverage: Enforce whole-point floors across every ratchet write
- docs: One renderer for the plan index
- publish: Re-stamp version claims as part of the version bump
- release: Stamp crackerjack's own version claim, and harden the step

### Fixed

- audit: Count tests without collecting coverage
- audit: Name a ratchet remedy that actually regenerates the ratchet
- audit: Verify only the release being published, not the whole history
- cli: Wire --full-tests through the run command
- publish: Anchor the version-stamp trust gate to HEAD, and isolate the script
- ratchet: Make --reinit actually rewrite the baseline

### Internal

- pytest: Name the async fixture loop scope
- Raise the coverage floor to the measured value

## [0.95.0] - 2026-11-16

### Changed

- Fix/archive-lifecycle-gate -> main

### Fixed

- crackerjack: Make the doc generator work from a worktree
- crackerjack: Stop the refurb hook reporting findings in test files

### Documentation

- config: Document the archivable_statuses escape hatch

## [0.94.0] - 2026-11-15

### Added

- hooks: Make the ty-ignore-syntax gate on by default
- tools: Add a strip-and-observe tool for migrating ty suppressions

### Changed

- adapters: Delete the dead benchmark adapter and its UUID collision
- adapters: Delete the stale ty adapter shadowing the ty distribution
- Consolidate the pyscn clone scan into the adapter
- core: Delete autofix_coordinator and its exclusive support modules
- core: Move JSONC stripping out of autofix_coordinator
- crackerjack: Remove QA adapter layer
- Delete the dead AI-fix module cluster
- Delete the unreachable pyright and vulture adapters
- docs: Apply mdformat to the generated API reference
- Feat/component-prefix-sweep -> main
- Feat/mcp-tool-disambiguation -> main
- Feature/phase4-oneiric-llm-swap -> main
- Fix/gate-and-stale -> main
- Fix/stale-tests-after-adapter-removal -> main
- tests: Sort the tool-groups mapping by key

### Fixed

- core: Prune session artifacts on every run, sparing the coverage ratchet
- coverage: Keep the ratchet and the release audit telling one story
- crackerjack: Clear the ty, creosote and refurb hook failures
- crackerjack: Convert blanket type-ignores to specific ty rules
- crackerjack: Fix undefined names hidden by type-ignore suppressions
- crackerjack: Restore the pyscn complexity ceiling to 15
- crackerjack: Stop convert-blanket destroying directives on a dry run
- examples: Call the skills tracker directly instead of through AgentContext
- executors: Bound the QA adapter to the hook that triggered it
- executors: Resolve QA adapters by name instead of swallowing a ValueError
- Generate the API docs into the tracked package tree
- lint: Rename stale ty ignore rules to their current names
- lint: Sync KNOWN_TY_CODES with the migrated ty-ignore decision file
- mcp: Give the published tool functions descriptions
- tools: Decide a prose segment's nested marker by what survives
- tools: Do not leave trailing whitespace where a comment was removed
- tools: Do not report a directive that a comment only documents
- tools: Do not rewrite a directive that a comment only documents
- tools: Keep a nested hash marker before a comment's prose
- tools: Keep the stdlib sweep from importing antigravity
- tools: Make the ty ratchet measure the tree it claims to measure
- tools: Rebuild comments from their parts when migrating directives
- tools: Require a directive to start a comment segment
- tools: Reword a comment that nested double backticks
- tools: Scan the repo root, not a crackerjack-only path
- tools: Skip archived directories when migrating
- tools: Strip the bare directives when converting them

### Documentation

- Drop the links to the deleted agent and intelligence packages
- plans: Add crackerjack's own plan template
- plans: Correct the patterns-family line count
- plans: Plan the removal of the dead AI-fix module cluster
- plans: Plan the removal of the dead module cluster
- plans: Plan the tool-taxonomy consolidation
- plans: Record how the QA-adapter path was bounded
- plans: Record the execution outcome of the AI-fix cluster removal
- plans: Record the Phase 1 relocation collision
- plans: Record the three defect fixes and the fourth finding
- plans: Resolve the conformance review's four blockers
- plans: Revise the tool-taxonomy plan after a four-lens review
- Repoint the references to the deleted AI-fix modules
- Stop describing the git-analytics server as a live surface

### Internal

- changelog: Record the removal of the stale ty adapter
- crackerjack: Drop mypy configuration in favour of ty
- crackerjack: Keep the prod ratchet at zero and tighten the test budget
- crackerjack: Remove bracketed mypy ignore directives
- deps: Raise the mcp-common floor to 0.36.0
- git: Ignore the local session-buddy SQLite store
- tests: Drop the last references to the deleted AI-fix modules
- tests: Drop the leftover plan-index tamper marker

## [Unreleased]

### Fixed

- executors: The QA-result path in the hook executor never ran. It called
  `create_adapter(hook.name)`, passing a *tool* name ("ruff-check") to a
  factory keyed by *adapter* name ("Ruff"). Every call raised
  `ValueError: Unknown adapter: ruff-check`, and the `except Exception`
  around it swallowed the error — so when a hook failed, the structured
  QA failure report that was supposed to replace the raw subprocess dump
  never appeared, for any tool. The lookup now goes through
  `DefaultAdapterFactory.get_adapter_name()`, the table that already
  carried the mapping. That table was missing the hook names the chain
  actually uses ("ruff-check" and "ruff-format", not "ruff"), which
  is why nothing resolved; both are now present, and the hook
  executor's own 26-name table — a stale duplicate that advertised
  adapters which do not exist — is gone.

  Making the path live exposed what the bug had been hiding: the adapter
  *re-runs* the tool it reports on, over the whole package, with its own
  300-second default timeout — so a failing hook would have paid a
  second full scan of the package, and a failing `semgrep` hook made the
  test suite hang for minutes. The path now runs only when the hook
  failed *and* the text parsers produced no issues (the one case where
  a structured report beats "hook exited with code N but reported no
  parseable issues"), and the adapter's budget is the hook's budget
  rather than its own. The adapter's structured issues are now used as
  that fallback instead of being discarded.

- coverage: The release audit refused a present, readable coverage ratchet
  with "ratchet file could not be read". `update_coverage()` only wrote
  `.coverage-ratchet.json` on the *improved* path, so a repo whose
  coverage is flat between releases never advanced `generated_at` and
  went time-stale after 30 days — and went data-stale as soon as the
  next test run rewrote `coverage.json`, because the recorded
  `coverage_data_mtime` no longer matched. `_refresh_freshness()` now
  rewrites the staleness metadata whenever `coverage.json` has been
  re-measured since the last write, on the *maintained* and *regression*
  paths as well. The write is skipped when no new measurement happened,
  so a run that does not touch the test suite leaves the file alone.

- release-audit: A stale ratchet is now reported as stale, with the
  remedy, instead of reusing the "could not be read" message that a
  genuinely missing file gets. The two need different fixes, and
  reporting a present, readable file as unreadable sends the operator
  looking for a file that is right there.

- tests: The release-audit fixture ratchet in mcp-common predates the
  staleness metadata, so it carries no `generated_at` and reads as
  stale — the floor is unusable and every coverage claim fails. The
  fixture now stamps a fresh timestamp into the copy it makes for the
  test, so it cannot go stale on a timer the way a checked-in date
  would.

- coverage: `lower_baseline()` wrote only `current_minimum`, leaving
  `baseline` at the old value. The release audit reads
  `current_minimum` while the ratchet gate reads `baseline`, so the
  two gates disagreed about the enforced floor — the audit would
  accept a coverage that the gate still called a regression, and a
  ratchet lowered to unblock a publish could block it anyway. Both
  floor fields are now written together.

- coverage: `_update_pyproject_requirement()` updated only the
  `--cov-fail-under` mirror site in `addopts`, leaving
  `[tool.coverage.report].fail_under` stale. pytest-cov and coverage.py
  are two enforcement points for the same floor, so the repo enforced
  whichever number nobody looked at. Both sites are now written
  together, through the same helper `mirror_to_pyproject()` uses.

- coverage: The ratchet wrote `generated_at` and `last_updated` as
  naive local timestamps, but the release audit parses them and
  normalizes a naive value to UTC — so on a machine west of Greenwich
  the ratchet read as hours in the past, shortening the 30-day
  staleness window by the machine's UTC offset. The timestamps are now
  timezone-aware UTC.

- test-manager: The legacy ratchet gate wrote `.coverage-ratchet.json`
  directly, carrying neither fresh staleness metadata nor both floor
  fields, so a ratchet written that way was data-stale the moment it
  was written. The write now goes through `CoverageRatchetService. raise_floor()`, so there is a single writer for the ratchet file.

- tools: `ty_imports.resolve_symbol()` resolves an unknown symbol by
  importing every stdlib module in turn and looking for one that owns
  it. That sweep imported `antigravity`, whose import-time side effect
  is `webbrowser.open("https://xkcd.com/353/")` — so resolving any
  symbol that was not itself a module name launched a browser window on
  the developer's desktop. The sweep now skips the stdlib modules whose
  import has a visible side effect (`antigravity`, `this`), which is the
  same set mypy skips as `ANNOYING_STDLIB_MODULES`.

- executors: JSON hook output was thrown away, so `check-jsonschema`'s
  findings never reached the report. When a hook failed, the executor
  handed the output to the generic line extractor, which cannot read
  JSON; it gave up, and the hook reported the generic "exited with code
  1 but reported no parseable issues" fallback even though the tool's
  findings were sitting in that JSON the whole time. JSON output now
  goes to the parser registered for that tool
  (`crackerjack.parsers.ParserFactory`), and a tool with no registered
  parser reports nothing rather than guessing.

### Security

- deps: The `osv-scanner` fast hook failed on `tornado==6.6` —
  GHSA-5cjw-f85j-cv6r / CVE-2026-126347 (CWE-601, open redirect).
  Tornado's 6.6.0 fix for the `RedirectHandler` open redirect
  (CVE-2026-116578, commit cc75ab0e) was incomplete: browsers treat a
  string of three or more leading slashes as a protocol-level redirect
  while `urllib` does not, so a triple-slash path still escaped the
  redirect check. 6.6.1 completes the detection and also fixes a
  regression in the 6.6.0 implementation.
  `tornado` is transitive here (`creosote -> nbconvert -> nbclient -> jupyter-client`), and `jupyter-client` declares it with no version
  specifier, so 6.6.1 is a drop-in bump with no resolver conflict. The
  fix landed inside the repo's 7-day `exclude-newer` cooldown, which
  would have kept the resolver on the vulnerable 6.6, so `tornado`
  joins the `[tool.uv.exclude-newer-package]` CVE carve-outs.

### Removed

- adapters: `crackerjack.adapters.type.pyright.py` and
  `crackerjack.adapters.refactor.vulture.py` — the Pyright and Vulture
  QA adapters, and their two test files. Neither tool has a
  `HookDefinition` anywhere in `crackerjack/config/hooks.py`, so no hook
  can ever produce the name the factory would need to look them up; the
  factory's name table (`DefaultAdapterFactory.TOOL_TO_ADAPTER_NAME`)
  and its instantiation table listed neither, and the plugin loader
  never scans `crackerjack/adapters/**`. Their only remaining consumers
  were their own test files and the `__init__.py` re-exports, so those
  go too. The `pyright` tool itself is not a declared dependency — the
  `pyrightconfig.json` entry in `settings/crackerjack.yaml` is a file
  mapping, unrelated to the adapter. The `pyright` *output patterns* in
  `crackerjack/services/patterns/tool_output/pyright.py` are a separate
  registry and are deliberately left in place: the
  `individual_hook_executor` still reads them, and that module is
  scheduled for removal by a separate plan.

- adapters: `crackerjack.adapters.benchmark.adapter.py` and the rest of the
  `crackerjack/adapters/benchmark/` package — the pytest benchmark adapter.
  It had zero production importers: the adapter factory is keyed by a fixed
  six-entry table that never included it, and the plugin loader never scans
  `crackerjack/adapters/**`. Its `MODULE_ID` UUID
  (a1b2c3d4-e5f6-7890-abcd-ef1234567890) was also declared by the live
  `crackerjack/adapters/ai/unified.py`, so two adapter classes claimed one
  identity — harmless while the benchmark adapter stayed dead, and a landmine
  if it were ever wired, since the two would emit identical `check_id`
  values into a `QAResult`. Removing it removes the collision. The
  package's only consumer was `tests/adapters/test_benchmark_adapter.py`,
  which goes with it.

- adapters: `crackerjack.adapters.type.ty.py` — the stale first copy of the
  `ty` adapter. `crackerjack/adapters/type/ty_adapter.py` has carried the
  same `TySettings`/`TyAdapter` classes and the same `MODULE_ID` UUID
  (25e1e5cf-d1f8-485e-85ab-01c8b540734a) since the module was renamed.
  The rename was deliberate: a module at
  `crackerjack/adapters/type/ty.py` puts `ty` in the import path of every
  `from crackerjack.adapters.type.ty import ...` statement, which
  satisfies the third-party `ty` distribution and makes creosote report
  its `exclude-deps` entry as redundant. The old copy was left behind;
  importing it would have registered a second adapter class claiming an
  identity the factory already knows. See
  `docs/decisions/2026-11-01-ty-adapter-module-name-shadows-ty-distribution.md`.

- core: The dead AI-fix module cluster. The AI-fix stage was removed
  from production in the 2026-08-12 refactor (commit 907ab860), but its
  skeleton stayed behind. Reachability was computed with an AST sweep
  rather than grep — a module referenced only by other dead modules is
  dead.

  - Removed the whole `crackerjack/fixers/` package (33 files, 26,665
    lines) and its 21 test files. It had zero production importers; it
    was the extraction target for the deleted agent runtime and was
    never adopted.
  - Removed `crackerjack/core/autofix_coordinator.py` (1,803 lines). Of
    its 72 methods, two were reachable: the JSONC stripper, which moves
    to the new `crackerjack/tools/jsonc.py`, and the constructor the
    phase coordinator used to build it. Its public API had zero callers.
  - Removed the modules only that file imported:
    `crackerjack/core/preflight.py`, `crackerjack/services/ai_fix_progress.py`,
    and `crackerjack/core/ai_fix_event_bus.py`.
  - Removed the `crackerjack/agents/` package, which held one file after
    the agent runtime was removed. Its only live export, the
    `AgentContext` dataclass, moves to
    `crackerjack/models/agent_context.py` — the layer that already owns
    `FixResult` and the protocol definitions.
  - Removed five orphaned ty tools — `ty_audit.py`, `ty_classify.py`,
    `ty_cleanup.py`, `ty_imports.py`, and `ty_narrow.py` — the "tier 1
    mechanical" type-error auto-fix. They had no live entry point, so
    this removes a capability that already did not run, not one that
    worked. `ty_ignore_syntax` and `ty_ratchet` stay: both are live
    hook commands.
  - Dropped the `redbaron` dependency; its only importer was the
    deleted AST-transform surgeon. `libcst` stays.
  - Net: 73 files and 52,338 lines.
  - Plan: `docs/plans/2026-11-13-remove-dead-ai-fix-module-cluster.md`.

- adapters: The QA adapter layer, in full —
  `crackerjack.adapters._qa_adapter_base`,
  `crackerjack.adapters._tool_adapter_base`, `crackerjack.adapters.factory`,
  `crackerjack.adapters.health_mixin`, the twelve tool-adapter packages
  (`complexity`, `dependency`, `format`, `lint`, `performance`, `refactor`,
  `sast`, `security`, `test`, `treesitter`, `type`, `utility`), the
  `crackerjack.models.qa_config` and `crackerjack.models.qa_results` types,
  and the vestigial `crackerjack.server`. 49 production modules, plus the
  50 test files that covered them.

  The layer duplicated the parser registry. Every tool had an adapter that
  re-ran the tool and parsed its output, while the hook executor had
  already run the tool and parsed the same output through
  `crackerjack.parsers`. Two parsers, two issue types
  (`crackerjack.models.issues.Issue` and the adapter-only `ToolIssue`), and
  two aggregation paths for the same findings.

  The adapter's one distinct behaviour was a "structured re-run" fallback
  for when the text parsers found nothing. It was not better than the
  parser for any of the six adapters the factory could build: the re-run
  scanned the whole package a second time, with its own 300-second
  timeout, to produce the same findings. Deleting the fallback beat
  keeping it.

  `crackerjack.adapters` now holds only the language adapters (`base`,
  `registry`, `kotlin`, `python`, `swift`, `web`) and the AI provider
  registry (`ai`). The four PEP 621 entry points and the four MCP tools
  they back are untouched, and `crackerjack.models.issues.Issue` plus
  `crackerjack.parsers.ParserFactory` are the single taxonomy for tool
  findings.

  Also gone with it: `crackerjack.server`, a second MCP server whose only
  job was initializing QA adapters and whose only caller was the
  `qa-health` CLI command; `HookResult.qa_result`; and the
  `AdapterProtocol`, `AdapterFactoryProtocol`, and `QAAdapterProtocol`
  declarations. The `qa-health` command goes with it, and the health
  check's "adapters" category now reports on the live language-adapter
  discovery (`crackerjack.adapters.registry.discover_adapters`) instead of
  a base class that no longer exists.

  The clone scan moves rather than disappears: `crackerjack.adapters.sast.pyscn`
  was a quality-check adapter wrapping a feature, so the scan itself now
  lives in `crackerjack.clone.pyscn_scanner`, beside the grouper and the
  classifier it feeds.

  `HookResult.is_config_error` survives: production code never set it to
  `True`, even before this change, so nothing that worked stops working.

  Plan: `docs/plans/2026-11-14-consolidate-tool-taxonomies.md`.

## [0.93.0] - 2026-11-07

### Added

- scripts: Add a fleet line-length convergence tool

### Changed

- clone: The pyscn clone scan now has one implementation. The
  `crackerjack clone` CLI ran pyscn itself in `_run_pyscn_json`, while
  `PyscnAdapter.parse_clone_groups` ran the same subprocess and read
  the same report directory — two copies of one sequence, with the
  adapter's copy unreachable and the CLI's copy the weaker one: it had
  no timeout, so a hung pyscn hung the CLI indefinitely, and it let a
  missing binary or malformed JSON propagate as a traceback. The CLI
  now calls the adapter, and the adapter's copy gained the exit-code
  check the CLI had (its version ignored pyscn's exit status, so a
  failed run could silently report whichever stale report was left on
  disk from an earlier scan) along with the CLI's 300-second timeout
  and its handling of a missing binary and unparsable JSON.

  The one distinction the CLI made is preserved deliberately, and is
  now the adapter's contract: a scan that *fails* raises
  `PyscnCloneScanError`, while a scan that finds nothing returns an
  empty list. Collapsing those two would turn a broken toolchain into
  a silent clean bill of health — "the outcome is unknown" and "the
  repo is clean" have to read differently.

- Chore/gitignore-session-buddy -> main

- Feat/pyscn-ruff-integration -> main

- Feat/test-selection-run-state -> main

- Feat/test-selection-run-state -> main

- Feat/xdg-runtime-paths-and-observability -> main

- Fix/gate-timeout-and-plan-index -> main

- Fix/security-review-findings -> main

- Fix/ty-rule-rename -> main

### Internal

- gitignore: Ignore the Understand-Anything knowledge graph
- gitignore: Ignore the Understand-Anything knowledge graph

## [0.92.0] - 2026-11-01

### Changed

- logging: Drop the retired service's runtime import path
- Remove every Dhara reference from crackerjack
- Resolve Session-Buddy data paths via the XDG base directories

### Fixed

- deps: Bump pyasn1 to 0.6.5 for four quadratic-DoS advisories
- Insert the parent result row so health snapshots honor the FK
- Pin the type checker as a transitive runtime dependency

### Internal

- repo: Untrack the numbered backup artifacts

## [0.91.3] - 2026-10-29

### Performance

- Run the Refurb hook with Mypy import traversal skipped

### Documentation

- changelog: Note the worktree-bucket fix in the registry resolver
- plans: Plan for plan-index-sync delegating to the repo's renderer
- plans: Scope the crackerjack action-kit adoption audit

### Build

- deps: Raise the mcp-common floor to 0.33.1 for the ownership API

## [0.91.2] - 2026-10-28

### Added

- Redact home paths from output and resolve the Bodai registry dynamically
- Resolve registry paths against a projects root

### Changed

- Apply ruff formatter output to 30 modules

### Fixed

- deps: Keep the OTel SDK and exporter out of creosote's unused report
- Resolve hardcoded home paths in scripts and cross-repo tests
- Do not resolve a git worktree bucket as the projects root

### Build

- deps: Give crackerjack an OpenTelemetry exporter
- deps: Take the OTel packages from mcp-common instead

## [Unreleased]

### Changed

- perf(refurb): the refurb hook now runs with Mypy's import traversal
  skipped (`--follow-imports=skip`). Refurb embeds Mypy, so Mypy's own
  flags are its only speed lever: by default Mypy type-checks every
  import transitively, and any dependency shipping a `py.typed` marker is
  analyzed as if it were first-party source.

  The effect depends on the repository's Mypy configuration. Where
  `follow_imports` is left at the default, the scan drops from minutes to
  seconds — mcp-common from 294s to 55s, mahavishnu from minutes to
  about 75s. Where a repository's config already sets `follow_imports = "skip"` (this repo's mypy.ini does), the flag is effectively a no-op; it
  still makes the behaviour explicit rather than incidental, so a change
  to mypy.ini cannot silently slow the hook back down.

  This also changes what the hook reports. `--ignore-missing-imports`
  suppresses the third-party "missing stub" failures that previously
  failed the hook, and `--follow-imports=skip` means a rule whose answer
  depends on a third-party library's default value may no longer fire —
  FURB120 is the concrete case. The skipped set is a strict subset: no new
  findings appear, and the default check set is unaffected.

  A repository's own `[tool.refurb].mypy_args` is authoritative when
  present — including when it is an empty list, which opts out.

- deps: the OpenTelemetry SDK and the OTLP exporters are no longer declared
  here. mcp-common's `producer_telemetry` imports them, and mcp-common
  declares them, so they arrive transitively. The `mcp-common` floor moves
  to `>=0.33.0`, the release that carries them as runtime dependencies.
  Crackerjack still reports spans to the Bodai span substrate — the
  packages just come from the project that imports them.

### Fixed

- deps: the creosote hook no longer reports the OpenTelemetry SDK and the
  OTLP exporter as unused. They were flagged because this project declared
  them while importing neither by name, and a static checker can only match
  a declaration to an import it can see. Keeping the declaration here also
  meant every Bodai repo that produces spans had to repeat the same version
  floors by hand.

## [0.91.1] - 2026-10-24

### Changed

- Fix/hook-issue-rich-markup -> main

### Fixed

- deps: Uv 0.13.0 -> 0.13.5, certifi -> 2026.10.19 (fleet origin)
- linkcheckmd: Raise aiohttp header limit so GitHub links are checkable

### Internal

- gitignore: Add data/ to the canonical template

## [0.91.0] - 2026-10-20

### Added

- crackerjack: Dispatch plan_index_sync to oneiric.plan_index via feature flag

### Fixed

- crackerjack: Drop redundant bool() cast on already-Pydantic-bool setting

### Internal

- deps: Bump oneiric>= to 0.33 (plan_index library floor)

## [0.90.0] - 2026-10-19

### Added

- crackerjack: Adopt OneiricSettings.substrate for cache + pool fields (Phase E2 substrate rollout)
- crackerjack: FallbackChainCodeFixer uses oneiric BifrostLLMRouter (plan 6, phase 5)
- crackerjack: Wire oneiric_report_runtime component-boot hook per oneiric-substrate umbrella Phase 3 (2026-10-18)

### Internal

- Crackerjack slice — finish residual ollama strings (plan 5)
- deps: Bump fastmcp pin to >=4.0.0,\<5 (operator correction 2026-10-18)

## [0.89.2] - 2026-10-16

### Added

- crackerjack: Discover topic-vocabulary via importlib.resources

### Changed

- crackerjack: Use mcp_common agents_tools factory
- crackerjack: Use mcp_common skills_tools factory

### Fixed

- crackerjack/docs: Point topic-vocabulary references at oneiric package source
- crackerjack: Bump cycles_total on init so /health reports HEALTHY
- crackerjack: Drop ollama from AI provider chain and embedding backends
- crackerjack: Update topic_unknown remediation to canonical location
- crackerjack: Wire --tool flag and exclude untracked files from PLAN_INDEX

### Documentation

- crackerjack: Record plan_index_sync git-aware + --tool flag wiring decision

### Testing

- crackerjack: Drop obsolete docs/superpowers/{specs,plans} store references

### Internal

- crackerjack: Drop dead topic-vocabulary SCHEMA_PATHS entry
- crackerjack: Drop redundant topic-vocabulary-v1.md
- crackerjack: Untrack docs/archive/ and docs/.archive/, merge legacy content on disk, evict test-artifacts
- gitignore-template: Add .archive catchall + \*\*/.archive/ for fleet-wide ignore
- Regenerate PLAN_INDEX.md via plan_index_sync (git-aware)

## [0.89.1] - 2026-10-15

### Changed

- Fix/no-conflict-markers-relative-paths -> main

## [0.89.0] - 2026-10-14

### Added

- crackerjack: C-ASYNC-DURABILITY — AsyncTaskManager SQLite-backed persistence (C-WIRE Task 6)
- gitignore-template: Add coverage + complexipy patterns
- hooks: Add no-conflict-markers fast hook
- Merge validator-move-2026-10-14 to main

### Fixed

- doc-cleanup: Per-area archives with git rm in sync
- docs cleanup: Pass source path to git rm, not destination
- gitignore-template: Drop blanket .archive exception — blanket ignore is the new policy
- gitignore: Untrack coverage.json from docs archive + prevent re-tracking
- hooks: Resolve BLE001 + reconcile docs cleanup state for link check
- hooks: Resolve lychee, ty deprecation, and refurb FURB138

### Internal

- gitignore: General sibling-of-parent .archive exception in fleet template
- Untrack 98 historical archive files

## [0.88.0] - 2026-10-13

### Added

- Auto-sync gitignore on pre-publish gate failure
- crackerjack: Opt in to execution tracing (Store 2) on oneiric orchestrator
- crackerjack: Phase 3 — tool-registry runtime facts push to Oneiric (Plan 1)
- crackerjack: UUID7-only substrate (Phase 3 of cross-repo migration)
- gitignore: Promote canonical .claude/ policy into fleet template

### Fixed

- config: Remove duplicate enable_lsp_hooks; restore async on pycharm_diagnostics_context
- crackerjack: Clean up 4 workflow architecture observations
- crackerjack: Ratchet path + plan-index-sync to phase
- crackerjack: Ratchet publish-only + checkpoint disabled + staleness
- managers: Drop LSPClient dep from test_manager
- phase-5d: Delete enable_lsp_optimization feature wiring
- plan_index_sync: Strip local path prefix, format bytes in KB
- publish: Newline-tolerant value classes in subprocess-output sanitizer
- publish: Sanitize subprocess stderr and reduce exception-log surface
- tests+cli: Remove leftover enable_lsp_hooks + zuban/skylos test refs

### Removed

- docs+chore(phase-5d): remove the dead LSP-optimization surface from docs and .gitignore
- docs+chore(phase-5d): remove the dead LSP-optimization surface from docs, .gitignore, and the plan-file

### Documentation

- phase-5b: Complete zuban/skylos README cleanup (Phase 1+2+3)
- plans: Add plan to remove zuban + skylos LSP adapters from crackerjack
- Remove zuban/skylos active references from README + CHANGELOG + docs index
- subdir: Remove zuban/skylos refs from subpackage READMEs

### Testing

- phase-5d: Drop tests for the deleted enable_lsp_optimization feature
- phase-5e: Drop lsp_aware_hook_executor.py from semgrep test fixtures

### Internal

- adapters: Delete zuban + skylos LSP adapter modules
- config: Drop zuban/skylos Hook entries + CLI command surface
- config: Drop zuban/skylos settings fields + ZubanLSPSettings class
- crackerjack: Archive obsolete migrate_ulids_v2.py
- deps: Drop zuban from uv.lock
- deps: Drop zuban runtime dep from pyproject.toml
- gitignore: Apply canonical .claude/ policy (sync)
- phase-5b: Remove dead zuban constant + regex
- phase-5c: Remove zuban/skylos refs from scripts, templates, generated docs
- phase-5f: Remove the last LSP-server residue (DEFAULT_LSP_PORT/MODE)
- prod: Strip zuban/skylos from CLI/coordinators/parsers/server
- prod: Strip zuban/skylos refs from adapters/models/services
- Strip zuban/skylos from config + remaining adapters tests
- tests: Delete pure-zuban/skylos/lsp test files
- tests: Delete tool_proxy/server_manager/tool_commands test files
- tests: Remove SkylosRegexParser + ZubanLSPSettings test references
- tests: Strip zuban from QA adapter test suites
- tests: Strip zuban/skylos refs from all remaining test files

## [Unreleased]

### Removed

- zuban and skylos LSP adapters deleted: `crackerjack/adapters/lsp/` package, `crackerjack/services/{lsp_client,zuban_lsp_service}.py`, `crackerjack/executors/lsp_aware_hook_executor.py`, parallel `crackerjack/adapters/{refactor/skylos,type/zuban}.py` adapter modules. `ty` remains the default type checker; `pyrefly` stays opt-in. See `docs/plans/2026-10-11-remove-zuban-skylos-lsp-from-crackerjack.md`.

## [0.87.1] - 2026-10-10

### Fixed

- release-audit: Recognise file-path CHANGELOG claims (e.g. audit_cli_inventory.py)

## [0.87.0] - 2026-10-10

### Added

- config: Route Crackerjack settings loader through Oneiric

### Documentation

- crackerjack: Spec + plan for Oneiric loader migration

### Internal

- Remove crackerjack 1:1 wrapper slash commands

## [0.86.0] - 2026-10-09

### Added

- crackerjack: Adopt mcp_common HealthAggregator + 503 on degraded (Phase 1.2)

### Changed

- crackerjack: Drop unused scikit-learn/scipy/scipy-stubs deps
- crackerjack: Pre-existing test fix — bump tool registry count

### Fixed

- crackerjack: Add *.bak.* to GITIGNORE_BODAI template
- crackerjack: Restore non-deceptive search_code + search_semantic envelopes

### Documentation

- cj: Document role as stage-3 merge gate in Bodai trunk-based workflow; bump last_reviewed to 2026-10-09

### Internal

- crackerjack: Add .claude/decisions README index
- crackerjack: Bump mcp-common pin (Phase 1.2 dependency update)
- crackerjack: SessionEnd hook wire-up + push governance cross-link
- Remove tracked .gitignore.bak.\* backups, drop unused anthropic stub + .superpowers stray, add .gitignore.bak.\* to canonical template

## [0.85.0] - 2026-10-03

### Added

- crackerjack: Blanket-ignore .superpowers/ in shared gitignore template

### Internal

- crackerjack: Gitignore .superpowers/; archive exceptions for plans/specs
- crackerjack: Relocate plans/specs to canonical paths + 53 in-repo refs
- crackerjack: Relocate plans/specs/reviews + triage to canonical paths

## [0.84.3] - 2026-09-29

### Fixed

- crackerjack: Parenthesize implicit string concat (ISC004)

## [0.84.2] - 2026-09-28

### Added

- crackerjack: Plan-index-sync fast-hook auto-regenerates PLAN_INDEX.md

### Fixed

- crackerjack: PLAN_INDEX.md link targets now resolve from docs/plans/
- crackerjack: Resolve ty errors + refurb warnings in plan_index_sync
- crackerjack: Surface mdformat auto-format as a passed-formatting hook
- crackerjack: Use timezone-aware datetime in plan_index_sync

### Testing

- crackerjack: Add SSO runtime parity guard

## [0.84.1] - 2026-09-27

### Added

- crackerjack: C-13 review-pr skill (Akosha pattern subscription)

### Fixed

- crackerjack: Resolve 2 ty errors + 2 refurb errors (comprehensive hooks)
- crackerjack: Use removesuffix for literal suffix strip (B005)

### Documentation

- crackerjack: Add .claude/decisions/deployability-discipline.md pointer
- crackerjack: Add lite-schema frontmatter to deployability-discipline.md pointer

### Internal

- crackerjack: Extend .claude/ allowlist with decisions/agents/skills
- crackerjack: Refresh uv.lock after version bump to 0.84.0
- crackerjack: Remove tracked .cov_test + .gitignore.bak + extend gitignore

## [0.84.0] - 2026-09-26

### Added

- Migrate launcher to mcp_common.server.launcher.launch() (Phase 4b)

### Internal

- crackerjack: Ty ignore + dict-merge modernizer
- deps: Bump mcp-common floor to >=0.28.0 for launcher migration (Phase 4)

## [0.83.9] - 2026-09-26

### Documentation

- crackerjack: Fix role frontmatter in mcp-launcher-migration decision

## [0.83.8] - 2026-09-26

### Documentation

- crackerjack: Phase 4a launcher migration design note (REQ-013)

### Testing

- Extend coverage for config/hooks (43% → 100%)

## [0.83.5] - 2026-09-20

### Fixed

- publish-url: Session-aware MCP probe + structuredContent parser

### Internal

- docs: Document Bodai flat-layout convention in /crackerjack:init

## [0.83.4] - 2026-09-20

### Fixed

- audit: Tc-refs no-args fallback defaults to cwd, not /Users/les/Projects

## [0.83.3] - 2026-09-20

### Added

- Layer Mahavishnu MCP probe as fallback publish_url source

## [0.83.1] - 2026-09-20

### Fixed

- Thread publish_url through all PublishManagerImpl sites

## [0.83.0] - 2026-09-20

### Added

- Add publish_url field to PublishSettings and PublishConfig
- cli: Add --publish-url flag and CRACKERJACK_PUBLISH_URL env var
- config: Warn on unknown [tool.crackerjack.X] sub-tables
- Document publish_url default in settings YAML
- Honor publish_url in PublishManagerImpl
- publish: Add BODAI_ECOSYSTEM_CONFIG resolution layer
- Thread publish_url from CLI through to PublishConfig

### Fixed

- Refuse OIDC-only auth when --publish-url is set
- settings: Nest publish_url under publishing: for loader pickup
- settings: Remove dead flat Publishing keys, expand nested publishing: block
- Surface non-ratchet ty output in Fast Hook Results panel

### Documentation

- cli: Document private package indexes (--publish-url)
- dx: Add auto-discovery hint to `crackerjack run --help` + fix false-positive warning

### Testing

- Cover publish_url third branch + dry-run URL

## [0.82.0] - 2026-09-19

### Added

- crackerjack: Add --fail-first flag to bail on first failing hook

### Changed

- crackerjack: Re-export canonical SkillMetadata + strict AgentMetadata subclass (Phase 10 task 4)

### Fixed

- tests: Resolve pre-existing test failures + venv reversion

### Documentation

- followup: Add plan to retire root-level MCP lifecycle verbs

### Build

- deps: Drop the retired storage backend from adapter-learning group + uv cooldown (Phase 8 T13)

## [0.81.2] - 2026-09-15

### Changed

- integration: Migrate the storage + session-buddy MCP clients to CommonMCPClient

### Documentation

- followups: Add deferred followup to delete the storage MCP client after the decomposition

## [0.81.1] - 2026-09-14

### Fixed

- validator: Suppress null-marker NOTEs and exclude reviews/ subdirs

### Documentation

- Complete frontmatter for 7 superpowers plans/specs
- superpowers: Add frontmatter to ruff-fix-policy implementation plan

### Testing

- crackerjack: Smoke test for mcp-common CommonMCPClient SDK (Phase 3)

## [0.81.0] - 2026-09-13

### Added

- adapters.kotlin: Default git/gh subprocess backend (mirror Swift)
- adapters.kotlin: GradlePropertiesVersionSource reads from gradle.properties
- adapters.kotlin: KotlinAdapter wires VersionSource + hooks
- adapters.kotlin: KotlinHooks with GradleTaskProbe
- adapters.kotlin: KotlinLifecycle with real-semver bump and gradle.properties write
- adapters.python: Hooks aggregator — exposes existing hooks as Hook tuple
- adapters.python: PyprojectVersionSource — reads [project] version
- adapters.python: PythonAdapter + PythonLifecycle
- adapters.swift: GitTagVersionSource reads version from git tags
- adapters.swift: Package.swift platforms directive parser
- adapters.swift: SwiftAdapter wires VersionSource + hooks
- adapters.swift: SwiftHooks aggregator
- adapters.swift: SwiftLifecycle with constructor-injected methods
- adapters.web: 4 CLI hooks with JSON parsing, \_resolve() resolver, WebHookError on missing CLI
- adapters.web: Detection guard (package.json OR [tool.crackerjack.web] opt-in)
- adapters.web: Tier 1 Jinja formatter (raw-source ops + lex validation; Tier 2 deferred)
- adapters.web: WebAdapter wires detection + 4 hooks into Capabilities
- adapters: Foundation types — LanguageAdapter Protocol + Capabilities
- adapters: Register Web entry-point + add jinja2>=3.1.6 direct dep
- adapters: Registry — entry-point discovery
- core: Language_detector — adapter auto-detect
- mcp: Check_web_lint (read-only) + format_jinja_templates (dry_run default, Web guard, symlink safe)
- mcp: Kotlin_bump_version + kotlin_list_hooks + Phase 2 carry-over auth fixes
- mcp: Language_tools group — Swift lifecycle + hooks + detect
- mcp: Phase 1 server-published skills (list_skills + get_skill)
- mcp: Phase 3 server-published agents (list_agents + get_agent + AgentMetadata schema)
- Register Kotlin entry-point under crackerjack.language_adapters
- Register Swift entry-point under crackerjack.language_adapters
- skills_signer: Phase 1.5 ed25519 signing infrastructure for crackerjack

### Changed

- mcp: Remove obsolete mahavishnu_tools + workspace_tools modules

### Fixed

- mcp: Drop str_strip_whitespace from AgentMetadata config (B-6 hash-pin)
- phase2: Final-review cleanups (dead code, fake-green test, CHANGELOG registry fix note)
- phase2: Restore swift_hooks() Package.swift validation (CF-4 regression)
- phase3: Task 2 trailing newlines + drop dead gradle_properties_version_source factory
- phase3: Task 4 trailing newlines + widen gh_release return to str | None (Rev 2 Ruling 11)
- phase3: Task 5 trailing newlines
- phase3: Task 6 trailing newlines
- phase3: Task 7 trailing newlines
- scripts: Update \_frontmatter_apply_C1.py to current archive paths (Batch A from 2026-09-09 audit)
- services.pool_router: Drop stale 'vulture' mapping (replaced by skylos)
- services.pool_router: Drop stale 'vulture' reason entry
- swift+registry: Phase 2 Task 7 review fixes

### Documentation

- adapters.web: Clarify \_delimiters_match_source is one-directional (drop 'or vice versa' claim)
- Add 3 missing CHANGELOG entries + archive reference CHANGELOG (Cat E from 2026-09-09 audit)
- Add docs/assets/images/ + .scratch/ convention
- agents: Flag python -m crackerjack as canonical in-repo invocation
- Archive 9 orphaned remediation/audit files (Cat F from 2026-09-09 audit)
- archive: Fix scope claim, removal date, full file enumeration, PROVIDER_ARCHITECTURE path (Batch A from 2026-09-09 audit)
- audit: Add frontmatter to 4 phase plans (Cat K-followup)
- audit: Add Rulings 11-13 to SDD ledger (post-2nd-reviewer follow-up)
- audit: Correct CLI flag/subcommand/env drift in 4 more files (Cat B)
- audit: Correct MAHAVISHNU_POOL_INTEGRATION factual errors (Cat H-fix)
- audit: Correct MAHAVISHNU_POOL_QUICKSTART factual errors (Cat H-fix)
- audit: Correct Web hooks overclaim (Cat C-followup)
- audit: Extend Cat B to 4 active files + add 2 env vars to README (Cat B-followup)
- audit: Fix 4 residual --ai-fix examples + 2 broken MCP spec links (post-Batch-P inline cleanup)
- audit: Fix regenerate_plan_index.py fidelity defect (Ruling 14)
- audit: Flip docs/guides/{AGENTS,CLAUDE}.md to real files; root becomes symlinks (Ruling 12)
- audit: Patch 4 in-place files for deleted AI-fix surface (Cat F-followup)
- audit: Populate SDD ledger with landed-task summary
- audit: Record post-reviewer-round commits + Ruling 14 in SDD ledger
- audit: Restore YAML frontmatter on docs/reference/CHANGELOG.md (Cat E-followup)
- changelog: Phase 1 — LanguageAdapter foundation
- changelog: Phase 2 — Swift adapter + real SwiftPM fixture
- changelog: Phase 3 — Kotlin/Gradle adapter + real Gradle fixture
- Clarify workspace_tools Phase-3 deferral in MCP spec
- Correct 8 MCP spec drifts, AI config path, CHANGELOG frontmatter+dedup (Batch M from 2026-09-09 audit)
- Correct CLI flag/subcommand/env drift (Cat B from 2026-09-09 audit)
- Fix 6 dead internal links (Cat I from 2026-09-09 audit)
- Fix tool/CLI references in pool+cli+quickstart docs (Batch P from 2026-09-09 audit)
- mcp: Document 4-step tool registration pipeline
- OLLAMA_PROVIDER: Strike-through archived Qwen/Provider Architecture links (Batch A from 2026-09-09 audit)
- plan: Phase 1 — foundation + Python refactor
- plan: Phase 2 — Swift adapter Rev 2 (post-multi-agent review)
- plan: Phase 2 — Swift lifecycle + hooks + MCP tools
- plans: Phase 2 — 8-lens multi-agent review findings
- plans: Phase 3 Kotlin/Gradle adapter plan (Rev 2, post-8-lens review)
- plans: Phase 3 — 8-lens multi-agent review findings
- plans: Phase 4 plan Rev 2 + 8-lens review files
- plans: Phase 4 Rev 2 amendments (9th-lens integration fixes)
- plans: Phase 4 Rev 2 integration / spec fidelity / cross-adapter lens review
- plans: Phase 4 Web (CSS/HTML/JS/TS) adapter plan
- plans: Regenerate PLAN_INDEX after archive + phase-plan shipped updates (Batch A from 2026-09-09 audit)
- Push Phase 4 web adapter docs into README/CLI_REFERENCE/api reference (Cat C from 2026-09-09 audit)
- Reclassify 15 archived files to status:archived, role:historical (Batch A from 2026-09-09 audit)
- Refresh archive count to 47 files (Cat F-followup from 2026-09-09 audit)
- Regenerate PLAN_INDEX.md (Cat K from 2026-09-09 audit)
- Repair 10+2+3 broken anchor slugs (Cat J from 2026-09-09 audit)
- Restore YAML frontmatter on 183 files (Cat A from 2026-09-09 audit)
- reviews: 11-agent multi-language extension spec review
- Rewrite MAHAVISHNU_POOL_INTEGRATION.md to reflect current reality (Cat H from 2026-09-09 audit)
- Rewrite MAHAVISHNU_POOL_QUICKSTART.md to reflect current reality (Cat H from 2026-09-09 audit)
- Rewrite MCP_TOOLS_SPECIFICATION.md to match profiles.py (Cat D from 2026-09-09 audit)
- schemas: Add 'archived' lifecycle value (Ruling 11)
- spec: Crackerjack multi-language extension (Phase 0 design)
- spec: Rev 2 — incorporate 11-agent review findings
- symbiotic-ecosystem: Fix mdformat by changing 8 illustrative code fences to text
- Track the 2026-09-09 audit report on the remediation branch
- Update ADR-001 port stance to match live 8696 WS (Cat G from 2026-09-09 audit)

### Testing

- adapters.registry: Fix mock iteration pattern
- adapters.web: Use double-dash separator for npx tsc to bypass npm 12 flag-parsing
- adapters.web: Web-vanilla fixture + golden-master Jinja corpus + Phase 4 CHANGELOG
- phase3: Add fixture-reference test for gradle-vanilla (final-review Important)

### Internal

- Gitignore report.txt (crackerjack test selection output)

## [Unreleased]

### Added (Phase 4)

- Web language adapter (`crackerjack.adapters.web`): activates on projects with
  `package.json` at root OR `[tool.crackerjack.web] enabled = true` opt-in.
- 4 CLI hooks: `web.stylelint`, `web.eslint`, `web.tsc`, `web.html_validate`.
  Each emits issues via JSON output parsing (`stylelint -f json`,
  `eslint -f json`, `html-validate -f json`, `tsc --noEmit` line-oriented).
  When the CLI is unresolvable, `WebHookError` is raised with install
  instructions (Swift/Kotlin precedent — no Python fallbacks).
- Jinja template formatter (`format_template`): Tier 1 only (trailing newline
  - no trailing whitespace + preserve `{%-` / `-%}` markers). Uses
    `Environment.lex()` as a syntax-validation gate; Tier 2 normalization
    (`[tool.crackerjack.jinja] normalize = true`) is deferred.
- 2 new MCP tools: `check_web_lint` (read-only, returns hook metadata) and
  `format_jinja_templates` (mutation, `dry_run=True` default, per-project
  delimiter config from `[tool.crackerjack.jinja]`, symlink guard).
- `jinja2>=3.1.6` direct dependency (was previously transitive).

### Changed

- `crackerjack.language_adapters` entry-point group now includes the Web adapter
  (joining Python, Swift, and Kotlin from earlier phases).
- **BREAKING**: Rename `BodaiCLIBase` → `OneiricCLIBase` (oneiric 0.20)

### Not yet shipped

- Tier 2 normalization (`[tool.crackerjack.jinja] normalize = true`).

- Shared `jinja-test-fixtures/` Bodai sibling package (spec line 420).

- PyCharm parity script (spec Jinja F10).

- CLI subcommand `crackerjack web jinja format` (CLI mirror per spec).

- Multi-language extension foundation (Phase 1): new `crackerjack/adapters/`
  package with `LanguageAdapter` Protocol, `LanguageAdapterBase` ABC,
  `Capabilities` / `Hook` / `Lifecycle` types, and a `PythonAdapter`
  that wraps the existing Python lifecycle. No CLI behavior change;
  all 11K+ existing tests pass. Spec: dd9d9c05.

- Swift language adapter (Phase 2): GitTagVersionSource reads version from
  `git describe --tags --match "v*"`; lifecycle bumps via git tags only
  (no Package.swift mutation in v1); hooks include swift test/build
  (NO `-destination` flag — swift test doesn't accept it; iOS-only packages
  need xcodebuild test, which is out of Phase 2 scope), swift format
  (swift-format preferred over built-in swift format), and swift package
  update. Three new MCP tools: swift_bump_version (mutation; requires auth
  per spec MCP F5 + path validation against MAHAVISHNU_PROJECT_ROOTS),
  swift_list_hooks (renamed from swift_run_hooks in Rev 1; returns metadata,
  doesn't execute), detect_languages. `crackerjack.language_adapters`
  entry-point group now registers both Python and Swift adapters. Spec:
  dd9d9c05. Also includes a fix to
  `crackerjack.adapters.registry.discover_adapters()` that now
  instantiates class entry points before indexing them, so adapter
  detection returns instances (not classes) in Phase 2 as well.

- Kotlin/Gradle language adapter (Phase 3): GradlePropertiesVersionSource reads version from
  gradle.properties (keys: pluginVersion, projectVersion, version) with fallback to
  build.gradle.kts scan and `./gradlew properties` as source of truth. Lifecycle bumps via
  gradle.properties write (NOT build.gradle.kts); real-semver `_bump` semantics preserving
  pre-release qualifiers (`-SNAPSHOT`, `-RC1`) and build metadata. Three hooks with
  Gradle task probing: kotlin.ktlint (`./gradlew ktlintCheck`), kotlin.detekt
  (`./gradlew detekt`), kotlin.test (`./gradlew test`); absent tasks filtered with
  logged warning. All Gradle invocations pass `--no-daemon --no-configuration-cache` for
  CI reliability. Two new MCP tools: kotlin_bump_version (mutation; requires auth per
  spec MCP F5 + path validation; per-invocation check), kotlin_list_hooks (read-only;
  returns hook metadata after task probing). `crackerjack.language_adapters` entry-point
  group now registers Python, Swift, and Kotlin adapters. New fixture at
  `tests/fixtures/gradle-vanilla/` exercises the full lifecycle end-to-end.

## [0.80.8] - 2026-09-07

### Changed

- Patch version bump during Phase 4 Web adapter rollout (see [Unreleased] above)

## [0.80.7] - 2026-09-07

### Changed

- Patch version bump during Phase 4 Web adapter rollout (see [Unreleased] above)

## [0.80.6] - 2026-09-07

### Changed

- Patch version bump during Phase 4 Web adapter rollout (see [Unreleased] above)

## [0.80.5] - 2026-09-07

### Build

- Include templates/GITIGNORE_BODAI.md in wheel

## [0.80.4] - 2026-09-07

### Added

- Bodai fleet .gitignore conformance check + canonical snippet

### Fixed

- gitignore-conformance: Refurb lint + restore template from mdformat

## [0.80.3] - 2026-09-06

### Testing

- adapters/type: Cover pyright.py (41 tests)
- Cover cli/lifecycle_handlers.py (12 tests)
- executors: Cover cached_hook_executor.py (46 tests)
- executors: Cover process_monitor.py (42 tests)
- fixers: Cover ast_transform/patterns/early_return.py (49 tests)
- mcp/tools: Cover eventbridge_tools.py (14 tests)
- Raise checks/release_audit.py to 94% (81 tests)
- Raise executors/tool_proxy.py to 99% (72 tests)
- services: Cover backup_service.py (42 tests)
- services: Cover pattern_cache.py (44 tests)

## [0.80.2] - 2026-09-06

### Testing

- Cover cli/clone_cli (170 → 100%)
- Cover mcp/tools/mahavishnu_tools (95 → 100%)
- Cover memory/git_metrics_collector, integration/mahavishnu, sop/cli
- Cover server.py (105 → 100%)
- Cover services/prompt_evolution (137 → 100%)
- Cover services/quality/pattern_cache (157 → 100%)
- Cover services/workflow_optimization (105 → 100%)
- Cover services/zuban_lsp_service (99% line coverage)
- Drive prompt_evolution + workflow_optimization to 100%
- Raise cli/handlers/docs_commands.py to 98% (35 tests)
- Raise cli/handlers/main_handlers.py to 98% (26 tests)
- Raise fixers/formatting.py to 100% (75 tests)
- Raise integration/akosha_learning.py to 99% (37 tests)
- Raise mcp/service_watchdog.py to 99% (74 tests)
- Raise quality/anti_ai_flavor{,\_adapter}.py to 100% (38 tests)
- Raise services/anomaly_detector.py to 97% (41 tests)
- Raise services/server_manager.py to 99% (37 tests)
- Raise tools/ty_audit.py to 98% (45 tests)
- Raise tools/ty_cleanup.py to 99% (67 tests)
- server_manager: Fix codespell 'expection' -> 'exception' in module docstring

## [0.80.1] - 2026-09-06

### Fixed

- coverage: Defer docstring_extractor import via PEP 562 __getattr__
- decorators: Pass eval_str=True to inspect.signature in validate_args
- decorators: Suppress retry_on_error warning on final attempt
- tool_commands: Filter \_build_targets to existing directories
- Validate_docstring_quality returns violations list (CLI was broken)

### Documentation

- decorators: Document handle_network_errors scope (stdlib-only, no requests)

### Testing

- Add coverage for \_git_utils (12% → 97%)
- Add coverage for connection_pool (28% → 100%)
- Add coverage for decorators/error_handling (0% to 99%)
- Add coverage for decorators/patterns (15% → 98%)
- Add coverage for docstring_extractor (12% → 97%)
- Add coverage for error_handling_decorators (10% to 96%)
- Add coverage for metrics (24% → 100%)
- Add coverage for pip_audit_ignores (13% -> 100%)
- Add coverage for ToolExecutionError (10% → 100%)
- Cover git_metrics_integration stub and improvement_overseer
- Extend coverage for 12 low-coverage modules (~140 lines, 107 tests)
- Extend coverage for config/hooks (43% → 100%)
- Extend coverage for config/loader (85% → 99%)
- Extend coverage for fix_plan (62% → 100%)
- Extend coverage for git_analytics (96% → 100%)
- Extend coverage for health_check (44% → 100%)
- Extend coverage for models/config (58% → 100%)
- Extend coverage for models/enums (58% → 100%)
- Extend coverage for patterns/core (62% → 100%)
- Extend coverage for profile_loader (52% → 100%)
- Extend coverage for qa_config (89% → 100%)
- Extend coverage for security_logger (63% → 100%)
- Extend coverage for session_metrics (98% → 100%)
- Extend coverage for timeout_manager (23% → 99%)
- Extend coverage for tool_commands (55% → 100%)
- Extend coverage for validation_contracts (95% → 100%)
- release_audit: Drop redundant 'is True'/'is False' per refurb FURB149
- Rename 'strat' and 'te' to satisfy codespell fast hook
- websocket: Fix tls_config tests for module-reload isolation

## [0.80.0] - 2026-09-06

### Added

- crackerjack: Add release-audit check for CHANGELOG/CLAUDE.md consistency
- crackerjack: Hook release-audit into publish_manager pre-publish validation
- deps: Swap pip-audit for osv-scanner in fast hooks
- hooks: Add universal per-file-ignores starter pack for scripts/examples
- hooks: Add universal per-file-ignores starter pack for scripts/examples
- hooks: Extend codespell + tc-refs targets to scripts/ and examples/
- hooks: Extend ruff-check + ruff-format to scripts/ and examples/
- Revert "feat(hooks): add universal per-file-ignores starter pack for scripts/examples"

### Changed

- Extract helpers from PublishManagerImpl.bump_version (C901)

### Fixed

- Add positive controls for per-file-ignores integration tests
- crackerjack: Handle <repo>: Add <symbol> prefix in CHANGELOG parser
- crackerjack: Require internal dot in CHANGELOG symbol tail
- crackerjack: Tighten release-audit parsers to reduce false positives
- deps: Post-review polish for osv-scanner swap
- release-audit: Match dataclass fields with type annotations
- types: Narrow recommendation to None-safe in \_resolve_bump_type (ty)

### Documentation

- CLAUDE.md: Cross-reference MCP backend wiring discipline (Bodai-wide)
- Scripts/examples coverage rollout verification report

### Internal

- Address parked refurb FURB findings (F4 follow-up)
- tests: Clean up ruff violations in test_audit_type_checking_runtime_refs

## [0.79.1] - 2026-09-04

### Fixed

- hooks: Tc-refs Issues column shows real N, not 1

## [0.79.0] - 2026-09-04

### Fixed

- hooks: Report truthful tc-refs count (256 → 173)
- hooks: Tc-refs clean repo no longer flagged as failed

## [0.78.0] - 2026-09-01

### Added

- hooks: Promote audit-type-checking-runtime-refs from comprehensive-weekly to fast
- tools: Add audit_type_checking_runtime_refs AST check + comprehensive hook
- tools: Sync audit_type_checking_runtime_refs to v2 — Pattern B variants + cluster summary

### Fixed

- Move TYPE_CHECKING-only imports to runtime scope

### Testing

- Remove stale xfail test referencing removed orchestration module

## [0.77.0] - 2026-08-29

### Added

- **BREAKING:** crackerjack: Rename BodaiCLIBase to OneiricCLIBase

### Changed

- crackerjack: Bump oneiric floor to >=0.20 for OneiricCLIBase
- Deprecate crackerjack.interactive (Plan Task 3.2.4)

## [0.76.2] - 2026-08-28

### Added

- crackerjack: Adopt BodaiCLIBase + real doctor/health (Phase 3 Task 4.5)
- crackerjack: Bodai.apps entry-point (Phase 5.1)

### Fixed

- ty: Suppress unresolved-import for fallback toml import
- Update Claude Code MCP docs URL to current canonical location

### Documentation

- readme: Bump Python badge from 3.13+ to 3.14+

### Testing

- guard: Assert all Bodai repos use hatchling build backend

### Internal

- deps: Bump oneiric floor to >=0.19.1

## [0.76.1] - 2026-08-25

### Fixed

- crackerjack: Scope refurb to inner package dir, not repo root

## [0.75.8] - 2026-08-25

### Changed

- crackerjack: Migrate MCP imports to fastmcp package (v3 API)

### Fixed

- git: Revert staged files to HEAD + kill child on timeout
- workflow: Preserve error context + verbose detail dump in \_PhaseTask

### Internal

- crackerjack: Drop direct mcp SDK dependency (transitive only)
- crackerjack: Drop mcp\<2 upper bound (v1 imports migrated)
- crackerjack: Pin mcp\<2 to defer v2 SDK migration

## [0.75.7] - 2026-08-24

### Fixed

- preflight: Restore ruff_unsafe_fixes=True default

## [0.75.5] - 2026-08-24

### Fixed

- preflight: Restore ruff_unsafe_fixes=True default

## [0.75.4] - 2026-08-24

### Added

- preflight: Default ruff_unsafe_fixes=True; bump to 0.75.4

## [0.75.2] - 2026-08-24

### Added

- security: Betterleaks scans from git root and auto-discovers config
- Standardize bootstrap_baseline_tools at crackerjack/mcp/server_core.py

### Changed

- Adopt mcp_common apply_tool_profile with CRACKERJACK_TOOL_PROFILE

### Fixed

- crackerjack: Add trailing newline to tool-profile-rationale.md
- crackerjack: Align enable_ty default to True across cli/models
- crackerjack: Collapse lychee Rust traceback frames into single issue
- crackerjack: Create annotated git tag in create_git_tag_local
- crackerjack: Escape entry content in changelog preview + add bump rollback
- crackerjack: Gate pytest-snob behind a 'snob' dependency group
- crackerjack: Handle list-typed error["type"] in semgrep PartialParsing events
- crackerjack: Mirror unhashable-path fix on async semgrep parser
- crackerjack: Remove stale 'will fail to import' NOTE from autofix_coordinator
- crackerjack: Repair broken YAML frontmatter in commands/\*.md
- crackerjack: Resolve 2 pre-existing test failures in fixer return-value-contract
- crackerjack: Rewrite type-ignore mentions in comments to satisfy ty
- crackerjack: Round 1 reviewer fixes for W2a MCP tool-profile retrofit
- crackerjack: Skip non-string paths in semgrep JSON line parser
- crackerjack: Skip_hooks + adapter_observability — 2 tests
- crackerjack: Sync version stamps (2026-08-19)
- crackerjack: Test_models_focused + test_config + test_validate — 4 tests
- crackerjack: Ty + refurb errors in test_creation/test_specialist/hook_executor
- executors: Dispatch ParserFactory as default fallthrough in async \_parse_hook_output
- executors: Populate structured issues in check-added-large-files parser path
- executors: Use extract_issue_lines filter in async raw-fallback
- executors: Use extract_issue_lines in sync path raw-fallback
- link-checker: Strip inline-code spans before extracting markdown links
- parsers: Extend extract_issue_lines separator coverage + log ruff-check alias
- tools: Prune noise dirs when loading .gitignore spec
- types: Resolve unused ty:ignore directives and None callable error

### Performance

- link-checker: Bypass python-side gitignore filter (~62x speedup)

### Documentation

- crackerjack: Add Tool Profile System subsection to CLAUDE.md (W2a backfill)
- crackerjack: Fix documented-but-not-wired audit findings (2026-08-19)
- crackerjack: Refresh stale hook and adapter counts (2026-08-19)
- crackerjack: Remove orphan decision-framework diagram (2026-08-19)

### Testing

- crackerjack: Add doc-drift CI guard (2026-08-19)

### Internal

- Bump requires-python to >=3.14
- Bump version to 0.73.5
- Bump version to 0.74.0
- Bump version to 0.74.1
- Bump version to 0.74.2
- Bump version to 0.74.3
- Bump version to 0.74.4
- Bump version to 0.75.0
- claude-md: Add oneiric action-kit discovery breadcrumb
- crackerjack: Bump tool-config pins from 3.13 to 3.14
- crackerjack: Dedupe PyPI auth message + match paren colors
- crackerjack: Fix malformed Rich closing tags `[/ color]` → `[/color]`
- crackerjack: Fix Rich markup typos for multi-word tags `[/ bold red]`
- crackerjack: Fix Rich markup typos in tests/ (single-word tags)
- crackerjack: Remove orphan .backup files from agents/ + update README

## [0.75.0] - 2026-08-24

### Fixed

- crackerjack: Gate pytest-snob behind a 'snob' dependency group
- crackerjack: Handle list-typed error["type"] in semgrep PartialParsing events
- crackerjack: Mirror unhashable-path fix on async semgrep parser
- crackerjack: Skip non-string paths in semgrep JSON line parser

### Internal

- Bump requires-python to >=3.14
- claude-md: Add oneiric action-kit discovery breadcrumb
- crackerjack: Bump tool-config pins from 3.13 to 3.14

## [0.74.4] - 2026-08-22

### Fixed

- link-checker: Strip inline-code spans before extracting markdown links
- tools: Prune noise dirs when loading .gitignore spec

## [0.74.3] - 2026-08-22

### Performance

- link-checker: Bypass python-side gitignore filter (~62x speedup)

## [0.74.2] - 2026-08-21

### Added

- security: Betterleaks scans from git root and auto-discovers config

## [0.74.1] - 2026-08-21

### Fixed

- types: Resolve unused ty:ignore directives and None callable error

## [0.74.0] - 2026-08-20

### Added

- Standardize bootstrap_baseline_tools at crackerjack/mcp/server_core.py

### Changed

- Adopt mcp_common apply_tool_profile with CRACKERJACK_TOOL_PROFILE

### Fixed

- crackerjack: Add trailing newline to tool-profile-rationale.md
- crackerjack: Align enable_ty default to True across cli/models
- crackerjack: Collapse lychee Rust traceback frames into single issue
- crackerjack: Create annotated git tag in create_git_tag_local
- crackerjack: Remove stale 'will fail to import' NOTE from autofix_coordinator
- crackerjack: Repair broken YAML frontmatter in commands/\*.md
- crackerjack: Resolve 2 pre-existing test failures in fixer return-value-contract
- crackerjack: Rewrite type-ignore mentions in comments to satisfy ty
- crackerjack: Round 1 reviewer fixes for W2a MCP tool-profile retrofit
- crackerjack: Skip_hooks + adapter_observability — 2 tests
- crackerjack: Sync version stamps (2026-08-19)
- crackerjack: Test_models_focused + test_config + test_validate — 4 tests
- crackerjack: Ty + refurb errors in test_creation/test_specialist/hook_executor
- executors: Dispatch ParserFactory as default fallthrough in async \_parse_hook_output
- executors: Populate structured issues in check-added-large-files parser path
- executors: Use extract_issue_lines filter in async raw-fallback
- executors: Use extract_issue_lines in sync path raw-fallback
- parsers: Extend extract_issue_lines separator coverage + log ruff-check alias

### Documentation

- crackerjack: Add Tool Profile System subsection to CLAUDE.md (W2a backfill)
- crackerjack: Fix documented-but-not-wired audit findings (2026-08-19)
- crackerjack: Refresh stale hook and adapter counts (2026-08-19)
- crackerjack: Remove orphan decision-framework diagram (2026-08-19)

### Testing

- crackerjack: Add doc-drift CI guard (2026-08-19)

### Internal

- crackerjack: Remove orphan .backup files from agents/ + update README

## [0.73.5] - 2026-08-17

### Added

- crackerjack: Add jsdom dev dep for mermaid CI guard
- crackerjack: Add mermaid-render pytest test + check-mermaid CLI subcommand
- crackerjack: Add mermaid.parse() validator (services + JS runner)

### Fixed

- crackerjack: __init__.py:65 — drop stale 0.19.8 fallback literal
- crackerjack: Adapters/type/README.md — correct default from Zuban to Ty
- crackerjack: CLAUDE.md:33 — replace '12 agents' with MCP tool count
- crackerjack: Correct fabricated MCP tool name + drop deleted stubs from tests
- crackerjack: Correct false "Used In: CLAUDE.md" in diagram index
- crackerjack: Correct README ASCII architecture diagram (Agent Orchestrator → PhaseCoordinator)
- crackerjack: Drop list_skills and find_best_skill from read-groups diagram
- crackerjack: Mark AI Auto-Fix Engine as removed (2026-08-12)
- crackerjack: Mark SKILL_SYSTEM + ADR-002 + MEMORY_ARCHITECTURE diagrams as post-removal
- crackerjack: QUICKSTART.md:212,215,216,219,268 — drop broken --ai-fix invocations
- crackerjack: QWEN.md:37,74 — drop '12 agents' claim + remove broken --ai-fix example
- crackerjack: Regenerate MEMORY_ARCHITECTURE schema map against surviving stores
- crackerjack: Remove orphaned diagram entries from README after git rm
- crackerjack: Rename Over participant to Ovsr in failure flow sequence
- crackerjack: Rename Over participant to Ovsr in self-improvement sequence
- crackerjack: Revert ai-agent-orchestration.png caption to pre-removal wording
- crackerjack: Settings/qwen.example.yaml:9 — drop broken --ai-fix comment
- crackerjack: Unescape quote in skills-ecosystem-mermaid Q node label
- crackerjack: Update adapter-taxonomy + quality-hooks captions for post-removal state
- crackerjack: Update failure flow to surviving failure_recorder path
- crackerjack: Use jsdom for DOM environment in mermaid validator

### Documentation

- audit: Apply 2026-08-12 drift fixes
- crackerjack: Drop stale Zuban mention from CLI reference example
- crackerjack: Drop stale Zuban mention from Comprehensive Hooks list

### Internal

- crackerjack: Git rm oneiric-skills-integration.mmd (unconsumable + stale)
- crackerjack: Git rm orphan agent-selection.png and layered-architecture.png
- crackerjack: Git rm skills-ecosystem-mermaid.md (entirely stale)
- Gitignore runtime artifacts + untrack previously-tracked cache files (bodai cleanup 2026-08-17)
- gitignore: Drop stale coverage-ratchet negation (bodai 2026-08-17)
- Untrack previously-tracked runtime artifact cache files (bodai cleanup 2026-08-17)
- Widen DEFAULT_SKIP_DIRS to include .crackerjack + uv

## [0.73.2] - 2026-08-12

### Fixed

- Clear 6 ty failures across autofix + skills + analytics
- fast-hooks: Clear 4 crackerjack fast-hook lint failures
- file-lifecycle: BatchFileOperations.close() missing since ef49d8fe
- hooks: Restore ty as the default-active type checker
- pyscn: Default skip_cyclomatic=False so parser returns issues
- Remove syrupy from COMPREHENSIVE_HOOKS (restores 35c7ccb3)
- Replace pydantic Field() misused as mutable default in 6 places
- test/mcp: WorkflowOptions fixtures + MCP SDK ClientSession drift
- workflow-executor: Restore truncated TODO for coverage improvement

### Testing

- Assert ZubanLSPConfig disabled-by-default (ty replaces zuban)
- check_jsonschema: Align \_process_file signature with production
- cleanup: Align 5 final failures with current production
- Fix stale FAST_HOOKS count assertion (17 -> 16)
- misc: Align fixtures with production behavior
- tool-registry: Update counts and tier lists to match current state
- utility-tools: Use UTC-aware datetime to match production parser
- websocket: Align with 6bfaa1af honest-stub + canonical-permission fixes
- workflow-executor: Remove dead TestAttemptCoverageImprovement class

## [0.73.0] - 2026-08-11

### Added

- Add skills refresh typer sub-app for cron use
- Adopt coverage-ratchet at current coverage
- ai-fix-loop: Implement Fix phase
- ai-fix-loop: Implement Snapshot phase
- ai-fix-loop: Implement Verify phase
- ai-fix-loop: Passive Akosha fix-outcome logging (write-only, per fix)
- ai-fix-loop: Task 6 — stop conditions, rollback, diff sanity, audit log
- ai-fix-loop: Workflow script skeleton + .gitignore allow-rule
- audit: Add skills subcommand with --json and --fail flags
- ratchet: Add lower_baseline, mirror_to_pyproject, report_status
- ratchet: CLI commands init, status, lower, migrate
- refactor: Remove AI-fix subsystem + verify clean test suite
- ruff: Dirty-tree guard + bak-sibling rollback
- skills: Extract reusable skill-health probe with typed report
- Surface Ruff exit-code 2; add golden-diff test
- Wire HookSettings.ruff_unsafe_fixes into ruff-check
- Wire ratchet into test-stage integration

### Changed

- Remove skill-coverage from FAST_HOOKS

### Fixed

- ai-fix-loop: Address 5 deferred LOW findings
- ai-fix-loop: Apply post-review fixes (CRITICAL + HIGH + MEDIUM)
- ai-fix-loop: Apply remaining LOW review findings
- cli: Register coverage-ratchet subcommand in main dispatcher
- ratchet: Fix array double-comma + mirror to coverage.report block
- ratchet: Handle array-form addopts in mirror_to_pyproject
- ratchet: Preserve full float precision in update_coverage_requirement
- ratchet: Restore correct ⚠️ emoji bytes in init CLI
- skills: Align \_post_json signature with call site; add regression test; trailing newlines
- test-manager: Wire run_with_ratchet_check into \_process_coverage_ratchet
- Wire dirty-tree guard into production ruff path

### Documentation

- ruff: Document safe-by-default fix policy
- skills: Document refresh cadence + ops crontab example
- spec: Coverage-ratchet ecosystem standardization
- superpowers: Implementation plan for ai-fix external loop + Akosha hook
- superpowers: Implementation plan for ai-fix removal + fixer extraction
- superpowers: Preflight amendments — initial-issue-count guard + parser normalization
- superpowers: Revise ai-fix-loop plan with critical + major review findings
- superpowers: Spec for ai-fix removal + external loop replacement
- superpowers: Task 1 verification amendments — clean-state + exit-code semantics
- Update CLAUDE.md for external ai-fix-loop workflow (replaces --ai-fix section)

### Testing

- Add wrapper-execution tests for ratchet gate
- ai-fix-loop: Add end-to-end acceptance runbook, verified against real repo state
- ratchet: E2e adoption test for mcp-common
- Remove stale xfail markers, delete unimplemented-method tests, harden sandbox fixture
- skills: Add CLI integration test scaffold and CI wiring

### Build

- deps: Pin ruff==0.16.0

### Internal

- gitignore: Allow .coverage-ratchet.json to be tracked
- hooks: Delete obsolete skill-coverage hook + tests
- ratchet: Remove temporary migrate CLI
- ratchet: Trim trailing whitespace in init CLI
- ruff: Drop redundant noqa: E501 suppressions + unused-var cleanup

## [0.72.0] - 2026-08-11

### Added

- Add skills refresh typer sub-app for cron use
- Adopt coverage-ratchet at current coverage
- ai-fix-loop: Implement Fix phase
- ai-fix-loop: Implement Snapshot phase
- ai-fix-loop: Implement Verify phase
- ai-fix-loop: Passive Akosha fix-outcome logging (write-only, per fix)
- ai-fix-loop: Task 6 — stop conditions, rollback, diff sanity, audit log
- ai-fix-loop: Workflow script skeleton + .gitignore allow-rule
- audit: Add skills subcommand with --json and --fail flags
- ratchet: Add lower_baseline, mirror_to_pyproject, report_status
- ratchet: CLI commands init, status, lower, migrate
- refactor: Remove AI-fix subsystem + verify clean test suite
- ruff: Dirty-tree guard + bak-sibling rollback
- skills: Extract reusable skill-health probe with typed report
- Surface Ruff exit-code 2; add golden-diff test
- Wire HookSettings.ruff_unsafe_fixes into ruff-check
- Wire ratchet into test-stage integration

### Changed

- Remove skill-coverage from FAST_HOOKS

### Fixed

- ai-fix-loop: Address 5 deferred LOW findings
- ai-fix-loop: Apply post-review fixes (CRITICAL + HIGH + MEDIUM)
- ai-fix-loop: Apply remaining LOW review findings
- cli: Register coverage-ratchet subcommand in main dispatcher
- ratchet: Fix array double-comma + mirror to coverage.report block
- ratchet: Handle array-form addopts in mirror_to_pyproject
- ratchet: Preserve full float precision in update_coverage_requirement
- ratchet: Restore correct ⚠️ emoji bytes in init CLI
- skills: Align \_post_json signature with call site; add regression test; trailing newlines
- test-manager: Wire run_with_ratchet_check into \_process_coverage_ratchet
- Wire dirty-tree guard into production ruff path

### Documentation

- ruff: Document safe-by-default fix policy
- skills: Document refresh cadence + ops crontab example
- spec: Coverage-ratchet ecosystem standardization
- superpowers: Implementation plan for ai-fix external loop + Akosha hook
- superpowers: Implementation plan for ai-fix removal + fixer extraction
- superpowers: Preflight amendments — initial-issue-count guard + parser normalization
- superpowers: Revise ai-fix-loop plan with critical + major review findings
- superpowers: Spec for ai-fix removal + external loop replacement
- superpowers: Task 1 verification amendments — clean-state + exit-code semantics
- Update CLAUDE.md for external ai-fix-loop workflow (replaces --ai-fix section)

### Testing

- Add wrapper-execution tests for ratchet gate
- ai-fix-loop: Add end-to-end acceptance runbook, verified against real repo state
- ratchet: E2e adoption test for mcp-common
- Remove stale xfail markers, delete unimplemented-method tests, harden sandbox fixture
- skills: Add CLI integration test scaffold and CI wiring

### Build

- deps: Pin ruff==0.16.0

### Internal

- gitignore: Allow .coverage-ratchet.json to be tracked
- hooks: Delete obsolete skill-coverage hook + tests
- ratchet: Remove temporary migrate CLI
- ratchet: Trim trailing whitespace in init CLI
- ruff: Drop redundant noqa: E501 suppressions + unused-var cleanup

## [0.71.0] - 2026-08-11

### Added

- Add skills refresh typer sub-app for cron use
- Adopt coverage-ratchet at current coverage
- ai-fix-loop: Implement Fix phase
- ai-fix-loop: Implement Snapshot phase
- ai-fix-loop: Implement Verify phase
- ai-fix-loop: Passive Akosha fix-outcome logging (write-only, per fix)
- ai-fix-loop: Task 6 — stop conditions, rollback, diff sanity, audit log
- ai-fix-loop: Workflow script skeleton + .gitignore allow-rule
- audit: Add skills subcommand with --json and --fail flags
- config: Add ruff_unsafe_fixes / allow_unsafe_fixes knobs
- crackerjack: Add discover_tools meta-tool + wire always-on tools
- crackerjack: Pre-commit skill-coverage gate consuming distilled_skill_health
- ratchet: Add lower_baseline, mirror_to_pyproject, report_status
- ratchet: CLI commands init, status, lower, migrate
- refactor: Remove AI-fix subsystem + verify clean test suite
- ruff: Dirty-tree guard + bak-sibling rollback
- skills: Extract reusable skill-health probe with typed report
- Surface Ruff exit-code 2; add golden-diff test
- Wire HookSettings.ruff_unsafe_fixes into ruff-check
- Wire ratchet into test-stage integration

### Changed

- crackerjack: Deep-dig stash to plan + MEMORY_ARCHITECTURE mapping
- crackerjack: Document second-pass fixes (12→11 stashes, 42→6 fails)
- crackerjack: Triage 12 orphan stashes + 38 failing tests
- Remove skill-coverage from FAST_HOOKS

### Fixed

- ai-fix-loop: Address 5 deferred LOW findings
- ai-fix-loop: Apply post-review fixes (CRITICAL + HIGH + MEDIUM)
- ai-fix-loop: Apply remaining LOW review findings
- autofix: Gate refurb prepass on file-change tracker + force_prepass
- cli: Register coverage-ratchet subcommand in main dispatcher
- contracts: Surface REQUIRED-check failures on QualityGateReport
- crackerjack: 4 small fixes for failing tests + project name in verbose output
- crackerjack: 6 remaining test failures (git_utils + mdformat)
- crackerjack: Wire skill-coverage gate into FAST_HOOKS
- git_history_embedder: Clear module thread-local on close
- hooks: Make ty opt-in via enable_ty (mirror zuban pattern)
- phase_coordinator: Add class-level \_event_publisher default for bare __new__ tests
- plugins: Trust invariants + URL and python-spec defaults
- production: Align string formats with expected test values
- ratchet: Fix array double-comma + mirror to coverage.report block
- ratchet: Handle array-form addopts in mirror_to_pyproject
- ratchet: Preserve full float precision in update_coverage_requirement
- ratchet: Restore correct ⚠️ emoji bytes in init CLI
- ruff: Drop --unsafe-fixes from default hook; close scaffold leak
- security: Add semgrep and secrets-scanner to CRITICAL_HOOKS
- skills: Align \_post_json signature with call site; add regression test; trailing newlines
- skills: Wire failure/timeout EMA + repair skill-tools kwarg
- test-manager: Wire run_with_ratchet_check into \_process_coverage_ratchet
- test_manager: Wrap pkg_path in Path() before CoverageBadgeService
- tests: Apply C-WIRE deferred minors (imports + caplog)
- tests: Patch \_execute_batch instead of \_execute_single_plan
- Update 5 tests to match current production state
- websocket: Canonicalize subscription permission + honest test-status stub
- Wire dirty-tree guard into production ruff path

### Documentation

- audit: Finalize 2026-08-03 orphan-stashes triage to clean-slate state
- Ruff fix-safety policy implementation plan
- ruff: Document safe-by-default fix policy
- skills: Document refresh cadence + ops crontab example
- spec: Add Ruff fix-safety policy design
- spec: Coverage-ratchet ecosystem standardization
- superpowers: Implementation plan for ai-fix external loop + Akosha hook
- superpowers: Implementation plan for ai-fix removal + fixer extraction
- superpowers: Preflight amendments — initial-issue-count guard + parser normalization
- superpowers: Revise ai-fix-loop plan with critical + major review findings
- superpowers: Spec for ai-fix removal + external loop replacement
- superpowers: Task 1 verification amendments — clean-state + exit-code semantics
- Update CLAUDE.md for external ai-fix-loop workflow (replaces --ai-fix section)

### Testing

- Add baseline arg to TestPreflightParallelExecution mocks
- Add wrapper-execution tests for ratchet gate
- ai-fix-loop: Add end-to-end acceptance runbook, verified against real repo state
- mcp_git_analytics: Update 4 stale TypeError assertions to assert successful results
- ratchet: E2e adoption test for mcp-common
- Remove stale xfail markers, delete unimplemented-method tests, harden sandbox fixture
- secure_status_formatter: Fix auth-mask typo (18→16 char expected value)
- skills: Add CLI integration test scaffold and CI wiring

### Build

- deps: Pin ruff==0.16.0

### Internal

- gitignore: Allow .coverage-ratchet.json to be tracked
- hooks: Delete obsolete skill-coverage hook + tests
- ratchet: Remove temporary migrate CLI
- ratchet: Trim trailing whitespace in init CLI
- ruff: Drop redundant noqa: E501 suppressions + unused-var cleanup
- tests: Drop stale comments in test_websocket_auth.py

## [0.70.2] - 2026-07-27

### Added

- Add crackerjack plugin manifest + namespaced commands (additive)
- cli: Docs validate --repo-root with --allow-nonstandard flag
- crackerjack: Add doc_frontmatter_validate MCP tool
- crackerjack: Add docs validate CLI subcommand
- crackerjack: Add FrontmatterValidator service wrapping mahavishnu validator
- crackerjack: Add hook rejecting mypy/ruff-syntax # type: ignore comments
- crackerjack: Validate frontmatter in doc cleanup phase
- frontmatter: Bulk-convert 38 crackerjack docs to v1 schema
- pypi_auth: \_keyring_get_raw() — unmasked keyring subprocess helper
- pypi_auth: EnvVarAuthProvider and KeyringAuthProvider
- pypi_auth: PyPIAuth opaque wrapper + Protocol + discover_auth()
- pypi_auth: TrustedPublishingProvider for OIDC-based auth
- Remove legacy slash_commands/; crackerjack plugin is canonical
- tools: Add get_git_root helper to \_git_utils with tests

### Changed

- Call validator module in-process instead of subprocess
- mdformat: Use Path.open() instead of open() (FURB117)
- Move validate_document_frontmatter.py into crackerjack.services.frontmatter
- publish: Use PyPIAuth abstraction; remove old auth pipeline
- secure_path: Tighten \_check_malicious_patterns to str

### Fixed

- crackerjack: Use sys.executable in frontmatter validator subprocess
- Explicitly empty UV_PUBLISH_TOKEN in Trusted Publishing path
- frontmatter: Tighten regex to --- only; regression in consumer migration
- Gate MISSING_FRONTMATTER on allow_nonstandard at source
- mdformat: Skip files with YAML frontmatter
- Phase_coordinator reads coverage_percent (key-name contract)
- pypi_auth: Align with spec — strip source param, fix checked-list bug, add discovery tests
- pypi_auth: Control char rejection + real-helper regression test
- pypi_auth: Correct EnvVar source string typo + CHANGELOG entry
- pypi_auth: Whole-branch review fixes

### Documentation

- crackerjack: Apply frontmatter to 250 docs/ files (P7.B sweep)
- crackerjack: Copy validator + regenerator + schemas (P7.B seed)
- plans: Tick shipped checkboxes in crackerjack eventbridge-publisher
- readme: Add Bodai Ecosystem Role section
- regenerator: Point to crackerjack docs validate CLI

### Testing

- Add end-to-end regression test for missing-frontmatter cleanup
- crackerjack: Sync test asserting KNOWN_TY_CODES matches decision file
- crackerjack: Update phase_coordinator test mocks for FrontmatterValidator hook
- publish: Migrate tests to PyPIAuth interface; drop tests for removed symbols
- publish: Regression — token body survives masking for all three providers

### Internal

- Bump oneiric dep to >=0.16.0
- Bump version to 0.69.1
- Bump version to 0.69.2
- Bump version to 0.69.3
- Bump version to 0.69.4
- Bump version to 0.70.0
- crackerjack: Bump version to 0.69.0 (frontmatter validator wiring)
- crackerjack: Drop unused call-non-callable from KNOWN_TY_CODES; sync with decision file
- pypi_auth: Add trailing newlines to \_keyring + tests
- pypi_auth: Polish — drop no-op assertion, add trailing newlines
- pypi_auth: Retain quality-run cleanup

## [0.70.1] - 2026-07-27

### Fixed

- Frontmatter validator no longer accepts `___` (underscore) lines as YAML
  frontmatter delimiters. Files that use long-underscore section separators
  (a common pattern in plan/spec files across the Bodai ecosystem) were being
  parsed as YAML frontmatter and failing with `frontmatter_parse`. Tightened
  `_FRONTMATTER_RE` back to `---` only (matching the original
  `scripts/validate_document_frontmatter.py`). Reported during the
  consumer migration on 2026-07-27.

______________________________________________________________________

## Unreleased

### Refactor

- Ruff fix-safety policy: default hook drops `--unsafe-fixes`; explicit
  `--allow-unsafe-fixes` opt-in; generated config sets `unsafe-fixes=false`;
  Ruff pinned to `0.16.0`. See
  `docs/superpowers/specs/2026-08-06-crackerjack-ruff-fix-policy-design.md`.
- **Publish auth redesigned.** The `crackerjack publish` command now
  resolves PyPI credentials through a single `PyPIAuth` abstraction
  in `crackerjack.services.pypi_auth`. Three providers are tried in
  priority order: **Trusted Publishing (OIDC)** > **UV_PUBLISH_TOKEN**
  > **keyring**. This eliminates the recurring class of bug where
  > masking/sanitization corrupted a valid PyPI token between discovery
  > and use, surfacing as "Keyring token format appears invalid".
  > PyPI tokens are now constructed once at the trust boundary and
  > treated as opaque thereafter — no regex or sanitizer can touch
  > them again. Trusted Publishing is auto-detected in GitHub Actions
  > workflows that have an OIDC token configured; if detected,
  > `crackerjack publish` invokes `uv publish --trusted-publishing`
  > automatically.

______________________________________________________________________

## [0.70.0] - 2026-07-27

### Added

- cli: Docs validate --repo-root with --allow-nonstandard flag
- crackerjack: Add hook rejecting mypy/ruff-syntax # type: ignore comments
- tools: Add get_git_root helper to \_git_utils with tests

### Changed

- Call validator module in-process instead of subprocess
- Move validate_document_frontmatter.py into crackerjack.services.frontmatter

### Fixed

- Gate MISSING_FRONTMATTER on allow_nonstandard at source

### Documentation

- regenerator: Point to crackerjack docs validate CLI

### Testing

- Add end-to-end regression test for missing-frontmatter cleanup
- crackerjack: Sync test asserting KNOWN_TY_CODES matches decision file

### Internal

- crackerjack: Drop unused call-non-callable from KNOWN_TY_CODES; sync with decision file

## [0.69.4] - 2026-07-26

### Changed

- secure_path: Tighten \_check_malicious_patterns to str

### Internal

- Bump oneiric dep to >=0.16.0

## [0.69.3] - 2026-07-21

### Added

- frontmatter: Bulk-convert 38 crackerjack docs to v1 schema

### Changed

- mdformat: Use Path.open() instead of open() (FURB117)

### Fixed

- mdformat: Skip files with YAML frontmatter

## [0.69.1] - 2026-07-21

### Added

- Add crackerjack plugin manifest + namespaced commands (additive)
- Add CrackerjackSettings.eventbridge field
- crackerjack: Add doc_frontmatter_validate MCP tool
- crackerjack: Add docs validate CLI subcommand
- crackerjack: Add FrontmatterValidator service wrapping mahavishnu validator
- crackerjack: Disable zuban LSP by default (ty is the new default type checker)
- crackerjack: Validate frontmatter in doc cleanup phase
- pypi_auth: \_keyring_get_raw() — unmasked keyring subprocess helper
- pypi_auth: EnvVarAuthProvider and KeyringAuthProvider
- pypi_auth: PyPIAuth opaque wrapper + Protocol + discover_auth()
- pypi_auth: TrustedPublishingProvider for OIDC-based auth
- Remove legacy slash_commands/; crackerjack plugin is canonical
- Wire EventBridgePublisher at workflow startup

### Changed

- crackerjack: Delete dead lsp_hook module
- crackerjack: Delete unused pool_based_hooks (dead test code)
- crackerjack: Delete unused qwen_code_bridge (dead test code)
- crackerjack: Delete unused reflection_loop (dead test code)
- crackerjack: Delete unused skills_effectiveness_tracking module + re-exports
- crackerjack: Drop unused skills_effectiveness_db setting
- Migrate 37 settings classes to OneiricMCPConfig
- publish: Use PyPIAuth abstraction; remove old auth pipeline

### Fixed

- crackerjack: Use sys.executable in frontmatter validator subprocess
- Explicitly empty UV_PUBLISH_TOKEN in Trusted Publishing path
- Phase_coordinator reads coverage_percent (key-name contract)
- Propagate discovered token to uv publish subprocess as UV_PUBLISH_TOKEN
- publish: Opt out of mask_tokens for keyring subprocess stdout
- pypi_auth: Align with spec — strip source param, fix checked-list bug, add discovery tests
- pypi_auth: Control char rejection + real-helper regression test
- pypi_auth: Correct EnvVar source string typo + CHANGELOG entry
- pypi_auth: Whole-branch review fixes

### Documentation

- crackerjack: Apply frontmatter to 250 docs/ files (P7.B sweep)
- crackerjack: Copy validator + regenerator + schemas (P7.B seed)
- crackerjack: Remove references to deleted skills_effectiveness_tracking module
- plans: Mark tier-architecture and tier-3 followup as shipped
- plans: Tick shipped checkboxes in crackerjack eventbridge-publisher
- Tick shipped checkboxes in 7 crackerjack 2026-07 plans

### Testing

- crackerjack: Remove skills_effectiveness_tracking integration test (module is unused)
- crackerjack: Update phase_coordinator test mocks for FrontmatterValidator hook
- eventbridge: Real Oneiric transport round-trip integration tests
- publish: Migrate tests to PyPIAuth interface; drop tests for removed symbols
- publish: Regression — token body survives masking for all three providers

### Internal

- Bump version to 0.68.0
- Bump version to 0.68.1
- Bump version to 0.68.2
- Bump version to 0.68.3
- Bump version to 0.68.4
- crackerjack: Bump version to 0.69.0 (frontmatter validator wiring)
- pypi_auth: Add trailing newlines to \_keyring + tests
- pypi_auth: Polish — drop no-op assertion, add trailing newlines
- pypi_auth: Retain quality-run cleanup

## [0.68.4] - 2026-07-16

### Changed

- crackerjack: Delete dead lsp_hook module
- crackerjack: Delete unused pool_based_hooks (dead test code)
- crackerjack: Delete unused qwen_code_bridge (dead test code)
- crackerjack: Delete unused reflection_loop (dead test code)
- crackerjack: Delete unused skills_effectiveness_tracking module + re-exports
- crackerjack: Drop unused skills_effectiveness_db setting

### Fixed

- Propagate discovered token to uv publish subprocess as UV_PUBLISH_TOKEN
- publish: Opt out of mask_tokens for keyring subprocess stdout

### Documentation

- crackerjack: Remove references to deleted skills_effectiveness_tracking module
- plans: Mark tier-architecture and tier-3 followup as shipped

### Testing

- crackerjack: Remove skills_effectiveness_tracking integration test (module is unused)

## [0.68.3] - 2026-07-15

### Added

- crackerjack: Disable zuban LSP by default (ty is the new default type checker)

## [0.68.0] - 2026-07-13

### Added

- Add CrackerjackSettings.eventbridge field
- Add eventbridge settings block (disabled by default)
- Add EventBridgePublisher adapter
- Add ty_narrow mechanical narrowing for unsupported-operator
- ai-fix: Add ai_fix_use_sandbox and ai_fix_sandbox_timeout_s settings
- ai-fix: Add env-var helpers for sandbox opt-in
- ai-fix: Add fix-runner CLI subprocess driver
- ai-fix: Add IterativeFixAgent scaffold for tier-3 dispatch
- ai-fix: Add no-op circuit breaker to skip identical retry plans (cluster 4)
- ai-fix: Add ty_imports resolver and ty_classify pre-fix classifier
- ai-fix: Auto-route tier-3 in execute_plans + Mahavishnu/SB adapters
- ai-fix: Collapse progress systems + wire event bus
- ai-fix: FixerRegistry (dynamic built-in + auto-promoted)
- ai-fix: FixRouter + broaden tier-3
- ai-fix: IssueClassifier (PR 2)
- ai-fix: Make plan-regen timeout operator-tunable (cluster 3)
- ai-fix: Post-process Python writes to wrap long lines (cluster 2)
- ai-fix: Production-ready MCP wiring + threshold + indentation
- ai-fix: PromotionPipeline + auto-promoted fixer load (PR 8)
- ai-fix: Real diff-applier for tier-3 skill replay
- ai-fix: Route FixerCoordinator through sandbox when use_sandbox=True
- ai-fix: Security hardening for skill replay + tier e2e test
- ai-fix: Surface full traceback in OutputValidator.details
- ai-fix: TightenedFixerDispatcher — bytes-differ check
- ai-fix: Wire IterativeFixAgent into FixerCoordinator (minimal)
- ai-fix: Wire SkillStore into router
- cli: Add `crackerjack audit` subcommand for orphan detection
- core,agents: Wire traceback details into autofix regenerator prompt
- eventbridge: Add Crackerjack test-lifecycle publisher
- eventbridge: Wire publish_test\_\* into PhaseCoordinator
- Expose publish_to_eventbridge MCP tool
- Extend ty_narrow with subscript patterns
- Wire EventBridgePublisher at workflow startup
- Wire tier-3 factory into v2 AI-fix loop
- workflow: Promote coverage ratchet to a post-comprehensive phase

### Changed

- ai-fix: Add PR 0 (reporting) — collapse progress systems + wire event bus
- ai-fix: Delete V1 pipeline — single router-driven V2 path
- ai-fix: IssueLifecycle (move defect-#1 logic)
- Crackerjack (quality: 70/100) - 2026-07-06 08:39:31
- Crackerjack (quality: 70/100) - 2026-07-10 04:50:22
- Design for self-improving ai-fix stage
- Migrate 37 settings classes to OneiricMCPConfig
- Preserve pre-existing working-tree modifications
- Prior-session modifications (Task 7 cleanup)
- ruff: Suppress E501 with explicit noqa in crackerjack package
- workflows: Use contextlib.suppress in watch loop

### Fixed

- agents: Serialize ValidationCoordinator.validate_fix_for_type_change
- ai-fix: Add phantom-line guard + repair AI-introduced type errors
- ai-fix: Add trailing newline to cluster-4 test file
- ai-fix: Address final-review findings — fix-runner end-to-end + per-batch grouping + structured validation flag + timeout wiring
- ai-fix: Anchor file discovery to project root, fix cwd-coupling bugs
- ai-fix: Bump per-issue timeout to 300s and add post-fix syntax gate
- ai-fix: Drop unused PlanResult.error_details field
- ai-fix: Explicit type annotation on ValidationResult.details
- ai-fix: Harden dispatcher — missing-file is failure, use real fixer class
- ai-fix: Look up fixer class per issue_type via FixerCoordinator.fixers
- ai-fix: Remove space in fixer_id return — module path was invalid
- ai-fix: Remove stray space in fallback fixer_id
- ai-fix: Restore lazy lambda bindings in \_instantiate_fixer
- ai-fix: Review-driven hardening of tier-3 + mechanical fixers
- ai-fix: Root-cause safety layers — snapshot, sandbox, validation, budget
- ai-fix: Security — manifest trust boundary + sandbox env isolation
- ai-fix: Wire production routing — classifier, shared store, real replay, AST gate hardening
- ai-fix: Wire snapshot + OutputValidator into production path; fix 5 stale tests
- ast-transform: Capture helper return values + type the except clause
- autofix: Improve diagnostic logging and AI-fix target exclusion
- check-yaml: Remove wedged import + clean dead imports from test_check_yaml.py
- eventbridge: Emit test.failed terminal on every failure path
- mcp: Return no_publisher status when publisher unwired
- pymetrica: Stop emitting per-metric issues for aggregate metrics
- refactor: Verify disk content after write_file_content
- refurb: Tolerate comment/blank lines between except and pass
- Resolve 4 pre-existing autofix test failures
- Rewrite 2 stale tests for V2 expectations
- ruff-check: Parse ruff JSON output instead of dropping it
- services: Remove malformed noqa directives in filesystem.py
- syntax: Repair empty class/function bodies blocking module imports
- tests: Write_file_content mock now performs disk write
- workflows: Unwatch: exit subscribe loop gracefully after grace period

### Documentation

- plans: Defect #2 implementation plan for ValidationCoordinator serialization
- plans: FixSandbox integration implementation plan
- plans: W3 libcst_surgeon extract-method fallback implementation plan
- specs+plans: Apply Option B contract expansion (pre-flight finding)
- specs: Correct acceptance criteria to 13/14 (test 14 deferred to Phase 4)
- specs: Defect #2 triage + design for ValidationCoordinator serialization
- specs: FixSandbox production integration design
- specs: Mark FixSandbox integration verification checklist complete
- specs: Update verification checklist with session-discovered blockers
- specs: W3 libcst_surgeon extract-method fallback fix design
- superpowers: Plan for AI-fix E501 post-processor (cluster 2)
- superpowers: Plan for AI-fix no-op circuit breaker (cluster 4)
- superpowers: Plan for AI-fix regen timeout config (cluster 3)
- superpowers: Spec amend — use ruff format subprocess, not libcst (cluster 2)
- superpowers: Spec for AI-fix E501 line-length post-processor (cluster 2)
- superpowers: Spec for AI-fix no-op circuit breaker (cluster 4)
- superpowers: Spec for AI-fix regen timeout env var (cluster 3)
- superpowers: Triage + spec for OutputValidator traceback details (cluster 1)
- Update sandbox spec + capture refactoring_agent triage note

### Testing

- agents: Regression anchor for ValidationCoordinator concurrency (defect #2)
- ai-fix: Add regression test for missing-result-file case
- ai-fix: Add worktree-based e2e test for sandboxed fix path
- ai-fix: Regression anchor for OutputValidator traceback capture (cluster 1)
- ast-transform: Anchor post-dispatch None guard with regression test
- autofix: Add regression tests for thrash defects #1 + #3
- core,agents: Autofix propagates details; fixer regenerator includes traceback
- eventbridge: Add end-to-end round-trip integration tests
- eventbridge: Drop brittle private-attr assertion in adapter test
- eventbridge: Fix mid-flight coroutine test to actually drive failure path
- eventbridge: Real Oneiric transport round-trip integration tests
- eventbridge: Resolve ty complaints in unit tests
- Pin list[T] | None narrowing in ty_narrow
- refactoring: Add 2 regression tests for libcst_surgeon extract-method fallback
- refactoring: Fix test 1 fixture to actually reach bug surface
- refactoring: Rewrite test 2 to actually exercise typed-exception path
- Un-skip 2 backup tests with outdated skip messages

### Internal

- gitignore: Add *.backup.* catch-all pattern
- Remove out.py dead debug helper

## [0.67.2] - 2026-07-13

### Changed

- Rename `crackerjack.core.precommitment` → `crackerjack.core.hypothesis_lock`,
  `crackerjack.cli.precommit_cli` → `crackerjack.cli.hypothesis_lock_cli`,
  and the user-facing sub-command `crackerjack precommit` →
  `crackerjack hypothesis-lock`. Removes the naming collision with the
  unrelated `pre-commit` (https://pre-commit.com) framework; the underlying
  pattern (Spec #2: hypothesis lock) is unchanged.

### Fixed

- `__main__`: sub-Typer registration is now fault-tolerant via the new
  `_safe_add_typer` helper. A broken sub-CLI (e.g. an `IndentationError`
  left by a partial edit) logs a warning and is skipped instead of
  poisoning the entire `crackerjack` CLI.

## [0.67.1] - 2026-07-05

### Fixed

- ai-fix: Skip .pyc and tests/ paths in plan generation
- refurb-agent: Implement 11 AST transforms so AI-fix can resolve FURB rules
- refurb: Collapse endswith chain in analysis_coordinator:43

## [0.67.0] - 2026-07-05

### Added

- adapter-observability: HTTP-backed settings versioning substrate (Spec #8 Phase 3 pivot)
- ai-fix: Persist/restore partial state in JsonlSink + fix event-emit-outside-try
- ai-fix: Tier-1 — DELETE MahavishnuPoolDispatcher, capture AI error, preserve uv cache
- GREEN spec#4 three-layer-self-heal L1/L2/L3
- precommitment: Spec #2 — hypothesis lock with signature + verify + post-hoc detection
- quality: Add anti-AI-flavor phrase detector (Spec #6)
- reports: Add apply_confidence_ceiling gate with arithmetic cap
- Spec #7 project-scoped SOP evolution substrate (Phase 3)
- spec10-live-observe: Add ProgressSnapshot model, WorkflowProgressRecorder interface, and watch CLI
- tenancy: Multi-tenant context packs (Spec #9)
- tier3-14: Stdout-hash short-circuit for no-progress iterations
- tool: Ty_ratchet `--verbose` removes `[-20:]` tail cap

### Changed

- Crackerjack (quality: 70/100) - 2026-07-04 02:06:10
- Crackerjack (quality: 70/100) - 2026-07-04 05:10:42
- pip-audit: Consolidate 3 ignore lists into one canonical tuple + project layer
- tier3-11: V1/V2 iteration loop dispatcher (Tier-3 #11)

### Fixed

- cli: Wire --swarm/--no-swarm to env vars (Tier-3 #L7)
- codespell: Exclude \*.lock + npm/yarn lockfiles from spell-check
- comp-hooks: Ty issue count reflects actual diagnostics, verbose filters test/
- coordinator: Split \_should_compare_validation_to_original by risk + issue type (Tier-3 #L11)
- hooks: Close verbose-filter chain + pin unconditional contract
- intelligence: Add missing operator import; fix chained-attribute sort keys
- intelligence: Derive strategy from name for unknown agents (bug #4)
- intelligence: Log completer failures instead of suppressing (bug #2)
- intelligence: Make Priority.CRITICAL reachable (bug #7)
- intelligence: Reorder issue-type substring matching; add performance (bug #5)
- intelligence: Replace singleton with per-call factory (bug #6)
- protocols: Align PluginRegistryProtocol with concrete class (Tier-3 #L12)
- reflection: Log JSON parse errors via logger (Tier-3 #L5)
- Resolve all prod diagnostics (89 → 0) + refurb + complexity
- self-patcher: Expand SELFPATCHER_DENY_PATHS for audit H11
- sinks: Remove dead \_FORMATTERS dispatch table (Tier-3 #L4)
- tool: Ty_ratchet --help crashed when __doc__ is None

### Performance

- autofix: Dedup ruff/refurb prepass in V2 path (Tier-3 #12)
- Parallelize independent preflight tool runs

### Documentation

- coordinator: Clarify no fabrication in \_build_previous_results (Tier-3 #L13)
- followups: Tier-3 structural cleanup plan (550 lines, 8 items)
- reflection: Clarify Jaccard is over key sets, not values (Tier-3 #L6)

### Testing

- file_modifier: Pin no-orphan contract for \_atomic_write_fix (Tier-3 #L10)
- intelligence: RED tests for 7 confirmed bugs in agent_orchestrator.py
- RED spec#4 three-layer-self-heal L1/L2/L3 failing tests

### Internal

- crackerjack: Migrate [project.optional-dependencies] → [dependency-groups]
- crackerjack: Shorten ty advisory message to fit 70-col terminal

## [0.66.3] - 2026-07-03

### Added

- executor: Populate HookResult.advisory_issues from parse output
- executor: Warning banner reads HookResult.advisory_issues
- models: Add advisory_issues field to HookResult
- ty_ratchet: Missing-dir detection with vacuous-pass gate

### Changed

- Crackerjack (quality: 69/100) - 2026-06-29 16:40:38
- Crackerjack (quality: 69/100) - 2026-07-02 23:23:58
- executor: \_parse_ty_ratchet returns tuple\[int, list[str]\]
- executor: Thread advisory_issues through \_parse_hook_output

### Fixed

- executor: Destructure tuple at \_parse_ty_ratchet call site

### Documentation

- executor: Fix stale phase_coordinator reference in \_parse_ty_ratchet_issues docstring
- spec: Clarify ty-ratchet cleanup design (rewrite sentinel tests, add factory test)
- spec: Ty-ratchet cleanup design (E.3 advisory_issues + missing-dir)
- Ty-ratchet cleanup implementation plan (E.3 + missing-dir)

### Testing

- executor: End-to-end advisory banner coverage

## [0.66.2] - 2026-06-29

### Added

- cli: Persist health snapshots to integration metrics DB

### Changed

- Crackerjack (quality: 69/100) - 2026-06-29 14:25:08

## [0.66.1] - 2026-06-29

### Changed

- Crackerjack (quality: 69/100) - 2026-06-29 11:39:41

## [0.66.0] - 2026-06-29

### Added

- 17b: Noise gate upgrade + download trend classification
- Add JSON parsers for pyscn, betterleaks, check-jsonschema
- autofix: S.E — add AI-fix stage handlers for cohesion and pymetrica
- ty-audit: Q.1.E.b — implement ty suppression audit tool
- ty-hook: Q.1.C — use --split mode for crackerjack comprehensive suite
- ty-ratchet: Q.1.B — add --split mode for prod/test budgets
- types: Phase G - ty-error-code-specific AI-fix handlers
- types: Ratchet + pymetrica timeout alignment

### Changed

- Crackerjack (quality: 70/100) - 2026-06-21 22:34:26
- Crackerjack (quality: 70/100) - 2026-06-27 08:10:11
- executor: Route JSON-capable comp hooks through parser factory
- hooks: Consolidate 3 comprehensive-hook lists into single source
- hooks: Disable skylos+complexipy, align thresholds, re-task pyscn
- Post-crackerjack-run polish — ruff-format reformatting
- Post-Phase-S ruff-format — remove unused 'Callable' import
- S.B — drop 1 cyclomatic complexity violation
- S.B — drop 1 cyclomatic complexity violation (complexipy)
- S.B — drop 2 cyclomatic complexity violations

### Fixed

- agents: Phase M bug-mask cleanup (18 or 1 + protocol reconciliation)
- ai-fix: Break the cascade that grew 12 issues into 19
- executors: Issues_count bug + progress executor signature drift
- hooks: PoolHookResult dataclass replaces broken HookResult import
- Narrow ast.Expr to ast.Call before attribute access
- parsers: Add get_issue_count to PyscnJSONParser + remove stale-file glob
- parsers: Unregister PyscnRegexParser from factory
- R.B — drop 25 invalid-return-type errors in production code (M → L)
- refurb: FURB123/138/160 + betterleaks refactor
- S.A — register cohesion + pymetrica, remove syrupy from comp hooks
- security: Activate betterleaks as primary secrets gate
- security: Resolve 2 more broken-control-flow t.<attr> typos (Phase J audit)
- security: Resolve 8 broken-control-flow bugs from mass-suppression review
- security_agent: Coerce Path to str before append to files list
- self-patcher: Expand SELFPATCHER_DENY_PATHS for audit H11
- ty-ratchet: Q.1 ramp — bump initial budgets to absorb current counts
- ty: Drop 48 prod diagnostics (ratchet PASS 0/150)
- ty: Make test ratchet advisory, not blocking
- ty: P.A — drop 20 suppressions in crackerjack/agents/ (M → L)
- ty: P.B — drop 12 suppressions in crackerjack/core/ (14 → 2)
- ty: P.C — drop 43 suppressions in managers/services/cli/ (51 → 8)
- ty: P.D — drop 2 suppressions in parsers/utils/config/ (M → L)
- ty: Phase S + S.D partial — agent killed mid-task, 8 prod errors fixed
- ty: R.A — drop 21 unresolved-import errors in production code (M → L)
- ty: R.D — drop 9 too-many-positional-arguments errors in oneiric_workflow
- types: Add ty: ignore[invalid-assignment] alongside mypy # type: ignore
- types: Annotation upgrades for str | None defaults + duckdb + Path coercion
- types: Genuine Phase I cleanups (datetime utcnow, valid-type, unused-awaitable)
- types: Phase K+L invalid-argument-type audit (502 errors, 13 latent bugs)
- types: Widen \_conn to accept duckdb.DuckDBPyConnection

### Documentation

- plan: Phase P+Q draft — production diagnostic reduction + ratchet split
- plan: Phase Q.1 results + Phase R scope (residual prod diagnostics)
- plan: Phase Q.1 revisions + multi-agent review synthesis
- plan: Phase R execution results
- plan: Record Phase D + pymetrica timeout fixes
- plan: Record Phase G ty handler additions
- plan: Record Phase H HookResult fix
- plan: Record Phase I mass suppression and ratchet tighten
- plan: Record Phase I.A security review fixes (8 broken-control-flow)
- plan: Record Phase J audit (10 bugs total, 89 verified safe)
- plan: Record Phase O complexipy-results.json accidental commit cleanup
- plan: Record Phase O complexipy-results.json accidental commit cleanup
- plan: Record Phase O+ and Phase N fan-out outcome
- pyproject: Q.1.A — document ty_ratchet budget precedence
- R.E — first ty_audit triage report on tests/

### Testing

- adapters: Fix invalid-argument-type suppressions (Phase N.B)
- autofix: Remove stale xfail markers for fixed production bugs (Phase N.A)
- distributed: Fix invalid-argument-type suppressions (Phase N.B)
- parsers+autofix+concurrency: Fix invalid-argument-type suppressions (Phase N.B)
- planning-agent-fixes: Remove stale xfail markers (Phase N.C)
- root-tests: Fix invalid-argument-type suppressions (Phase N.B)
- ty-audit: Q.1.F — add regression tests for ty_audit tool
- ty-ratchet: Q.0 — add unit tests for crackerjack.tools.ty_ratchet
- websocket: Fix invalid-argument-type suppressions (Phase N.B)

### Internal

- complexipy: Route output to /tmp/ via --output flag (Phase O+)
- deps: Bump pydantic-settings + msgpack past exclude-newer cutoff
- deps: S.C — remove redundant pypistats exclusion + unused msgpack, pydantic-settings
- deps: Sync uv.lock + Phase S plan doc update
- gitignore: Track .worktrees/ to silence worktree add artifacts
- Mass-add ty: ignore for unresolved-import and unresolved-attribute
- Phase O — untrack complexipy-results.json + auto-cleanup
- R.F — Q.1 ramp Q.2 prod 200 → 150 (count is 56)
- ratchet: Tighten ty_max_errors from 400 to 250 (post-Phase I)
- tests: Phase M test fixtures + plan doc (10 files)
- ty: R.C — drop 6 unused-ignore-comment warnings in production
- types: Phase K+L test fixtures + plan doc + ratchet tighten

## [0.65.12] - 2026-06-18

### Added

- ai-fix: Add misc and untyped-decorator error handlers to PlanningAgent

### Fixed

- deps: Add required-environments for macOS x86_64 to prevent bad uv wheel

### Internal

- Add \*.backup.json to .gitignore, untrack AI-fix artifact
- Sync uv.lock to version 0.65.11

## [0.65.9] - 2026-06-15

### Changed

- Crackerjack (quality: 69/100) - 2026-06-15 04:17:09

## [0.65.8] - 2026-06-15

### Added

- Add skill coverage report (Item 4)

### Changed

- Crackerjack (quality: 69/100) - 2026-06-13 23:47:25
- Remove dead handlers.py (shadowed by handlers/ package) + add CliRunner tests for coverage_cli.py + apply wave-7 source fixes (planning_agent lambda wrappers, hook_manager TYPE_CHECKING removal, autofix_coordinator default=str)

### Fixed

- refurb: Drop placeholder f-string in \_transform_list_copy
- refurb: Implement handler for FURB183 (useless f-string)
- refurb: Repair AI-fix pipeline for FURB113/FURB123 and add run context banner
- refurb: Tier 1 audit fixes (FURB113/115/118/123/126) + e2e smoke test
- refurb: Tier 2 audit fixes (14 wrong-rule redirects)
- refurb: Tier 3 sub-batch 5A — FURB110/116/125/133 handlers + tests
- refurb: Tier 3 sub-batch 5B — FURB108/122/132/168/172/177/180/181/186/187/190 handlers + tests
- refurb: Tier 3 sub-batch 5C — FURB119/134/157/167/175/176/184/185/189 handlers + tests
- Stop phase_coordinator tests from polluting git history

### Testing

- Add 2 test files (mcp git analytics, task manager)
- Add 6 test files (ai embeddings, constants, 4 more)
- Refactoring helper coverage push — dead_code_detector/complexity_analyzer/code_transformer

### Internal

- Add 10 files (mostly additions, +3813/-154)
- Add 165 files (mostly additions, +3046/-575)
- Add 184 files (mostly additions, +14458/-1156)
- Add 2 files (mostly additions, +19/-6)
- Add 21 files (mostly additions, +4347/-20)
- Add 38 files (mostly additions, +7463/-195)
- Add 4 files (mostly additions, +1139/-58)
- Add 5 files (mostly additions, +154/-37)
- Add 6 files (mostly additions, +1288/-34)
- Add 6 files (mostly additions, +2146/-91)
- Add 8 files (mostly additions, +4155/-21)
- Batch of 1 file changes (+9/-7)
- Batch of 138 file changes (+534/-524)
- Batch of 166 file changes (+597/-795)
- Batch of 2 file changes (+13/-7)
- Batch of 4 file changes (+59/-43)
- Clean up wave-7 worktree state (3 stale files + 2 whitespace fixes)
- Ruff auto-format (76 source files, 96% whitespace-only)
- Ruff auto-format (~158 source files, whitespace-only)
- Update coverage report
- Update coverage report
- Update coverage report
- Update coverage report
- Update coverage report
- Update coverage report
- Update coverage report
- Update coverage report

## [0.65.6] - 2026-06-07

### Added

- core: Scope-aware hook re-runs + ai-fix panel fidelity

### Changed

- agents: Split \_fix_literal_mismatch, harden status output

### Fixed

- Bump refurb and comprehensive-hooks timeouts for crackerjack scale

### Testing

- Cover scope-aware re-runs and agent refactors

### Internal

- deps: Refresh uv.lock
- gitignore: Deduplicate and reorganize
- Remove stale \*.backup files

## [0.65.1] - 2026-06-05

### Changed

- Crackerjack (quality: 69/100) - 2026-06-04 20:33:17
- Crackerjack (quality: 71/100) - 2026-06-04 19:32:01

## [0.65.0] - 2026-06-03

### Added

- adapter-learning: Add MCP-backed adapter learner
- adapter-learning: Add the storage MCP client
- adapter-learning: Factory walks MCP -> in-process -> SQLite -> NoOp
- adapter-learning: Wire MCP read path on the MCP-backed adapter learner
- Add settings for the adapter-learning MCP client

### Changed

- adapter-learning: Drop unused storage MCP client error
- Crackerjack (quality: 69/100) - 2026-06-03 14:53:43
- Crackerjack (quality: 70/100) - 2026-06-03 11:10:49
- Crackerjack (quality: 70/100) - 2026-06-03 12:05:33
- Crackerjack (quality: 70/100) - 2026-06-03 12:57:17

### Fixed

- adapter-learning: Actually send bearer token and enforce timeout
- adapter-learning: Address Task 7 quality review
- adapter-learning: Complete AdapterLearnerProtocol in the MCP-backed adapter learner
- adapter-learning: Reap aiosqlite worker via weakref.finalize
- adapter-learning: Resolve comprehensive_hooks failures
- adapter-learning: SSRF protection and HTTPS-required-with-token

### Documentation

- Add the adapter-learner MCP migration design spec
- Note the MCP adapter-learner transport in ecosystem integration doc
- rules+plan: Allow docstrings, regenerate plan with docstrings
- spec: Clarify commit 1 removes \_safe_close helper too
- spec: Incorporate review agent findings

### Testing

- adapter-learning: Also skip test_auto_backend_with_mcp_available
- adapter-learning: Assert all 4 record_time_series arguments
- adapter-learning: First test for the storage MCP client's record_time_series
- adapter-learning: First tests for the MCP-backed adapter learner
- adapter-learning: Regression test for aiosqlite worker leak
- adapter-learning: Skip storage-backend-incompatible tests cleanly

### Internal

- adapter-learning: Apply linter reformat to \_CONTROL_CHARS frozenset
- adapter-learning: Remove obsolete aiosqlite_cleanup module
- deps: Refresh uv.lock

## [0.64.1] - 2026-06-03

### Fixed

- autofix: Skip deterministic fast-fix pass in v2 comprehensive stage

### Testing

- autofix: Mock \_candidate_fixer_keys for plan-with-validation retry tests

### Build

- deps: Declare aiosqlite in adapter-learning extra

## [0.64.0] - 2026-06-03

### Added

- creosote-parser: Emit Issue objects for redundant-exclusion patterns
- dependency-agent: Auto-fix creosote redundant exclusion issues

### Fixed

- autofix: Coerce file paths to str before sorting in error summary
- autofix: Coerce Path to str before PyCharmMCPAdapter.reformat_file
- autofix: Convert \_execute_fast_fixes to async, offload to thread
- autofix: Restore str() coercion before json.dumps for backup metadata
- creosote: Remove 9 redundant exclusions; declare aiosqlite
- refurb+creosote: Suppress FURB123, fix broken FURB102, reclassify aiosqlite

## [0.63.0] - 2026-06-03

### Changed

- ai-fix: Collapse v2 iteration loop exit paths into helper
- ai-fix: Ruff format + strengthen single-header test + cover footer
- ai-fix: Unify multi-line body construction to list+join
- Crackerjack (quality: 69/100) - 2026-06-02 21:47:08
- Crackerjack (quality: 70/100) - 2026-06-02 23:50:41

### Fixed

- ai-fix: Exclude is_config_error hooks from compute_hook_total
- ai-fix: Footer iteration count reflects actual loop count
- ai-fix: Replace SIMPLE-box inner tables with single-column panel layout
- ai-fix: Run deterministic fast-fix in comprehensive stage
- ai-fix: Silence \_prepare_jsonc_files_before_retry CALLED marker at default verbosity
- ai-fix: V1 loop also tracks fixes_applied and passes iteration_count
- ai-fix: V2 loop tracks fixes_applied and no_progress_count like v1
- panels: Account for panel border+padding in fast-hook results table

### Documentation

- ai-fix: Record implementation plan and review-revision notes

### Testing

- ai-fix: Cover v1 finish_session not-success and except paths
- ai-fix: Strengthen v2 loop coverage + minor style/API fixes

## [0.62.1] - 2026-06-02

### Changed

- Crackerjack (quality: 69/100) - 2026-06-02 08:26:39
- Crackerjack (quality: 69/100) - 2026-06-02 09:46:40

## [0.62.0] - 2026-06-02

### Changed

- Crackerjack (quality: 69/100) - 2026-06-01 21:19:58

### Fixed

- crackerjack: Nullify \_async_connection in close()

## [0.61.2] - 2026-05-31

### Fixed

- autofix: Correct type: ignore code from union-attr to attr-defined
- autofix: Use try/except instead of hasattr for settings.fix_enabled

## [0.60.7] - 2026-05-30

### Changed

- Crackerjack (quality: 68/100) - 2026-05-30 06:49:03
- Crackerjack (quality: 69/100) - 2026-05-30 11:30:34

## [0.60.4] - 2026-05-29

### Changed

- Crackerjack (quality: 69/100) - 2026-05-25 04:50:53

### Fixed

- Correct fragment validation indentation and URL formatting

## [0.58.0] - 2026-05-24

### Added

- ai-fix: Dynamic memory-guarded concurrency for both dispatchers
- ai-fix: Phase 0 event bus — lifecycle events, sinks, and alive_progress removal
- ai-fix: Phase 1 pre-flight expansion — config-driven static fixers before LLM
- ai-fix: Phase 2 — parallel agent dispatch
- ai-fix: Phase 3 — Rich Live dashboard
- ai-fix: Phase 4 — Mahavishnu pool dispatcher

### Changed

- Crackerjack (quality: 68/100) - 2026-05-23 17:53:57
- Crackerjack (quality: 77/100) - 2026-05-21 19:45:08
- Crackerjack (quality: 77/100) - 2026-05-22 02:02:03
- Crackerjack (quality: 77/100) - 2026-05-22 03:41:59

### Fixed

- __main__: Restore SIGPIPE handler for clean pipe exit
- ai-fix: Resolve refurb findings in Phase 0-2 new code

### Documentation

- Add AI-fix comprehensive-stage overhaul design
- Add Phase 0 event bus implementation plan
- Update Phase 0 plan with multi-agent review findings

## [0.57.1] - 2026-05-17

### Fixed

- Implement test isolation fixtures to prevent global state contamination

## [0.57.0] - 2026-05-17

### Added

- Add llama_server provider; set default chain to minimax→llama_server→ollama

### Changed

- llm: Consolidate per-provider fixers into FallbackChainCodeFixer

### Fixed

- Correct fragment validation indentation for proper Python AST parsing
- Correct regex quantifier syntax in secret detection patterns
- llm: Address multi-agent review findings in provider consolidation
- patterns: Remove spaces from regex quantifiers and URL defaults
- Resolve 3 more code bugs and skip mismatched test
- Resolve test assertion mismatches and code bugs
- Restore proper fragment validation indentation and skip unrealistic test
- Specify sqlite backend in adapter learning test
- Update test assertion to match formatter spacing behavior
- Update tests to match current implementation defaults

### Documentation

- Update report with final session 7 changes

### Testing

- Add comprehensive test suite for check_json tool
- Add comprehensive test suite for check_jsonschema tool
- Add comprehensive test suite for codespell wrapper
- Add comprehensive test suite for linkcheckmd wrapper
- Add comprehensive test suites for models (enums, qa_results, config_adapter)
- Add comprehensive tests for health_check models
- Add comprehensive tests for pydantic_models module
- Add comprehensive tests for resource_protocols
- Add comprehensive tests for semantic models
- Add comprehensive tests for task models
- Add tests for results, adapter_metadata, and test_models
- errors: Add comprehensive ErrorCode enum and error class tests
- models: Add comprehensive tests for config.py with 85 tests
- models: Add comprehensive tests for git_analytics module
- models: Add comprehensive tests for protocols module
- models: Add comprehensive tests for qa_config module
- models: Add comprehensive tests for session_metrics module
- models: Add comprehensive tests for tool_config module
- models: Add comprehensive tests for validation_contracts.py with 64 tests
- services: Add comprehensive tests for ULID generator

## [0.56.2] - 2026-05-15

### Fixed

- Replace poll loop with communicate() to prevent pipe buffer deadlock

## [0.56.1] - 2026-05-15

### Fixed

- Exempt lock files from check-added-large-files size gate

## [0.55.7] - 2026-05-10

### Added

- Add adapter_learning_enabled opt-in flag to LearningSettings
- Add backend selection to create_adapter_learner factory
- Add the ACID-backed adapter learner
- Delegate websocket auth to mcp_common.auth
- Enable adapter learning by default
- Export the adapter learner and add backend setting
- Export the learning integration from the integration package
- Wire adapter learning into real execution path
- Wire adapter learning tracking into QAOrchestrator

### Changed

- Crackerjack (quality: 62/100) - 2026-04-14 07:42:24
- Crackerjack (quality: 63/100) - 2026-04-14 03:27:33
- Crackerjack (quality: 64/100) - 2026-04-14 05:04:15
- Crackerjack (quality: 64/100) - 2026-04-14 09:00:33
- Crackerjack (quality: 64/100) - 2026-04-14 11:00:37
- Crackerjack (quality: 66/100) - 2026-04-14 15:34:14
- Crackerjack (quality: 68/100) - 2026-04-14 04:54:28
- Crackerjack (quality: 69/100) - 2026-04-14 15:15:00
- Crackerjack (quality: 70/100) - 2026-04-14 03:59:41
- Crackerjack (quality: 74/100) - 2026-04-26 21:16:32
- Update core, deps

### Fixed

- Add close() to protocol, improve test coverage
- Address code quality issues in crackerjack auth wrapper
- Address code review issues in the adapter learner
- Clean up crackerjack auth migration — no docstrings, correct mcp_common.auth delegation

### Testing

- Add adapter learner and factory backend tests
- Add tests for adapter learning in real execution path
- Add tests for the learning integration wiring

### Internal

- Bump version to 0.54.10
- Bump version to 0.54.11
- Bump version to 0.54.12
- Bump version to 0.54.13
- Bump version to 0.54.14
- Bump version to 0.54.15
- Bump version to 0.54.16
- Bump version to 0.54.17
- Bump version to 0.54.18
- Bump version to 0.54.19
- Bump version to 0.54.20
- Bump version to 0.54.5
- Bump version to 0.54.6
- Bump version to 0.54.7
- Bump version to 0.54.8
- Bump version to 0.54.9
- Bump version to 0.55.0
- Bump version to 0.55.1
- Bump version to 0.55.2
- Bump version to 0.55.3
- Bump version to 0.55.4
- Bump version to 0.55.5
- Retire dead QA orchestrator subsystem

## [0.54.14] - 2026-04-30

### Added

- Delegate websocket auth to mcp_common.auth

### Changed

- Crackerjack (quality: 74/100) - 2026-04-26 21:16:32

### Fixed

- Address code quality issues in crackerjack auth wrapper
- Clean up crackerjack auth migration — no docstrings, correct mcp_common.auth delegation

## [0.54.8] - 2026-04-15

### Changed

- Crackerjack (quality: 66/100) - 2026-04-14 15:34:14

## [0.54.7] - 2026-04-14

### Added

- Add adapter_learning_enabled opt-in flag to LearningSettings
- Add backend selection to create_adapter_learner factory
- Add the ACID-backed adapter learner
- Enable adapter learning by default
- Export the adapter learner and add backend setting
- Export the learning integration from the integration package
- Wire adapter learning into real execution path
- Wire adapter learning tracking into QAOrchestrator

### Changed

- Crackerjack (quality: 62/100) - 2026-04-14 07:42:24
- Crackerjack (quality: 63/100) - 2026-04-14 03:27:33
- Crackerjack (quality: 64/100) - 2026-04-14 05:04:15
- Crackerjack (quality: 64/100) - 2026-04-14 09:00:33
- Crackerjack (quality: 64/100) - 2026-04-14 11:00:37
- Crackerjack (quality: 68/100) - 2026-04-14 04:54:28
- Crackerjack (quality: 69/100) - 2026-04-14 15:15:00
- Crackerjack (quality: 70/100) - 2026-04-14 03:59:41

### Fixed

- Add close() to protocol, improve test coverage
- Address code review issues in the adapter learner

### Testing

- Add adapter learner and factory backend tests
- Add tests for adapter learning in real execution path
- Add tests for the learning integration wiring

### Internal

- Retire dead QA orchestrator subsystem

## [0.54.5] - 2026-04-05

### Changed

- Update core, deps

## [0.54.4] - 2026-04-03

### Added

- Add FURB113 and FURB118 handlers to SafeRefurbFixer
- Add FURB115 and FURB126 handlers to SafeRefurbFixer
- Add FURB117, FURB173, FURB143, FURB141, FURB135, FURB111 patterns to SafeRefurbFixer
- Add FURB124, FURB138, and FURB108 handlers to SafeRefurbFixer
- Add health check tools using mcp-common
- Add regex-based SafeRefurbFixer for FURB102, FURB107, FURB109
- agents: Add 43 new FURB code handlers (97.7% coverage)
- agents: Add security delegator and improve urllib false positive handling
- agents: Enhance AI auto-fix capabilities
- agents: Enhance RefurbCodeTransformerAgent with AST-based approach
- agents: Implement AI-Fix Enhancement Plan (Phases 0-7)
- ai-fix: Add detailed error display and file logging
- ai-fix: Add refurb handlers for FURB102, FURB107, FURB109
- ai-fix: Integrate SafeRefurbFixer and improve type handling
- autofix: Add prompt evolution system for learning from failures
- autofix: Add safer refurb fixer and improved type error prompts
- cli: Add --enable-hook flag to force-enable disabled hooks
- cli: Enable --enable-lsp-hooks and --enable-parallel-phases by default
- Create missing crackerjack.services.metrics module
- hooks: Add disabled and run_schedule fields to HookDefinition
- Implement 4/5 AI-fix improvements
- refurb: Add FURB110, FURB123, FURB142, FURB148, FURB161 handlers
- workflow: Add iterative AI-fix loop for comprehensive hooks

### Changed

- Add type: ignore comments to git_analytics.py
- agents: Reduce complexity in type_error_specialist methods
- Increase skylos and complexipy timeouts
- Linter-applied formatting improvements
- Linter-applied type ignore comments
- Linter-applied type ignore comments
- Remove unused nltk dependency
- Simplify PyCharm MCP tools and fix test reliability
- Update config, core, deps, docs, tests

### Fixed

- adapters: Convert Path to string in pip-audit command building
- adapters: Fix refurb parsing and complexipy tests
- Add local stubs for missing mcp-common health types
- Add parsers for check-jsonschema and linkcheckmd
- Add state reset fixture for shell adapter tests
- Address unreachable code and type errors
- agents: Add handlers for all issue types in PlanningAgent
- agents: Fix Path to str type errors in agent files
- agents: Fix syntax error in logic_validator.py
- agents: Fix syntax error in planning_agent.py TYPE_ERROR_FIX_EXAMPLES
- agents: Improve refactoring agent type error handling
- agents: Make PlanningAgent apply actual FURB transformations
- agents: Register RefurbCodeTransformerAgent for REFURB issues
- agents: Strip indentation before syntax validation
- ai-fix: Improve error reporting and increase tool timeouts
- ai-fix: Improve SafeRefurbFixer to handle for loops
- config: Remove invalid --exclude flags from pyscn command
- Convert Path to str before checking malicious patterns
- Convert Path to str for SecurityEvent.file_path
- Convert Path to str in \_validate_resolved_path
- core: Resolve syntax errors in autofix_coordinator.py
- Correct keep_in_docs handling in cleanup
- Correct mock patch paths in hook_manager tests
- data: Use proper sqlmodel dependency instead of shim
- docs: Expand documentation cleanup to handle all file types
- docs: Fix broken links and add semgrep exclusion
- executors: Add enable_hooks parameter to LSPAwareHookExecutor
- Fix 193 tests across architectural_compliance, analytics, code_cleaner
- Fix 22 failing tests in unit/managers directory
- Fix 3 failing tests in tools directory
- Fix agents tests - 8 tests fixed
- Fix CLI options tests
- Fix code_cleaner syntax and git tests
- Fix core directory tests
- Fix coverage_manager and hook_executor tests
- Fix edge_cases tests with mock and fixture issues
- Fix git service and performance agent tests
- Fix main_handlers, enhanced_coordinator, skills_tracking tests
- Fix mock patching paths in migration tests
- Fix phase_coordinator and validate_regex tests
- Fix py313 tests
- Fix remaining flaky tests in git_semantic_search
- Fix remaining root tests - 36 tests fixed
- Fix retry tests and hook_manager tests
- Fix retry tests and shell adapter
- Fix services directory tests - 20 tests fixed
- Fix session_coordinator and test_result_parser tests
- Fix skylos adapter tests
- Fix symbiotic_ecosystem and resource_manager tests
- Fix test_fix_plan and test_workflow_orchestrator tests
- Fix timeout_manager and performance_monitor tests
- Fix timeout_manager, performance_monitor, session_coordinator, and test_manager_coverage tests
- Fix two_stage_workflow tests
- Handle missing git tags gracefully in changelog automation
- Handle uninitialized MCP context in pycharm tools
- Improve SafeRefurbFixer with ast-grep and better patterns
- Improve SafeRefurbFixer with ast-grep and better patterns
- logging: Demote async context QA adapter message to debug
- mcp: Add missing function body to register_health_tools stub
- memory: Fix critical bugs in FixStrategyStorage
- parsers: Fix gitleaks and lychee parser issues
- parsers: Handle [FURB123] format in RefurbRegexParser
- Reduce \_generate_changes complexity with dispatch pattern
- Resolve F823 error and reduce \_apply_furb_transform complexity
- Resolve import conflicts and skip mismatched API tests
- security: Configure gitleaks to ignore false positives
- services: Add missing methods to MetricsCollector
- services: Fix Path vs str type errors and swarm initialization bug
- services: Fix SQLite Path binding and regex backreference issues
- syntax: Close unclosed triple-quoted strings in TYPE_ERROR_FIX_EXAMPLES
- tests: Add filterwarnings marker to TestCrackerjackShell
- tests: Convert Path to string before appending to command list
- tests: Fix critical test issues identified by parallel agents
- tests: Fix design flaw, code bug, and flaky test issues
- tests: Fix multiple critical test issues
- tests: Fix multiple test suites with Path/str and mock issues
- tests: Fix skills_recommender test patch paths and assertions
- tests: Fix test_selection, test_autofix_coordinator, test_validate_regex
- tests: Fix workflow_path to workflow_phase in skills_tracking test
- tests: Install onnxruntime and fix websocket permission
- tests: Relax branch assertion in symbiotic_ecosystem test
- tests: Remove broken placeholder test files
- tests: Remove duplicate broken placeholder test file
- tests: Remove orphaned test file for missing standalone script
- tests: Remove self parameter from \_basic test functions
- tests: Remove self parameter from standalone test functions
- tests: Rename helper class to avoid pytest collection warning
- tests: Restore self parameter to class fixtures
- tests: Skip TestProactiveAgentCoordination due to API change
- tests: Update coverage_ratchet test to match actual format
- tests: Use mocker fixture instead of @patch decorators
- tui: Remove duplicate separator in AI-fix iteration
- types: Add type annotations to fix var-annotated errors
- types: Fix 52 zuban type errors (Phase 1-2)
- types: Fix 7 Path vs str type errors in pattern_detector.py
- types: Fix git_metrics_tools.py API compatibility
- types: Fix session_buddy_integration type ignore code
- types: Fix type ignore error codes in skills/metrics.py
- types: Phase 2 progress - 104 errors remaining
- types: Phase 3 progress - 58 errors remaining
- types: Phase 3 progress - 62 errors remaining
- types: Phase 3 progress - 65 errors remaining
- types: Resolve multiple type errors across codebase
- ui: Remove separator bars from progress context
- Update config_settings tests to match actual defaults
- Update proactive agent tests to match implementation
- Use run_http_async for FastMCP HTTP transport
- websocket: Remove extra space in permission string check
- workflow: Add iterative AI-fix loop for fast hooks

### Documentation

- Add AI-fix improvement plan
- Remove broken link from ADR-001

### Testing

- Delete 11 legacy/obsolete test files

### Internal

- Add .lycheecache to .gitignore
- Add archive/backup directories to gitignore
- Clean up project root
- Remove incorrectly merged directories from ~/.claude
- Remove redundant root __main__.py and .bak files

## [0.54.3] - 2026-02-23

### Added

- Enhance DocumentationAgent to handle broken links in V2 pipeline
- Fix code corruption: preserve indentation and add ruff formatting
- performance: Add Scalene profiler adapter
- Register all available fixer agents in FixerCoordinator

### Changed

- adapters: Use XDG-compliant cache directory for tool outputs
- core: Replace module-level singleton with ContextVar
- Crackerjack (quality: 62/100) - 2026-02-22 21:41:15
- Crackerjack (quality: 62/100) - 2026-02-23 00:02:06
- Crackerjack (quality: 62/100) - 2026-02-23 02:41:01
- Crackerjack (quality: 62/100) - 2026-02-23 05:50:07
- Crackerjack (quality: 75/100) - 2026-02-22 05:42:52
- Crackerjack (quality: 75/100) - 2026-02-22 06:19:51
- Crackerjack (quality: 75/100) - 2026-02-22 07:01:12
- Crackerjack (quality: 75/100) - 2026-02-22 09:48:34
- Crackerjack (quality: 75/100) - 2026-02-22 09:59:31
- Crackerjack (quality: 75/100) - 2026-02-22 11:15:24
- Crackerjack (quality: 75/100) - 2026-02-22 13:19:34
- Crackerjack (quality: 75/100) - 2026-02-23 03:43:30
- Update config, core, deps, tests
- Update core functionality
- Update core, docs

### Fixed

- Add .oneiric_cache and complexipy_results to cleanup patterns
- Add execute_fix_plan method to FormattingAgent
- Add missing \_read_file_context method to RefactoringAgent
- AI fix system case-sensitivity bugs and filter non-file issues
- ai-fix: Prevent invalid code generation with multi-layer validation
- Clean up accumulated TODO spam in ai_fix_progress.py
- config: Remove duplicate class definitions in settings.py
- Fix AI-fix progress system and V2 pipeline bugs
- Fix AI-fix V2 pipeline: TODO spam prevention and context handling
- Fix AntiPatternAgent false positives and clean up TODO spam
- Fix import errors in test files and modules
- Fix TODO spam prevention: check previous line for existing TODO
- Force TTY for alive-progress bar display
- Handle empty fix plans and increase skylos timeout
- Improve AI fix stage output and increase tool timeouts
- Infinite loop in FixerCoordinator result collection
- Pass exclude patterns to complexipy CLI
- Remove duplicate method definitions causing F811 warnings
- Remove duplicate method definitions in ProactiveAgent
- Remove nested asyncio.run() causing hang in V2 pipeline
- Resolve linting and codespell issues
- Restore fast_hooks runner and remove tracked large files
- skylos: Filter false positive duplicate definition warnings
- tests: Resolve test failures and deadlock issues

### Removed

- Remove TODO comment fallbacks to prevent TODO spam accumulation

### Documentation

- Add AST Transform Engine design document
- Update AST Transform Engine design with power trio review findings

### Internal

- Add backup files to .gitignore
- Cleanup stale documentation and artifacts

## [0.54.1] - 2026-02-20

### Fixed

- Correct self.log to self.logger in PlanningAgent

## [0.54.0] - 2026-02-18

### Changed

- Update tests

### Internal

- Remove .oneiric_cache from git tracking

## [0.53.3] - 2026-02-17

### Changed

- Update configuration

### Internal

- Force remove workflow checkpoints from tracking
- Remove workflow checkpoints from git tracking

## [0.52.1] - 2026-02-13

### Added

- Add JWT authentication to Crackerjack WebSocket
- Add TLS configuration module for WebSocket
- Implement session-buddy skills tracking compatibility layer
- Integrate TLS/WSS support and Prometheus metrics into Crackerjack WebSocket server

### Changed

- Pin anyio to avoid beartype dependency (CVE-2025-69872)
- Update config, core, deps, docs
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update core functionality
- Update core, deps, docs, tests
- Update core, docs
- Update core, docs, tests
- Update core, docs, tests

### Fixed

- ai-fix: Correct event loop handling in V2 pipeline
- ai-fix: Make V2 pipeline functions async for proper await
- Clean up hook execution UI rendering
- Move timeout warnings to debug level to prevent progress bar clutter
- Prevent duplicate session-buddy import warnings
- Propagate async/await through entire AI-fix call chain
- Reduce duplicate warnings, only show in debug/verbose mode
- Resolve AST errors, complexity issues, and security vulnerabilities

### Documentation

- Complete Symbiotic Ecosystem Integration documentation and fix skills effectiveness tracking
- Update session-buddy dependency comment

## [0.52.0] - 2026-02-09

### Added

- ai: Add metrics tracking and testing infrastructure
- Complete issue type coverage for AI-fix agents
- Complete Phase 2 high-impact improvements
- Implement AI model fallback chain for 99%+ availability
- Phase 3.3 - ConfigParser Strategy Pattern (2 hours)
- Phase 3.3 - Status Enums quick win (2-3 hours)
- Phase 3.3 SOLID analysis and progress summary
- Populate details field for broken documentation links

### Changed

- Add Phase 3 major refactoring implementation plan
- Complete Phase 3.1.4 - Parser & Service Functions complexity reduction
- Crackerjack (quality: 64/100) - 2026-02-06 18:42:28
- Crackerjack (quality: 64/100) - 2026-02-06 22:50:38
- Crackerjack (quality: 64/100) - 2026-02-07 02:01:37
- Crackerjack (quality: 64/100) - 2026-02-07 23:54:39
- Crackerjack (quality: 76/100) - 2026-02-05 07:09:13
- Establish error handling standard and apply critical fixes
- Reduce AutofixCoordinator complexity from >15 to ≤13
- Reduce DependencyAgent complexity from 18+ to ≤11
- Reduce ProviderChain::\_check_provider_availability complexity
- Session checkpoint - Phase 3 complete, production excellence achieved
- testmanager: Phase 1 - extend TestResultParser with statistics parsing
- testmanager: Phase 2 - extract TestResultRenderer for UI rendering
- testmanager: Phase 3 - extract CoverageManager for coverage handling
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, deps, docs, tests
- Update config, core, docs, tests
- Update core functionality
- Update core functionality
- Update core, docs
- Update core, docs, tests
- Update core, docs, tests
- Update core, docs, tests
- Update core, docs, tests
- Update core, tests

### Fixed

- Add noqa comment to prevent ruff from re-adding space in format specifier
- Complete Phase 1 critical fixes
- Complete ruff parsing support for JSON and text formats
- Correct tool adapter version caching and test expectation
- FormattingAgent now properly tracks files_modified
- Remove space in format specifier to prevent ValueError
- Resolve 9 critical bugs in AI fix system and test execution
- Resolve critical blockers and reduce complexity (4 issues)
- Resolve final parser validation issues
- Resolve remaining parser validation and counting issues
- Restore AI-fix system to 100% functionality
- Skip expected_count validation for ruff diagnostic format
- Skip validation for check-local-links issue count
- Support ruff diagnostic format (full) and concise format

### Documentation

- Add AI-fix documentation links guide
- Add session summary for TestManager refactoring work
- Phase 3 complete - 100% status update
- Phase 3 completion summary - 100% COMPLETE! 🎉
- Phase 3 final status and TestManager refactoring plan
- Phase 3 progress update - 65% complete
- Phase 3.4: Complete code documentation for refactored services
- Phase 3.5 code duplication analysis - Findings documented
- TestManager refactoring complete - Phases 1-3 summary
- Update parser fix summary with Round 2 fixes
- Update Phase 3 final status to 75% complete

### Testing

- Add comprehensive DependencyAgent tests + fix version specifier bug
- Add comprehensive metrics query tests for AI-fix coverage
- Fix 9 tests broken by Phase 2.3 architecture improvements
- Update provider chain tests with proper async mocking

## [0.51.0] - 2026-02-03

### Added

- Phase 3 - Code quality and architecture improvements
- phase-4: Complete quality improvements and health check system

### Changed

- Update core functionality
- Update core functionality
- Update core functionality
- Update core functionality
- Update core functionality
- Update core functionality
- Update core, deps, tests
- Update core, docs, tests
- Update core, docs, tests
- Update docs, tests

### Fixed

- Add missing parse() method to JSONParser base class
- ai-fix: Update HookResult.issues_count to match parsed issues
- complexipy: Filter parser output by complexity threshold
- Correct method signatures and zuban parser configuration
- decorators: Fix preserve_signature and get_function_context issues
- gitleaks: Correct --report flag to --report-path
- parser: Resolve type checking and attribute errors
- parsers: Add missing CreosoteRegexParser for AI-fix support
- Prevent JSON lines from being counted as issues
- protocols: Add missing methods to FileSystemService and GitInterface
- protocols: Add more missing protocol methods for zuban compliance
- Resolve JSON parsing duplication in HookResult initialization
- test: Resolve import errors and remove obsolete TODO comments
- Update HookResult.issues_count with actual parsed JSON issue count
- Update JSON issue counts before display and enable unsafe fixes
- zuban: Add metric tracking methods to ConfigMergeService
- zuban: Add ServiceProtocol methods to SecurityService and DocumentationServiceImpl
- zuban: Fix 14 more type errors via parallel agents (78→29, 63% reduction)
- zuban: Fix 30 type checking errors (78→48, 38% reduction)
- zuban: Fix 5 more type errors (78→43, 45% reduction)
- zuban: Fix 7 more errors via agents (78→22, 72% reduction)
- zuban: Fix protocol signature and type compatibility issues
- zuban: Fix protocol signatures and return types
- zuban: Use getattr/setattr to avoid type checker errors

### Documentation

- Add complexipy parser fix documentation
- session: Add comprehensive checkpoint report - 2025-01-30

### Testing

- Add comprehensive tests for tool skipping in AI-fix

## [0.50.6] - 2026-01-29

### Changed

- Update config, core, deps, docs, tests

## [0.50.5] - 2026-01-28

### Changed

- Update core, deps, docs, tests

## [0.50.4] - 2026-01-28

### Changed

- Update config, core, deps, tests

## [0.50.3] - 2026-01-28

### Changed

- Update config, core, deps, docs, tests

## [0.50.2] - 2026-01-25

### Added

- Integrate regex-based documentation categorization into production service

### Changed

- Crackerjack (quality: 69/100) - 2026-01-24 19:07:35
- Update core, docs, tests

## [0.50.1] - 2026-01-24

### Changed

- Update dependencies

## [0.50.0] - 2026-01-24

### Added

- Add ai_provider configuration
- Add BaseCodeFixer abstract base class
- Add interactive provider selection CLI
- Add Ollama provider for local model execution
- Add ProviderFactory and provider registry
- Add QwenCodeBridge for agent consultation
- Update agents to support provider selection

### Changed

- Reduce ClaudeCodeFixer and QwenCodeFixer to 70% smaller
- Update config, core
- Update config, core, deps, docs
- Update core functionality

### Documentation

- Add comprehensive provider documentation

### Testing

- Add integration tests for provider architecture

## [0.49.8] - 2026-01-22

### Changed

- Update core, deps, docs, tests

## [0.49.7] - 2026-01-22

### Changed

- Update core functionality
- Update core functionality
- Update core, deps, docs
- Update core, deps, tests

## [0.49.6] - 2026-01-22

### Changed

- Update core, deps, docs

## [0.49.5] - 2026-01-21

### Changed

- Update deps, docs

## [0.49.4] - 2026-01-21

### Changed

- Update core, deps, docs

## [0.49.3] - 2026-01-21

### Changed

- Update core, deps, docs
- Update core, docs

## [0.49.2] - 2026-01-21

### Changed

- Crackerjack (quality: 67/100) - 2026-01-21 11:12:11

## [0.49.1] - 2026-01-21

### Changed

- Crackerjack (quality: 69/100) - 2026-01-21 10:08:59
- Update core, docs

## [0.49.0] - 2026-01-20

### Changed

- Crackerjack (quality: 69/100) - 2026-01-19 23:17:56
- Crackerjack (quality: 69/100) - 2026-01-20 02:44:18
- Crackerjack (quality: 72/100) - 2026-01-20 17:57:01
- Update core, deps, docs

## [0.48.3] - 2026-01-18

### Changed

- Update core, deps

## [0.48.2] - 2026-01-18

### Changed

- Crackerjack (quality: 71/100) - 2026-01-18 19:24:17
- Update documentation

## [0.48.1] - 2026-01-17

### Added

- Add dynamic .gitignore reading to all QA hooks
- Automated documentation cleanup system

### Changed

- Update core functionality
- Update core functionality
- Update core functionality
- Update core functionality
- Update core functionality

### Fixed

- Constrain refurb to package directory only
- Ignore FURB137 in refurb (set literal suggestions)
- Remove hardcoded bandit target from pyproject.toml

### Documentation

- Clarify crackerjack does not use pre-commit.com hooks

### Internal

- Clean up project root documentation and scripts

## [0.48.0] - 2026-01-16

### Added

- Add smart git check to config_cleanup
- Complete comprehensive cleanup features (Steps 6-7)
- Config_cleanup workflow now passes with smart git check

### Changed

- Archive 6 unused modules (130 KB)
- Crackerjack (quality: 65/100) - 2026-01-12 02:09:09
- Crackerjack (quality: 65/100) - 2026-01-12 02:17:16
- Crackerjack (quality: 65/100) - 2026-01-12 02:27:07
- Crackerjack session analysis (quality: 92/100)
- Fix flawed cleanup analysis
- Format adapters/lint/README.md with mdformat
- Update config, core, deps, docs, tests
- Update core, docs, tests
- Update documentation

### Fixed

- Add inline table support to custom TOML serializer
- Address remaining 9 test failures
- Allow documentation files in smart git check
- Correct tarfile compression mode typo
- Correct tarfile read mode typo in rollback
- Extend smart git check to ignore backup files and config_cleanup.py
- Reduce test failures from 73 to 49 (33% improvement)
- Resolve codespell and ruff-check issues
- Resolve fnmatch redefinition and tarfile typos
- Resolve MCP server Pydantic validation and CLI flag bugs
- Resolve quality check failures (mdformat & local links)
- Resolve test failures in test_analytics.py

### Documentation

- Add comprehensive cleanup recommendations
- Add warning to flawed cleanup recommendations

### Internal

- Apply TOML formatting from config cleanup
- Cleanup and formatting improvements
- Cleanup cache and analyze coverage discrepancy

## [0.47.18] - 2026-01-08

### Changed

- Crackerjack (quality: 65/100) - 2026-01-08 05:47:38

## [0.47.17] - 2026-01-08

### Changed

- Update dependencies

## [0.47.16] - 2026-01-08

### Changed

- Crackerjack (quality: 65/100) - 2026-01-05 12:30:14
- Update core, deps, docs, tests

## [0.47.15] - 2026-01-05

### Changed

- Update dependencies

## [0.47.14] - 2026-01-05

### Changed

- Update dependencies

## [0.47.13] - 2026-01-05

### Changed

- Update dependencies

## [0.47.12] - 2026-01-05

### Changed

- Update deps, docs, tests

## [0.47.11] - 2026-01-05

### Changed

- Update config, core, deps, docs, tests

## [0.47.10] - 2026-01-03

### Changed

- Update deps, docs

## [0.47.9] - 2026-01-03

### Changed

- Update config, deps

## [0.47.8] - 2026-01-03

### Changed

- Update config, core, deps

## [0.47.7] - 2026-01-03

### Changed

- Update core, deps

## [0.47.6] - 2026-01-03

### Changed

- Update config, core, deps

## [0.47.5] - 2026-01-03

### Changed

- Update config, core, deps

## [Unreleased] - 0.47.0

### 🚀 Major Release: Oneiric Migration Complete

This release completes the migration from legacy (Architecture Component Base) to Oneiric runtime management, representing a fundamental modernization of Crackerjack's architecture while maintaining all core functionality.

### ⚠️ BREAKING CHANGES

**CLI Commands (Phase 3):**

- **REMOVED:** `--start-mcp-server`, `--stop-mcp-server`, `--restart-mcp-server` flags
- **NEW:** Typer-based lifecycle commands:
  - `crackerjack start` - Start MCP server (replaces `--start-mcp-server`)
  - `crackerjack stop` - Stop server (Phase 4 TODO)
  - `crackerjack restart` - Restart server (Phase 4 TODO)
  - `crackerjack status` - Server status (Phase 4 TODO)
  - `crackerjack health` - Health check (Phase 4 TODO)
  - `crackerjack health --probe` - Liveness probe for monitoring (Phase 4 TODO)

**Migration Required:** Update your MCP client configurations (Claude Desktop, etc.) to use `crackerjack start` instead of `--start-mcp-server`.

**Adapter API (Phase 4):**

- **REMOVED:** dependency injection from all 19 adapters
- **NEW:** Constructor-based dependency injection
- **NEW:** Static UUID registry - all adapters now have permanent UUIDs (see `ADAPTER_UUID_REGISTRY.md`)
- **CHANGED:** `MODULE_STATUS` now uses `AdapterStatus` enum instead of strings

### ✨ Added

**Phase 3: Oneiric CLI Factory Integration**

- New `CrackerjackServer` class (196 lines) for lifecycle management
- Streamlined `__main__.py` (65% code reduction: 648→225 lines)
- Lifecycle commands with instance ID support for multi-instance deployments
- Oneiric-compatible health snapshot generation

**Phase 4: QA Adapter Modernization**

- Static UUID registry for all 19 adapters (permanent identifiers)
- `AdapterStatus` enum for type-safe status tracking
- Production-ready adapter instantiation in `CrackerjackServer`
- Graceful degradation pattern (server continues if individual adapters fail)

**Phase 5: Quality Validation**

- 100% test pass rate (3,734/3,734 tests passing)
- Comprehensive test suite validation
- Zero legacy remnants in codebase

### 🗑️ Removed

**Phase 1: WebSocket/Dashboard Stack**

- 55 files removed (~128KB)
- WebSocket server and handlers
- Progress monitoring dashboard
- Real-time event streaming infrastructure

**Phase 2: legacy Dependency**

- 309 legacy imports removed across ~150 files
- 133 `@depends.inject` decorators replaced with constructor injection
- legacy console replaced with Rich console
- legacy logger replaced with standard Python logging

### 🔧 Changed

**Architecture:**

- Migrated from `@depends.inject` to constructor-based dependency injection
- Replaced settings with standard YAML-based configuration
- Simplified orchestration layer (removed orchestrated workflow dependencies)

**Test Suite:**

- Test baseline improved: 84% → 100% pass rate
- Collection errors: 35 → 0
- All legacy-related test remnants fixed

**Performance:**

- Reduced CLI overhead (65% code reduction in main entry point)
- Zero wrapper overhead from legacy removal
- Maintained 70% cache hit rate and 50% faster workflows

### 📚 Documentation

- New migration status tracking (`ONEIRIC_MIGRATION_STATUS.md`)
- Phase completion reports (Phase 3, 4, 5A, 5B)
- Static UUID registry (`ADAPTER_UUID_REGISTRY.md`)
- Updated README with new CLI commands
- Comprehensive migration guides (Phase 5C pending)

### 🎯 Migration Guide

**For Users:**

1. Update MCP client configurations to use `crackerjack start`
2. Remove any legacy-specific environment variables
3. Review adapter initialization if you have custom integrations

**For Developers:**

1. Adapters now use constructor injection instead of DI
2. Use static UUIDs from `ADAPTER_UUID_REGISTRY.md` (never change)
3. Import from `models/protocols.py` for protocol-based dependencies
4. Replace `MODULE_STATUS` strings with `AdapterStatus` enum

See `ONEIRIC_MIGRATION_STATUS.md` for complete migration details.

### 📊 Statistics

- **Overall Progress:** 95% complete (5.7/6 phases)
- **Code Impact:** ~157 files modified, 55 files removed, 10 files created
- **Test Quality:** 100% pass rate (was 84%)
- **Migration Time:** 3.5 hours for Phases 5A+5B (ahead of 5-hour estimate)

______________________________________________________________________

## [0.46.4] - 2025-12-26

### Changed

- Update dependencies

## [0.46.3] - 2025-12-25

### Changed

- Crackerjack (quality: 67/100) - 2025-12-24 18:55:21
- Crackerjack (quality: 70/100) - 2025-12-24 19:16:19
- Crackerjack (quality: 70/100) - 2025-12-24 21:44:35
- Crackerjack (quality: 70/100) - 2025-12-25 16:17:44
- Crackerjack (quality: 70/100) - 2025-12-25 17:48:35

## [0.46.2] - 2025-12-19

### Changed

- Update dependencies

## [0.46.1] - 2025-12-19

### Changed

- Update config, core, deps, docs

## [0.46.0] - 2025-12-11

### Changed

- Update config, core, deps, docs

## [0.45.2] - 2025-12-09

### Changed

- Update config, deps

## [0.45.1] - 2025-12-09

### Changed

- Update config, core, deps

## [0.45.0] - 2025-12-09

### Changed

- Update config, core, deps, docs

## [0.44.44] - 2025-12-09

### Changed

- Update config, core, deps, docs, tests

## [0.44.43] - 2025-12-03

### Changed

- Update config, core, deps, docs, tests

## [0.44.42] - 2025-11-27

### Changed

- Update core, deps

## [0.44.41] - 2025-11-27

### Changed

- Update config, core, deps

## [0.44.40] - 2025-11-27

### Changed

- Update config, core, deps

## [0.44.39] - 2025-11-27

### Changed

- Update config, deps

## [0.44.38] - 2025-11-27

### Changed

- Update config, core, deps

## [0.44.37] - 2025-11-27

### Changed

- Update config, core, deps

## [0.44.36] - 2025-11-26

### Changed

- Update core, deps

## [0.44.35] - 2025-11-26

### Changed

- Crackerjack (quality: 72/100) - 2025-11-26 07:09:38
- Update documentation

## [0.44.34] - 2025-11-26

### Changed

- Update dependencies

## [0.44.33] - 2025-11-26

### Changed

- Update core, deps

## [0.44.32] - 2025-11-25

### Changed

- cleanup
- Update core, deps
- Update deps, docs, tests

## [0.44.31] - 2025-11-25

### Changed

- Update config, core, deps, docs, tests
- Update deps, docs, tests

## [0.44.29] - 2025-11-19

### Changed

- Crackerjack (quality: 67/100) - 2025-11-17 02:09:39
- Crackerjack (quality: 67/100) - 2025-11-18 10:45:28
- Crackerjack (quality: 67/100) - 2025-11-18 10:47:06
- Crackerjack (quality: 67/100) - 2025-11-19 13:45:14
- Update config, core, deps, docs, tests
- Update config, core, docs, tests

### Documentation

- Add comprehensive README.md audit report
- Complete comprehensive README audit fixes (batch 2 + 3)
- Expand critical README files (batch 1)

## [0.44.28] - 2025-11-16

### Changed

- Update core, deps, docs

## [0.44.27] - 2025-11-16

### Changed

- Update core, deps, docs

## [0.44.26] - 2025-11-16

### Changed

- Update core, deps, docs, tests

## [0.44.25] - 2025-11-16

### Changed

- Update config, core, deps, docs, tests

## [0.44.24] - 2025-11-16

### Changed

- Update config, deps

### Documentation

- Clean up documentation structure

## [0.44.23] - 2025-11-16

### Changed

- Update core, deps

## [0.44.22] - 2025-11-16

### Changed

- Fix markdown link formatting across documentation
- Simplify configuration and improve quality
- Update core, deps, docs

### Fixed

- hooks: Remove hardcoded package name from complexipy parser
- Windows compatibility, semgrep error categorization, docs

### Documentation

- Add comprehensive configuration consolidation audit
- Add comprehensive hooks and tools audit report
- Add comprehensive tempfile coverage output analysis
- Add comprehensive tempfile JSON output analysis
- Add cross-project configuration consolidation audit
- Add unified implementation plan from 3 audits
- Update audit documents with implementation status

## [0.44.21] - 2025-11-16

### Fixed

- **CRITICAL:** Remove hardcoded "crackerjack" package name from complexipy parser
  - Added auto-detection of package name from tool output using regex
  - Fixes 100% of external projects where complexity violations were silently ignored
  - Falls back to pyproject.toml detection if regex fails
- Fix Windows path separator compatibility in PATH environment variable handling
  - Replace hardcoded `": "` with `os.pathsep` for cross-platform support
- Categorize semgrep errors to distinguish code vs infrastructure issues
  - Network/timeout errors now warn instead of failing builds
  - Only code/config errors fail the build
  - Improves CI/CD resilience to transient network issues

### Changed

- Simplify configuration in pyproject.toml
  - Remove 3 redundant `[[tool.refurb.amend]]` blocks (18 lines)
  - Remove redundant test worker settings: `auto_detect_workers`, `min_workers`
  - Enable branch coverage for more accurate metrics (`branch = true`)
- Document zuban v0.2.2 limitation with `[tool.mypy]` parsing
  - Keep mypy.ini with clear explanation why it's needed
  - Add migration path for when zuban is fixed
- Improve zuban `--no-error-summary` flag documentation
  - Document rationale: suppresses summary line to keep issue output clean

### Audit & Documentation

- Comprehensive audit of hooks and tools for false/faulty error reporting
- Cross-project configuration consolidation analysis (6 projects)
- Unified implementation plan consolidating 3 audit documents (17 tasks)
- Updated IMPLEMENTATION_SUMMARY.md with detailed Phase 1-4 completion

______________________________________________________________________

## [0.44.20] - 2025-11-15

### Changed

- Update config, deps

## [0.44.19] - 2025-11-15

### Changed

- Update config, core, deps

## [0.44.18] - 2025-11-15

### Changed

- Update config, core, deps

## [0.44.17] - 2025-11-15

### Changed

- Update core, deps

## [0.44.16] - 2025-11-14

### Changed

- Update core, deps

## [0.44.15] - 2025-11-14

### Added

- Enhance semgrep JSON parsing to extract errors from errors array
- Fix orchestration layer to properly extract semgrep JSON errors

### Changed

- Add diagnostic logging for hooks showing FAILED with 0 issues
- Expand diagnostic logging to all hooks with failures
- Update core, docs, tests

### Fixed

- Correct hook issue counting for failed hooks with zero detected issues
- Ensure adapter-based hooks show errors when failing with 0 parsed issues

### Internal

- Remove debug logging from hook executors

## [0.44.14] - 2025-11-14

### Changed

- Update core, deps, docs

### Fixed

- Correct hook issue counting and dynamic package detection

### Documentation

- Add comprehensive documentation audit report
- Complete medium/low priority audit fixes and update report
- Expand minimal package READMEs (high priority issue #3)
- Resolve critical coverage inconsistencies and update audit report

## [0.44.13] - 2025-11-14

### Changed

- Update core, deps

### Fixed

- Add error_message fields to all async hook error paths
- Show 0 issues for passed hooks instead of file count

## [0.44.12] - 2025-11-14

### Changed

- Update dependencies

### Fixed

- Normalize package names and capture hook errors correctly
- orchestration: Capture stdout+stderr for failed hook error messages

## [0.44.11] - 2025-11-14

### Changed

- cli: Extract command handlers from __main__.py into 7 focused modules
- cli: Update __main__.py to use extracted handler modules (1,520 → 517 lines)
- Consolidate quality and performance services - delete deprecated duplicates
- Extract performance and refactoring agent helpers
- Extract test_creation_agent helpers into focused modules
- Extract workflow_orchestrator.py into 5 focused modules
- Remove backup and duplicate files (Phase 1)
- Split monitoring_endpoints.py into organized modules
- Split regex_patterns.py into organized domain modules
- Update agents to delegate to helper modules
- Update core, deps, docs, tests

### Documentation

- Add comprehensive final project summary
- Add comprehensive package refactoring plan
- Update REFACTORING_PLAN.md - ALL PHASES COMPLETE
- Update REFACTORING_PLAN.md - Future Enhancements complete
- Update REFACTORING_PLAN.md - Phase 2 100% complete
- Update REFACTORING_PLAN.md - Phase 4 and Phase 5 COMPLETE
- Update REFACTORING_PLAN.md with Phase 2 progress

### Internal

- Remove backup files from refactoring (monitoring_endpoints_old.py, regex_patterns_old.py)

## [0.44.10] - 2025-11-14

### Changed

- refactoring
- Simplify conditional expression in issue count calculation
- Update core, docs, tests

### Fixed

- Capture error output for failed hooks with no parsed issues
- Make mdformat wrapper fail when it formats files
- Show accurate issue counts in hook results table
- Use project directory name instead of hardcoded 'crackerjack' fallback

### Documentation

- Add comprehensive test improvement plan

### Testing

- Add comprehensive ArchitectAgent and TestCreationAgent tests
- Add comprehensive AsyncTimeoutManager tests
- Add comprehensive AutofixCoordinator tests
- Add comprehensive CLI layer tests (Phase 5 - Part 2)
- Add comprehensive DRYAgent and FormattingAgent tests
- Add comprehensive EnhancedProactiveAgent and SemanticAgent tests
- Add comprehensive file_lifecycle tests
- Add comprehensive HookManager and PublishManager tests
- Add comprehensive MCP rate_limiter tests
- Add comprehensive MCP state tests
- Add comprehensive orchestration tests (Phase 5 - Part 1)
- Add comprehensive parallel_executor tests
- Add comprehensive PerformanceAgent and DocumentationAgent tests
- Add comprehensive RefactoringAgent and SecurityAgent tests
- Add comprehensive resource_manager tests
- Add comprehensive SessionCoordinator tests
- Add Phase 2 core service tests (filesystem and cache)
- Complete Phase 4 with TestSpecialistAgent and ImportOptimizationAgent tests
- Implement Phase 1 test improvements
- Implement Phase 3 agent system tests (base and coordinator)
- Implement Phase 4 manager tests and remove broken smoke tests

## [0.44.9] - 2025-11-14

### Changed

- Update deps, docs

### Fixed

- Remove hardcoded 'crackerjack' path assumptions

## [0.44.8] - 2025-11-14

### Changed

- Crackerjack (quality: 62/100) - 2025-11-13 00:52:36
- Update core, docs, tests

## [0.44.7] - 2025-11-12

### Changed

- Crackerjack (quality: 62/100) - 2025-11-11 19:56:38
- Crackerjack (quality: 62/100) - 2025-11-12 03:59:00
- Crackerjack (quality: 70/100) - 2025-11-09 08:58:12
- Crackerjack (quality: 70/100) - 2025-11-09 09:27:02

## [Unreleased] - 2025-11-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.44.6] - 2025-11-08

### Changed

- Update core, deps, tests

## [0.44.5] - 2025-11-08

### Changed

- Update dependencies

## [0.44.4] - 2025-11-08

### Changed

- Update core, deps, docs, tests

## [0.44.3] - 2025-11-08

### Changed

- Update core, deps
- Update documentation

## [0.44.1] - 2025-11-08

### Changed

- Update dependencies

## [0.43.0] - 2025-11-08

### Changed

- Crackerjack (quality: 67/100) - 2025-11-08 08:54:48
- Update core, docs

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.5] - 2025-11-08

### Added

- Add mdformat + mdformat-ruff hook with gitignore support

### Changed

- Crackerjack (quality: 64/100) - 2025-11-07 22:10:47
- Crackerjack (quality: 64/100) - 2025-11-07 22:33:22
- Crackerjack (quality: 66/100) - 2025-11-07 15:23:54
- Crackerjack (quality: 66/100) - 2025-11-08 00:37:58
- Crackerjack (quality: 67/100) - 2025-11-07 12:34:59
- Crackerjack (quality: 67/100) - 2025-11-07 17:08:15
- Crackerjack (quality: 67/100) - 2025-11-07 17:27:37
- Crackerjack (quality: 67/100) - 2025-11-07 17:42:52
- Crackerjack (quality: 67/100) - 2025-11-07 18:04:40
- Crackerjack (quality: 67/100) - 2025-11-07 21:24:32
- Update core, deps, docs

### Fixed

- Mdformat timeout and enable auto-fix

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.4] - 2025-11-07

### Changed

- Crackerjack (quality: 67/100) - 2025-11-07 10:50:56
- Update core, docs

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.3] - 2025-11-07

### Changed

- Update config, core, deps, docs

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.2] - 2025-11-07

### Changed

- Crackerjack (quality: 66/100) - 2025-11-07 08:50:31
- Crackerjack (quality: 70/100) - 2025-11-07 07:58:38
- Update core, docs

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.1] - 2025-11-07

### Changed

- Crackerjack (quality: 67/100) - 2025-11-07 06:55:13
- Raise large file limit to 1MB for comprehensive frameworks
- Update config, docs

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-07

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.42.0] - 2025-11-06

### Added

- **BREAKING:** di: Migrate WorkflowOrchestrator to dependency injection
- Complete legacy cache migration - remove old cache.py
- Implement centralized error handling decorators
- workflows: Complete Level 3.5 and HookManager registration
- workflows: Complete Level 4 + 4.5 manager registration
- workflows: Phase 2 Week 1 Day 2 - DI container Level 1-3 complete

### Changed

- **BREAKING:** Complete Phase 3 DI migration and remove enhanced_container
- Apply linter formatting to core_tools and legacy_cache_adapter
- Complete DI migration for core orchestration
- Crackerjack (quality: 65/100) - 2025-10-11 06:02:33
- Crackerjack (quality: 65/100) - 2025-10-25 21:39:23
- Crackerjack (quality: 65/100) - 2025-10-26 02:51:53
- Crackerjack (quality: 66/100) - 2025-10-26 03:00:45
- Crackerjack (quality: 66/100) - 2025-10-26 21:26:50
- Crackerjack (quality: 66/100) - 2025-10-30 05:32:02
- Crackerjack (quality: 66/100) - 2025-10-30 06:32:33
- Crackerjack (quality: 66/100) - 2025-10-30 07:50:43
- Crackerjack (quality: 66/100) - 2025-10-30 08:14:33
- Crackerjack (quality: 67/100) - 2025-10-10 15:01:16
- Crackerjack (quality: 67/100) - 2025-10-26 10:23:34
- Crackerjack (quality: 67/100) - 2025-10-26 11:20:52
- Crackerjack (quality: 67/100) - 2025-11-05 12:00:24
- Crackerjack (quality: 67/100) - 2025-11-05 13:22:56
- Crackerjack (quality: 67/100) - 2025-11-05 17:05:04
- Crackerjack (quality: 67/100) - 2025-11-05 19:24:17
- Crackerjack (quality: 67/100) - 2025-11-05 20:17:36
- Crackerjack (quality: 67/100) - 2025-11-05 23:00:13
- Crackerjack (quality: 69/100) - 2025-10-09 06:18:13
- Crackerjack (quality: 69/100) - 2025-10-09 09:08:14
- Crackerjack (quality: 69/100) - 2025-10-09 09:28:02
- Crackerjack (quality: 69/100) - 2025-10-09 09:46:06
- Crackerjack (quality: 69/100) - 2025-10-09 10:13:58
- Crackerjack (quality: 69/100) - 2025-10-09 11:29:53
- Crackerjack (quality: 69/100) - 2025-10-09 12:36:05
- Crackerjack (quality: 69/100) - 2025-10-09 14:20:24
- Crackerjack (quality: 69/100) - 2025-10-09 14:49:40
- Crackerjack (quality: 69/100) - 2025-10-09 16:08:54
- Crackerjack (quality: 69/100) - 2025-10-09 17:32:36
- Crackerjack (quality: 69/100) - 2025-10-09 17:51:59
- Crackerjack (quality: 69/100) - 2025-10-09 19:26:25
- Crackerjack (quality: 69/100) - 2025-10-09 20:02:52
- Crackerjack (quality: 69/100) - 2025-10-09 21:07:41
- Crackerjack (quality: 69/100) - 2025-10-09 21:35:52
- Crackerjack (quality: 69/100) - 2025-10-09 22:35:31
- Crackerjack (quality: 69/100) - 2025-10-09 23:56:18
- Crackerjack (quality: 70/100) - 2025-10-26 18:26:51
- Crackerjack (quality: 71/100) - 2025-10-10 17:44:57
- Crackerjack (quality: 71/100) - 2025-10-10 21:41:43
- Crackerjack (quality: 71/100) - 2025-10-15 02:20:41
- Crackerjack (quality: 71/100) - 2025-10-15 22:32:09
- Crackerjack (quality: 71/100) - 2025-10-16 15:57:30
- Crackerjack (quality: 71/100) - 2025-10-17 23:10:50
- Update core, docs
- Update documentation

### Fixed

- agents: Implement lazy imports to avoid loading heavy ML dependencies
- hook-manager: Implement config loading priority system
- hook-manager: Use instance properties in get_execution_info()
- phase3: Complete DI test fixes - config priority, orchestrator settings, parallelism
- Resolve event loop conflicts in legacy cache adapter
- Resolve hook failures and reduce decorator complexity
- Resolve test failures found during DI migration
- tests: Update 4 files

### Documentation

- Add comprehensive improvement roadmap
- architecture: Create WorkflowOrchestrator decomposition strategy
- Streamline CLAUDE.md with improved architecture focus
- Update architecture docs to reflect facade removal
- Update improvement plan with Phase 3.1 completion

### Testing

- Add cache isolation fixture for regex pattern tests
- Fix 6 failing Phase 3 service tests
- Update tests for DI migration

### Internal

- Remove obsolete backup files and unused enhanced versions
- Remove remaining facade files to complete Phase 3 goals

## [Unreleased] - 2025-11-06

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat(workflows): complete orchestrated workflow migration with commit and publish support
  - Added `run_commit_phase` action handler for git commit/push functionality
  - Added `run_publish_phase` action handler for version bump and PyPI publishing
  - Created `COMMIT_WORKFLOW` definition (quality checks + commit)
  - Created `PUBLISH_WORKFLOW` definition (tests + quality checks + commit + publish)
  - Updated `select_workflow_for_options()` to route `-c`, `-t`, `-p` flags correctly
  - Registered new actions in `ACTION_REGISTRY` for automatic discovery
  - orchestrated workflow engine now feature-complete with legacy orchestrator parity

### Fixed

- fix(workflows): commit and publish stages now execute with orchestrated workflow engine
  - Resolves issue where `-c -t -p patch` flags were ignored in Phase 4.2
  - Eliminates need for `--use-legacy-orchestrator` flag for commit/publish workflows

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-11-05

### Changed

- **BREAKING**: orchestrated workflows are now the default execution path (Phase 4.2 complete)
  - Use `--use-legacy-orchestrator` to opt out and use the legacy orchestrator
  - Removed opt-in `--use-legacy-workflows` requirement (legacy is now default)
  - Real-time console output streaming during workflow execution
  - Non-blocking async execution with `asyncio.to_thread()` pattern

### Added

- Added `--use-legacy-orchestrator` flag for opting out of orchestrated workflows
- Added `/--no-use-legacy-orchestrator` toggle flag syntax support
- Real-time progress indicators during hook execution
- Phase 4.2 completion documentation (docs/PHASE-4.2-COMPLETION.md)

### Fixed

- Fixed parameter plumbing bug where `use_legacy_orchestrator` was missing from `create_options()` function
- Fixed event loop blocking issue by restoring `asyncio.to_thread()` for synchronous phase methods
- Fixed console output buffering - now streams in real-time
- Performance: Fast hooks now complete in ~48s (previously timed out at 180s)

### Performance

- Fast hooks: ~48s (vs 180s+ timeout before Phase 4.2)
- Full workflow: ~90s with real-time output
- Event loop: Non-blocking with `asyncio.to_thread()` for CPU-bound operations
- DI context: Preserved across thread boundaries with `Inject[]` pattern

______________________________________________________________________

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-31

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-30

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-15

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-15

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-15

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-15

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-14

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-10

### Added

- docs: adapter migration guidance and telemetry dashboard design notes
- docs: workflow session controller ADR

### Changed

- refactor: externalize monitoring dashboard templates and share renderer utilities
- feat: add retry/backoff support to workflow event bus with telemetry benchmark (avg ~1.12k events/s)
- chore: reorganize service modules into quality/monitoring/ai subpackages with
  compatibility shims and SQLite-backed telemetry/state

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-10

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-09

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.41.3] - 2025-10-08

### Changed

- Crackerjack (quality: 69/100) - 2025-10-08 20:46:02

### Fixed

- tests: Update 6 files

## [Unreleased] - 2025-10-08

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.41.2] - 2025-10-04

### Changed

- Crackerjack (quality: 69/100) - 2025-10-04 12:48:19

### Testing

- tests: Update 5 files

### Internal

- Add newline at EOF and update uv.lock
- Modernize dependency groups and fix pre-commit hook

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.41.0] - 2025-01-10

### BREAKING CHANGES

- **Dependency Groups Modernization**: Removed self-reference from `[dependency-groups]`
  - ⚠️ No functional impact - structural improvement only
  - Eliminates circular dependency when installing dev group
  - Follows modern UV and PEP 735 best practices
  - See `docs/README.md` (Migration Notes) for details

### Changed

- Removed `"crackerjack"` self-reference from dev dependency group
- Updated dependency group structure for better UV compatibility

______________________________________________________________________

## [0.40.3] - 2025-10-04

### Testing

- test: Update 5 files

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.40.2] - 2025-10-04

### Documentation

- config: Update CHANGELOG, pyproject, uv

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.40.1] - 2025-10-04

### Fixed

- test: Update 12 files

## [0.40.0] - 2025-10-04

### Added

- Add AI-powered auto-fix workflow with iteration loop

### Changed

- Crackerjack (quality: 69/100) - 2025-10-03 21:23:05
- Crackerjack (quality: 69/100) - 2025-10-04 03:04:08
- Crackerjack (quality: 69/100) - 2025-10-04 03:23:36

### Fixed

- test: Update 8 files

### Internal

- Cleanup working docs and update gitignore

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-04

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.11] - 2025-10-03

### Changed

- Crackerjack (quality: 69/100) - 2025-10-03 17:08:40

### Fixed

- test: Update 7 files

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.11] - 2025-10-03

### Fixed

- **CRITICAL:** Fixed `--ai-fix` flag completely broken due to two separate bugs:
  1. Parameter passing bug in `_setup_debug_and_verbose_flags()` - was hardcoding `ai_fix=False` instead of preserving user's flag value
  2. Workflow routing bug in three orchestrator functions - weren't checking `options.ai_agent` before routing to AI workflow
- Added comprehensive unit tests for parameter passing fix (4 tests, all passing)
- Verified complete data flow: `--ai-fix` → parameter preservation → `options.ai_agent` property → workflow routing
- All three workflow paths now correctly delegate to AI agent when `--ai-fix` is enabled:
  - `_execute_standard_hooks_workflow_monitored()` (default workflow)
  - `_run_fast_hooks_phase_monitored()` (`--fast` workflow)
  - `_run_comprehensive_hooks_phase_monitored()` (`--comp` workflow)

### Documentation

- Added `AI-FIX-TEST-RESULTS.md` with complete test verification and data flow analysis
- Added `AI-FIX-IMPLEMENTATION-AND-TEST-PLAN.md` with comprehensive implementation details
- Added `AI-FIX-QUICK-SUMMARY.md` for quick reference

## [0.39.10] - 2025-10-03

### Fixed

- test: Update 7 files

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.9] - 2025-10-03

### Testing

- tests: Update 5 files

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.8] - 2025-10-03

### Testing

- tests: Update CHANGELOG, pyproject, test_session_coordinator

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.7] - 2025-10-03

### Changed

- Crackerjack (quality: 69/100) - 2025-10-03 10:30:07
- Crackerjack (quality: 69/100) - 2025-10-03 11:48:05
- Crackerjack (quality: 69/100) - 2025-10-03 12:08:12

### Documentation

- Complete Phase 1 & 2 documentation audit and updates
- Complete Phase 3 optimization - 100% CLI coverage achieved

### Testing

- test: Update 6 files

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-10-03

### Added

- docs: Add documentation for 3 new AI agents (SemanticAgent, ArchitectAgent, EnhancedProactiveAgent)
- docs: Comprehensive documentation audit report with 73-file inventory

### Changed

- docs: Update agent count from 9 to 12 across README.md and CLAUDE.md
- docs: Enhanced agent descriptions with capabilities and use cases

## [0.39.6] - 2025-10-03

### Changed

- Crackerjack (quality: 64/100) - 2025-10-02 13:40:49
- Crackerjack (quality: 64/100) - 2025-10-02 20:06:38
- Crackerjack (quality: 64/100) - 2025-10-02 20:47:06
- Crackerjack (quality: 64/100) - 2025-10-02 20:54:53
- Crackerjack (quality: 64/100) - 2025-10-02 21:20:59
- Crackerjack (quality: 64/100) - 2025-10-02 22:04:12
- Crackerjack (quality: 64/100) - 2025-10-02 22:16:32
- Crackerjack (quality: 68/100) - 2025-10-02 22:58:03

### Testing

- tests: Update 4 files

## [Unreleased] - 2025-10-02

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## id: 01K6K1AYFVG7DAPYM597FJRPA8

# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.39.5] - 2025-10-02

### Testing

- test: Update 6 files

## [Unreleased] - 2025-10-02

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.4] - 2025-10-01

### Testing

- test: Update 12 files

## [Unreleased] - 2025-10-01

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.3] - 2025-10-01

### Testing

- tests: Update 7 files

## [Unreleased] - 2025-10-01

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.2] - 2025-10-01

### Testing

- tests: Update 5 files

## [Unreleased] - 2025-10-01

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.1] - 2025-09-28

### Testing

- tests: Update 6 files

## [Unreleased] - 2025-09-28

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.39.0] - 2025-09-28

### Added

- test: Update 24 files

### Changed

- Crackerjack (quality: 73/100) - 2025-09-25 03:49:18
- Crackerjack (quality: 73/100) - 2025-09-25 07:28:02
- Crackerjack (quality: 73/100) - 2025-09-25 07:43:25
- Crackerjack (quality: 73/100) - 2025-09-25 07:55:55
- Crackerjack (quality: 73/100) - 2025-09-25 08:27:08
- Crackerjack (quality: 73/100) - 2025-09-25 11:31:40
- Crackerjack (quality: 73/100) - 2025-09-26 13:55:31
- Crackerjack (quality: 73/100) - 2025-09-28 08:40:14

## [Unreleased] - 2025-09-28

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-09-28

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-09-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [Unreleased] - 2025-09-26

### Added

- feat: add new feature

### Fixed

- fix: resolve bug in parser

## [0.38.15] - 2025-09-22

### Changed

- Prevent pre-commit configuration during initialization and ensure -s option skips hooks
- Prevent pre-commit configuration during initialization and ensure -s option skips hooks

### Testing

- test: Update 12 files

## [0.38.14] - 2025-09-22

### Testing

- test: Update 10 files

## [0.38.13] - 2025-09-22

### Changed

- Crackerjack (quality: 73/100) - 2025-09-21 21:43:13
- Crackerjack (quality: 76/100) - 2025-09-19 06:14:42
- Crackerjack (quality: 76/100) - 2025-09-19 15:39:37
- Crackerjack (quality: 76/100) - 2025-09-19 20:44:35

### Testing

- test: Update 10 files

## [0.38.11] - 2025-09-19

### Changed

- Crackerjack (quality: 76/100) - 2025-09-18 18:57:37
- Crackerjack (quality: 76/100) - 2025-09-19 01:12:30

### Fixed

- Fix pre-commit hook issues and type checking errors

### Testing

- crackerjack: Update CHANGELOG, test_command_builder, pyproject

## [0.38.10] - 2025-09-18

### Documentation

- config: Update CHANGELOG, pyproject, uv

## [0.38.9] - 2025-09-18

### Documentation

- config: Update CHANGELOG, pyproject, uv

## [0.38.8] - 2025-09-18

### Documentation

- config: Update CHANGELOG, pyproject

## [0.38.7] - 2025-09-18

### Changed

- Crackerjack (quality: 76/100) - 2025-09-18 16:54:43

### Testing

- crackerjack: Update 4 files

## [0.38.6] - 2025-09-18

### Documentation

- crackerjack: Update 4 files

## [0.38.5] - 2025-09-18

### Documentation

- config: Update CHANGELOG, pyproject

## [0.38.4] - 2025-09-18

### Changed

- Crackerjack (quality: 76/100) - 2025-09-18 06:24:19

### Fixed

- test: Update 8 files

## [0.38.3] - 2025-09-18

### Testing

- test: Update 6 files

## [0.38.2] - 2025-09-18

### Documentation

- config: Update 4 files

## [0.38.1] - 2025-09-18

### Changed

- Crackerjack (quality: 76/100) - 2025-09-18 03:07:52

### Fixed

- crackerjack: Update 8 files

## [0.38.0] - 2025-09-17

### Changed

- Crackerjack (quality: 76/100) - 2025-09-17 08:15:08

### Testing

- test: Update 32 files

## [0.37.9] - 2025-09-16

### Documentation

- core: Update 5 files

## [0.37.8] - 2025-09-16

### Documentation

- config: Update CHANGELOG, pyproject

## [0.37.7] - 2025-09-16

### Documentation

- config: Update CHANGELOG, pyproject

## [0.37.6] - 2025-09-16

### Changed

- Crackerjack (quality: 76/100) - 2025-09-16 03:47:48

## [0.37.5] - 2025-09-16

### Changed

- Crackerjack (quality: 76/100) - 2025-09-16 03:31:03

### Documentation

- crackerjack: Update 4 files

## [0.37.4] - 2025-09-16

### Documentation

- crackerjack: Update CHANGELOG, options, pyproject

## [0.37.3] - 2025-09-16

### Testing

- crackerjack: Update 6 files

## [0.37.0] - 2025-09-15

### Testing

- Update CHANGELOG, WORKFLOW_VALIDATION_TEST, pyproject

## [0.36.2] - 2025-09-15

### Changed

- Crackerjack (quality: 76/100) - 2025-09-15 23:04:41

### Fixed

- test: Update 5 files

## [0.36.1] - 2025-09-15

### Documentation

- config: Update CHANGELOG, pyproject

## [0.36.0] - 2025-09-15

### Added

- release: Publish version 0.35.2

### Changed

- Crackerjack (quality: 76/100) - 2025-09-15 22:55:16

### Internal

- No changes to commit

## [0.35.2] - 2025-09-15

### Documentation

- core: Update 6 files

### Internal

- No changes to commit

## [0.35.1] - 2025-09-15

### Changed

- Crackerjack (quality: 76/100) - 2025-09-15 22:25:11

### Fixed

- Fixed commit/push stage being skipped when using -s -p -c flags together

## [0.35.0] - 2025-09-15

### Fixed

- cli: Add 'auto' option to BumpOption enum and fix URL formatting

### Documentation

- config: Update CHANGELOG, CLAUDE, pyproject

## [0.34.2] - 2025-09-15

### Fixed

- security: Suppress verbose logging and fix commit validation error (parentheses allowed)

## [0.34.0] - 2025-09-15

### Changed

- Update config, deps, docs

## [0.33.12] - 2025-09-15

### Changed

- Update config, deps, docs

## [0.33.11] - 2025-09-15

### Changed

- Update config, deps, docs

## [0.33.10] - 2025-09-15

### Changed

- Update config, core, deps, docs

## [0.33.9] - 2025-09-15

### Changed

- Update config, deps, docs

## [0.33.8] - 2025-09-14

### Changed

- Update config, deps, docs

## [0.33.7] - 2025-09-14

### Changed

- Update config, core, deps, docs

## [0.33.6] - 2025-09-14

### Changed

- Update config, core, deps, docs

## [0.33.5] - 2025-09-14

### Changed

- Update config, core, deps, docs

## [0.33.4] - 2025-09-14

### Changed

- Update config, deps, docs

## [0.33.3] - 2025-09-14

### Changed

- Update config, core, deps, docs

## [0.33.2] - 2025-09-14

### Added

- Fix regex validation and remove conflicting pre-commit git hook

## [0.33.1] - 2025-09-14

### Added

- Complete Phase 4 Advanced Features implementation
- Complete Phase 4 enterprise features and fix hook system
- Fix SQL syntax errors, refactor complexity violations, improve type annotations

### Changed

- Crackerjack (quality: 80/100) - 2025-09-07 16:59:59
- Crackerjack (quality: 80/100) - 2025-09-09 14:44:05
- Crackerjack (quality: 80/100) - 2025-09-09 18:14:20
- Fix complexity violations and regex validation
- Post-release updates
- Update configuration

## [0.31.9] - 2025-01-09

### Added

- Enterprise-grade regex pattern management system with centralized ValidatedPattern class
- Thread-safe CompiledPatternCache for performance optimization
- 18+ validated regex patterns for security, formatting, and version management
- Pre-commit hook validation to prevent bad regex patterns in codebase
- Enhanced SecurityAgent with 1.0 confidence scoring for critical security issues
- Improved RefactoringAgent with 0.9 confidence scoring for code transformations
- Better DocumentationAgent coordination with 0.8 confidence scoring
- Agent batch processing for comprehensive issue fixing
- Quick Reference section in CLAUDE.md for common commands
- Enhanced Agent Selection Guide with confidence scoring and decision tree
- Improved Common Issues & Solutions troubleshooting documentation

### Changed

- Updated GitLab MCP server: 2.0.3 → 2.0.4 for improved integration capabilities
- Updated MotherDuck MCP server: 0.3.1 → 0.6.3 for enhanced database operations
- Optimized CLAUDE.md documentation from 57KB to 18KB (68% reduction)
- Enhanced MCP server integration with better error handling and performance

### Fixed

- Critical security vulnerabilities in character class spacing for token masking patterns
- PyPI and GitHub token masking vulnerabilities in security.py
- Migrated all TOKEN_PATTERNS to ValidatedPattern system for consistency
- Added word boundary protection against false positives in token detection
- Fixed regex replacement patterns that caused spacing issues and security risks
- Improved specialized agent architecture for better issue classification and resolution

### Security

- Fixed token masking patterns to prevent false positives and information disclosure
- Enhanced validation of regex replacement patterns to prevent injection vulnerabilities
- Added comprehensive testing for all security-related regex patterns
- Improved protection against token exposure in logs and error messages

## [0.31.8] - 2025-09-01

### Fixed

- Critical bug in AI agent workflow where specific error details were not being captured from hook failures
- Fixed `HookExecutor` to properly capture subprocess output in `issues_found` field
- Fixed `AsyncWorkflowOrchestrator._collect_comprehensive_hook_issues_async()` to extract specific issues from `HookResult.issues_found`
- Fixed `_collect_test_issues_async()` to use `test_manager.get_test_failures()` for detailed error information
- Connected `_apply_ai_fixes_async()` to existing `AgentCoordinator` system for structured issue processing
- Added `_parse_issues_for_agents()` method to convert string issues to structured `Issue` objects
- Resolved pyright type errors in async workflow orchestrator

### Improved

- Enhanced AI agent error collection to provide specific details instead of generic messages
- Improved iterative fixing workflow to process all collected issues in batch rather than stopping on first failure
- Better integration between hook execution and AI agent fixing phases

## [0.31.7] - 2025-09-01

### Added

- Enhanced configuration management and dependency updates
- Improved core workflow orchestration patterns

### Fixed

- Configuration consistency across different execution modes
- Core dependency management improvements

## [0.31.6] - 2025-09-01

### Added

- Documentation updates for AI agent workflow rules
- Enhanced configuration management for modular architecture

### Fixed

- Core workflow improvements and configuration consistency
- Documentation accuracy for recent architectural changes

## [0.31.5] - 2025-09-01

### Added

- Comprehensive AI agent workflow documentation (AI-AGENT-RULES.md)
- Detailed iteration protocol specifications for AI agent fixing
- Sub-agent architecture documentation with 9 specialized agents
- Enhanced error collection and batch fixing patterns

### Fixed

- AI agent workflow iteration boundaries and fix application timing
- Progress validation between iterations
- WebSocket progress reporting for MCP server integration

## [0.31.4] - 2025-09-01

### Added

- Modular MCP server architecture (70% line reduction from 3,116 to 921 lines)
- WebSocket server refactoring (35% reduction from 1,479 to 944 lines)
- Enhanced filesystem operations with XDG compliance and atomic operations
- Plugin system architecture with dynamic loading and dependency resolution

### Fixed

- CLI entry point complexity reduction (80% reduction from 601 to 122 lines)
- Protocol-based dependency injection improvements
- Thread-safe session state management with async locks
- Service lifecycle management with enhanced container patterns

## [0.31.3] - 2025-09-01

### Added

- Enhanced container with service lifetime management (SINGLETON, TRANSIENT, SCOPED)
- Advanced filesystem operations with backup management and security validation
- Comprehensive health metrics and performance benchmarking
- Plugin-based hook system with custom validation rules

### Fixed

- Service descriptor with factory support and dependency resolution
- Thread-local scoping for singleton services
- Circular dependency detection in enhanced container
- Performance monitoring for file operations

## [0.31.0] - 2025-08-31

### Added

- Major architectural refactoring from monolithic to modular design
- Dependency injection container with protocol-based interfaces
- Advanced workflow orchestration with parallel execution strategies
- Session coordination with cleanup handlers and progress management
- Comprehensive manager pattern for hook, test, and publish operations

### Changed

- **BREAKING**: Migrated from monolithic `Crackerjack` class to modular `WorkflowOrchestrator`
- Restructured CLI interface with dedicated options and handlers modules
- Enhanced async/await patterns throughout the codebase
- Protocol-based interfaces in `models/protocols.py` for better testability

### Fixed

- All 31+ refurb violations in agents directory (FURB107, FURB109, FURB118, etc.)
- Major complexity reductions in critical functions (34→3, 33→2)
- Import error prevention with proper protocol usage
- Fast hooks consistency and reliability improvements

## [0.30.3] - 2025-08-29

### Added

- Coverage ratchet system targeting 100% test coverage
- Milestone celebration system for coverage achievements
- Progressive coverage improvement with no regression policy
- Enhanced test management with intelligent parallelization

### Changed

- Replaced arbitrary coverage limits with continuous improvement model
- Enhanced testing framework with timeout and worker configuration
- Rich terminal displays for coverage progress visualization

### Fixed

- Test execution reliability and performance optimization
- Coverage measurement accuracy and consistency
- Memory usage optimization for large test suites

## [0.30.2] - 2025-08-29

### Added

- AI agent integration with MCP (Model Context Protocol) server
- WebSocket-based progress streaming for real-time monitoring
- Comprehensive pre-commit hook management with fast/comprehensive stages
- Service watchdog for automatic MCP and WebSocket server monitoring

### Changed

- Enhanced CLI with AI agent mode and interactive Rich UI
- Improved error handling and structured output for AI agents
- Advanced workflow orchestration with session coordination

### Fixed

- MCP server stability and connection handling
- WebSocket progress reporting accuracy
- Pre-commit hook execution reliability and performance

______________________________________________________________________

## Historical Context

This changelog was reconstructed from git history on 2025-09-02. Prior to v0.30.2, Crackerjack underwent significant development including:

- Initial Python project management tool creation
- UV package manager integration
- Ruff, pytest, and pre-commit hook unification
- Basic quality enforcement workflow implementation
- Foundation for modular architecture patterns

For detailed commit history, use: `git log --oneline --since="2025-08-01"`

## Contributing

When updating this changelog:

1. Follow [Keep a Changelog](https://keepachangelog.com/en/1.0.0/) format
2. Group changes under Added, Changed, Deprecated, Removed, Fixed, Security
3. Include version numbers and dates for all releases
4. Link to relevant issues and pull requests when applicable
5. Focus on user-facing changes rather than internal refactoring details

## Version Links

- \[0.31.9\]: Latest release with enterprise-grade regex pattern management and security fixes
- \[0.31.8\]: AI agent workflow fixes and error collection improvements
- \[0.31.0\]: Major architectural refactoring to modular design
- \[0.30.3\]: Coverage ratchet system introduction
- \[0.30.2\]: AI agent and MCP server integration
