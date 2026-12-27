from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from oneiric.routing import Catalogue, ProviderSpec, load_catalogue, resolve_task_model


class ProviderID(StrEnum):
    MINIMAX = "minimax"
    LLAMA_SERVER = "llama_server"


@dataclass(frozen=True)
class ProviderInfo:
    id: ProviderID
    name: str
    description: str
    requires_api_key: bool
    default_model: str
    setup_url: str
    cost_tier: str

    def __str__(self) -> str:
        return f"{self.name} ({self.id.value})"


def _matching_provider(
    catalogue: Catalogue,
    provider_id: ProviderID,
) -> ProviderSpec | None:
    providers = {provider.name: provider for provider in catalogue.providers}
    order = dict.fromkeys((*catalogue.fallback_chain, *providers))
    for name in order:
        provider = providers.get(name)
        if provider is None:
            continue
        if provider.name == provider_id.value or provider.name.startswith(
            f"{provider_id.value}-",
        ):
            return provider
    return None


def _default_model(catalogue: Catalogue, provider: ProviderSpec | None) -> str:
    if provider is not None:
        for label in ("deep", "balanced", "fallback"):
            if model := provider.models.get(label):
                return model
        if provider.models:
            return next(iter(provider.models.values()))
    return resolve_task_model("code_generation", catalogue) or ""


def build_provider_info(
    catalogue: Catalogue | None = None,
) -> dict[ProviderID, ProviderInfo]:
    catalogue = catalogue or load_catalogue()
    minimax = _matching_provider(catalogue, ProviderID.MINIMAX)
    llama_server = _matching_provider(catalogue, ProviderID.LLAMA_SERVER)
    return {
        ProviderID.MINIMAX: ProviderInfo(
            id=ProviderID.MINIMAX,
            name="MiniMax",
            description="Cloud provider configured in the Oneiric routing catalogue",
            requires_api_key=(
                minimax.require_auth if minimax is not None else True
            ),
            default_model=_default_model(catalogue, minimax),
            setup_url="https://platform.minimax.io/docs/guides/models-intro",
            cost_tier="medium",
        ),
        ProviderID.LLAMA_SERVER: ProviderInfo(
            id=ProviderID.LLAMA_SERVER,
            name="llama-server (llama.cpp)",
            description="Local llama.cpp provider when declared in the routing catalogue",
            requires_api_key=(
                llama_server.require_auth if llama_server is not None else False
            ),
            default_model=_default_model(catalogue, llama_server),
            setup_url="https://github.com/ggerganov/llama.cpp",
            cost_tier="free",
        ),
    }


PROVIDER_INFO: dict[ProviderID, ProviderInfo] = build_provider_info()


def list_providers() -> list[ProviderInfo]:
    return list(PROVIDER_INFO.values())


def get_provider_info(provider_id: ProviderID | str) -> ProviderInfo:
    if isinstance(provider_id, str):
        try:
            provider_id = ProviderID(provider_id.lower())
        except ValueError:
            available = [p.value for p in ProviderID]
            msg = f"Unknown provider: {provider_id}. Available: {available}"
            raise ValueError(msg) from None
    if provider_id not in PROVIDER_INFO:
        msg = f"Provider info not found: {provider_id}"
        raise ValueError(msg)
    return PROVIDER_INFO[provider_id]
