---
title: "Pilot mcp-scanner as an MCP-only comprehensive hook"
description: "Add an opt-in, non-blocking source scan for repositories that ship MCP servers."
audience: crackerjack maintainer
created: 2026-12-14
status: active
role: implementation
topic: security
date: 2026-12-14
last_reviewed: 2026-12-14
superseded_by:
blocks_on: []
---

# Pilot mcp-scanner as an MCP-only comprehensive hook

## 1. Brief

### Goal

Give maintainers of opted-in MCP server repositories a non-blocking static security report during Crackerjack's comprehensive phase.

### Constraints

- Only a committed opt-in in a repo that ships an MCP server may make a scan eligible.
- Only local production source may be scanned; no target execution, live probes, remote providers, or network access.
- Scanner findings and scanner failures must not change the pilot's merge verdict or trigger AI fixes.
- Each phase is independently revertible; releases and pushes remain operator-owned.

### Failure conditions (verifier-only)

1. A client-only repo or an unmarked repo can start the scanner, including through `--tool` or `--enable-hook`.
2. A fake scanner can read operator files or credentials, open a network connection, or survive its wall-clock deadline.
3. A high finding, malformed report, or incomplete scan is printed as clean, blocks another hook's verdict, or schedules a fix.
4. Reverting the receiving repo's opt-in still leaves the scanner running there.

## 2. Context

The evaluation used the checksum- and provenance-verified v1.3.0 macOS binary. With network denied, the production-only transport scan returned no findings for either Session-Buddy snapshot (7–11 seconds), so it did not distinguish the known-bad tree from the fixed one. Full-tree source/taint/transport scans returned `PARTIAL` in 76–77 seconds with 48–49 untriaged findings. Crackerjack's transport-only full-tree run returned `PARTIAL` in 25 seconds; even a non-MCP Python control returned `PARTIAL`. These are one-machine observations, not acceptance targets. Keep the existing Session-Buddy startup regression as the check for that transport behavior.

`crackerjack/config/hooks.py:520` builds the comprehensive strategy from built-ins; a plugin marked comprehensive is not automatically run by the current plugin conversion (`crackerjack/config/hooks.py:44–47`). The CLI reaches `HookManager.run_comprehensive_hooks()` through `PhaseCoordinator.run_comprehensive_hooks_only()` (`crackerjack/core/phase_coordinator.py:543–548`). The MCP workflow registers `AsyncHookManager` independently (`crackerjack/mcp/tools/workflow_executor.py:275–278`). The optional orchestrated branch in `crackerjack/managers/hook_manager.py:319–336` has a missing-adapter fallback; do not revive a removed adapter to implement this pilot. The fast `mcp-surface-guard` looks for an existing fixture contract; it does not classify MCP server repositories and remains unchanged.

## Phase 1 — Wire the source-only diagnostic

### Scope

- `crackerjack/config/hooks.py`, `crackerjack/managers/hook_manager.py` and `crackerjack/managers/async_hook_manager.py`: use one target-aware eligibility check for each comprehensive strategy, including the CLI's `--tool` selection, the MCP workflow's `run_comprehensive_hooks_async()` and the optional parallel delegation. Pass the explicit manager worktree path, not the current process directory. Do not add a fast entry. Unit-test the shared selection contract with injected executors; exercise the real CLI and MCP manager entry points without requiring the optional orchestrator.
- New `crackerjack/tools/mcp_scanner.py`: implement the bounded runner, minimal report projection and readiness outcomes. Use `crackerjack/config/tool_commands.py` for the wrapper's normal registry entry; the wrapper must repeat eligibility so a direct invocation cannot bypass it. At the executor boundary project the scanner result into a separate advisory outcome, not an ordinary `passed`, `failed`, `error`, or `timeout` result. Update `crackerjack/core/phase_coordinator.py` and both managers' summary consumers as needed so plain, rich and machine output show the advisory outcome while ordinary hook aggregation, retry and AI-fix routing receive no scanner failure or issue. Keep the result out of `crackerjack/executors/cached_hook_executor.py` and any async/orchestrated cache. Verify that every eligible run re-scans, even unchanged input.
- `tests/unit/test_mcp_scanner.py` (new) plus hook-manager/executor integration coverage: fake scanner, synthetic server/client trees, and no internet in tests. `docs/CLI_REFERENCE.md`: document setup, manual run, non-blocking statuses and rollback.

