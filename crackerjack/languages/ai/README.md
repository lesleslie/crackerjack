> Crackerjack Docs: [Main](../../../README.md) | [Adapters](../README.md) | [AI](./README.md)

# AI Adapter

Provider metadata for Crackerjack's interactive AI provider selection. The
AI code fixer was removed on 2026-12-27 (Plan Phase 6); no fixer implementation
remains in this package.

## Provider Registry

`crackerjack.languages.ai.registry` exposes:

- `ProviderID` — selectable provider identifiers (`minimax`, `llama_server`)
- `ProviderInfo` — provider metadata dataclass
- `PROVIDER_INFO` / `list_providers()` / `get_provider_info()` — provider metadata
  lookups derived from the Oneiric routing catalogue
  (`oneiric.routing.load_catalogue`)

Model defaults and provider auth requirements come from the catalogue rather
than in-code model or base-URL literals. Provider secrets live in environment
variables (`MINIMAX_API_KEY`, etc.) — never log secrets.

## Related

- [Adapters](../README.md) — The surviving adapter surfaces and the
  historical note for the removed QA adapter layer
- [Consolidation plan](../../../docs/plans/2026-11-14-consolidate-tool-taxonomies.md) — The QA layer removal record
