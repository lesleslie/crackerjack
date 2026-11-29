---
title: Crackerjack Topic Vocabulary
status: active
role: canonical
topic: lifecycle
last_reviewed: 2026-11-21
---

# Topic Vocabulary v1 — Crackerjack Supplemental Layer

**Date:** 2026-11-21
**Status:** accepted

## Goal

This file is Crackerjack's **supplemental** layer to the canonical topic
vocabulary. The frontmatter validator loads the packaged Oneiric seed list
(`oneiric.schemas/topic-vocabulary-v1.md`) and unions it with this file, so
a slug needs to appear in ONE of the two, not both.

The canonical slugs are deliberately **not** duplicated here. A second copy is
a second thing to drift, and the two Oneiric copies have already drifted
once: the `embeddings` slug reached the packaged artifact on 2026-10-30 and
never reached the docs mirror. This file adds only what the packaged list
does not carry.

Only slugs that describe **Crackerjack's own machinery** belong here. A slug
naming a concept the whole fleet shares — architecture, security, dependency
management, testing infrastructure — belongs in the canonical Oneiric list,
where every repo inherits it instead of each repo repeating it.

## Seed List

| Slug | Definition |
|------|------------|
| `crackerjack-infrastructure` | Crackerjack's own tooling infrastructure: canonical gitignore enforcement and publish auto-sync. |
| `hook-architecture` | Crackerjack hook definitions, stage assignment, and the fast and comprehensive hook execution ordering. |
| `mcp-launcher-migration` | Migration of Crackerjack's MCP server startup onto the canonical mcp-common launcher. |
| `ratchet-integrity` | Freshness and integrity of Crackerjack's coverage ratchet and the release audit that certifies a coverage claim. |

## Contribution Workflow

Anyone can add a topic to this list via a normal documentation PR — no schema
amendment is needed. To add a topic, edit this file's seed list table in a PR
that includes:

- **Slug** — kebab-case, matching `^[a-z][a-z0-9-]{2,40}$`.
- **One-line definition** — a concise description of what the topic covers.
- **Area association** — the ecosystem area, component, or ADR the topic maps to.

The validator rejects malformed slugs (see the validation rules below), so a PR
that introduces a slug not matching the pattern will fail validation before it
can be merged.

Before adding a slug here, check the canonical Oneiric list first. A slug that
describes a fleet-wide concept belongs there; only a slug specific to
Crackerjack's own implementation belongs in this file.

## Validation Rules

- Slug is **kebab-case**.
- Slug **length is 3-40 characters**.
- Slug **starts with a letter** (matches `^[a-z][a-z0-9-]{2,40}$`).
- Slugs **must be unique** within this file.
- Slug **must not be a reserved word**. The reserved words are:
  `draft`, `active`, `partial`, `shipped`, `complete`, `canonical`,
  `implementation`, `umbrella`, `historical`, `superseded`.

## Cross-Reference

See [document-frontmatter-v1.md](document-frontmatter-v1.md) for the frontmatter
contract that consumes this vocabulary.