### Integration contract

- **Triggered from:** `HookManager.run_comprehensive_hooks()` or `AsyncHookManager.run_comprehensive_hooks_async()`, after the target repo opts in.
- **Returns to / updates:** a distinct `advisories.mcp_scanner` object in CLI machine output and authorized MCP workflow job results; render the same outcome as an advisory in plain/rich output without a `PASSED` row. Include only outcome, reason code, timing and counts in machine results. Valid scanner-only selections exit 0 regardless of scanner outcome; unrelated CLI invocation errors keep their normal behavior. No source edits, external telemetry payload or retained raw scanner report.
- **Demonstrable by:** `crackerjack run --comp --tool mcp-scanner`; integration tests assert zero ineligible launches and exactly one eligible scanner launch through full comprehensive runs, `--tool`, `--enable-hook`, direct wrapper, MCP async manager and parallel delegation (both fallback and injected optional adapter). Two identical eligible runs through the actual cache boundary must launch twice. Test high findings alongside a passing hook and alongside a failing hook: neither changes the other hook's verdict, and no scanner outcome retries or enters AI-fix routing.
- **Rollback signal:** scanner activity on an unmarked/client repo, misleading clean output, policy violation, or invocation past the hard deadline. Disable the tracked opt-in or revert this phase.
- **Observability added:** a sanitized per-run outcome (`not_applicable`, `unavailable`, `clean`, `findings`, `incomplete`, `error`) with duration, parsed-file count and counts by severity where available. For local triage, allow a bounded list of known rule IDs with validated staged repo-relative paths and line numbers. Discard free-form scanner messages; never log raw subprocess output, source snippets, absolute repository paths, environment values, or tokens.

### Resolved decisions

1. Resolve the explicit target worktree with Git redirection environment overrides scrubbed. Read `[tool.crackerjack.mcp_scanner]`, package-to-entry-point binding and entry-point files from that worktree's `HEAD`, not its index or working copy. The proposed keys are `enabled = true`, `server_entrypoints`, and `source_roots`; missing marker or `enabled = false` is not applicable. The operator's provisioning outside the checkout must approve the canonical Git common directory, the committed package-to-entry-point binding, and the entry-point path/blob identity. Linked worktrees sharing a common directory but presenting a different committed server entry point do not inherit approval. Invalid, unapproved or mismatched markers must not spawn the scanner, even if the repo is a client with its own committed marker. Local YAML, environment overrides or tool-selection flags cannot supply the repo's opt-in. Test staged-only activation, linked-worktree mismatch, and committed opt-in rollback with operator approval still present.
2. Select regular paths present in `HEAD` under approved production roots, then copy their current working-copy bytes into a private disposable tree. Staged-only and untracked paths are excluded; edits to existing paths are visible. Allow only supported source extensions and explicitly approved manifest paths; deny dotfiles, credential/key-file patterns, environments, tests, build output, symlinks and special files. Open components relative to the verified root without following symlinks; bound file count and bytes. An unsafe or missing required input is `incomplete` or `error`; never scan the whole repo as fallback. Test excluded paths and symlink swaps with synthetic data. Path filtering does not prove that approved source lacks embedded secrets; the isolation and output controls still apply.
3. Start with the v1.3.0 `transport` analyzer only. Require a provisioned operator-trusted binary with verified digest and release provenance; no downloads during a hook, no resolution from the checkout, no repo-provided scanner config. Launch with fixed source-only arguments from an isolated directory and a scrubbed environment. The sandbox exposes only the scanner, its required runtime, the staged input read-only and a private output/temp directory; deny all network and subprocess execution other than trusted launcher/scanner startup. The initial backend is macOS `/usr/bin/sandbox-exec` with a Crackerjack-owned deny-by-default profile. Before scanning, run a trusted synthetic canary under that profile with no repository data: check denied out-of-scope reads, egress, child execution and input writes, plus allowed output writes. Unsupported hosts or a missing/failing canary report `unavailable` before any scanner launch; there is no unsandboxed fallback. A parent watchdog starts before staging, supervises preparation and scan in a dedicated process group, gives the scanner at most 20 seconds, cancels the group by 25 seconds and reserves the remainder of the hard 30-second budget for forced kill, reaping and cleanup. Use a private size-limited report sink; cap captured output and reject truncated/oversized output before parsing. Phase 2 is blocked until macOS tests using a fake scanner behind the real sandbox prove the canary controls, bounded output and no survivor or retained raw report after timeout.
4. Parse structured report status separately from severity and exit status. Only a valid completed report with zero findings, positive parsed-source and analyzed-capability counts, and no coverage gaps is `clean`. A complete report with usable coverage and findings is `findings` even at exit 0. Missing or zero coverage, partial coverage, exit 3 or a run timeout is `incomplete`; malformed or contradictory output, unsupported schema, or scanner exits 1/4 are `error`. A partial report can carry findings counts and validated local triage references without claiming completeness. Exercise all outcomes with deterministic reports, including unavailable, timeout, incomplete with findings, complete with high findings and complete without findings; assert neither machine nor human output labels incomplete as passed or zero issues. An ordinary failed hook still fails the stage.

### Risks

1. Framework defaults or shared launchers may not be visible to the analyzer. Reserve `clean` for this scan's stated scope; never use it as a claim about runtime safety.
2. Snapshot staging, sandbox setup, and executor parity are the implementation risk. Make the fake-scanner isolation and status tests prerequisites to enabling a receiving repo.

### Estimated scope

Six to nine implementation files, about 300–500 lines, plus focused runner and manager/executor tests and the CLI reference.

## Phase 2 — Run a bounded pilot

### Scope

Add the marker in one receiving repository, Session-Buddy, only after Phase 1 passes its isolation checks. Use `session_buddy/` as the initial production root; verify the packaged `session-buddy = "session_buddy.__main__:main"` entry point reaches `session-buddy server start` before approving the marker. Use Crackerjack itself as an unmarked MCP control and a client-only Python repo as a negative control. Do not change their settings. Record pilot observations in this plan's execution record.

### Integration contract

- **Triggered from:** normal comprehensive runs in the opted-in Session-Buddy checkout; isolated comparison via `crackerjack run --comp --tool mcp-scanner` in all three repos.
- **Returns to / updates:** a local pilot record with run count, latency, coverage status and operator-triaged disposition; no change to any merge gate.
- **Demonstrable by:** record five eligible runs, including a tracked production edit, plus one run in each negative control. Both controls show zero scanner process launches; the eligible runs show the report outcomes even when the overall stage succeeds.
- **Rollback signal:** any negative-control launch, privacy failure, false clean, stale result, or a hard deadline breach. Revert the single receiving-repo marker commit and keep the pilot off.
- **Observability added:** record elapsed time, complete/incomplete counts, reviewed finding counts and whether the report was useful, without copying source excerpts or private findings into the plan.

### Resolved decisions

1. Do not enable fleet-wide or promote to blocking as part of this plan. A separate decision needs reproducible coverage of relevant transport controls, human-triaged false-positive data, and acceptable timing on representative repos.
2. The startup integration test, `mcp-surface-guard`, Semgrep and OSV keep their current responsibilities. The pilot does not replace them.

### Risks

1. The receiving repo may see little actionable signal. If so, revert the opt-in rather than relaxing scanner limits or presenting partial results as successful.

### Estimated scope

One receiving-repo configuration change and one execution record update.

## 3. Cross-phase risks

No config migration is required. Removing the marker must stop scanner subprocesses immediately on subsequent runs; it must not leave a required binary, provider credential, or a retained sensitive artifact behind.

## 4. References

- [Crackerjack plan template](TEMPLATE.md)
- [mcp-scanner v1.3.0 CLI contract](https://github.com/devlab-group/mcp-scanner/blob/v1.3.0/docs/cli.md)
- [Transport analyzer and limitations](https://github.com/devlab-group/mcp-scanner/blob/v1.3.0/docs/analyzers/transport.md)
- The existing [fast MCP surface wrapper](../../crackerjack/tools/mcp_surface_guard.py) is a precedent for repo-scoped execution, not the eligibility check for this hook.

## 5. Plan review

Independent review on 2026-12-14 returned **REVISE**. The revised plan specifies an enforceable isolation gate, separates committed authorization from the working-copy snapshot, verifies launch counts and cache bypass across execution paths, and defines advisory output independently of stage scoring. The reviewer rechecked these revisions and returned **READY**. Activation approves implementation of this pilot only; it does not enable the scanner.

## 6. Execution record

_(To be filled as the phases execute: baseline, commit, measured results, decisions and follow-up findings.)_
