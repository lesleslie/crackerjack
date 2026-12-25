"""Public-key manifest pinned in each server's ``/health``.

Thin re-export of :mod:`mcp_common.skills_signer.manifest`.
"""

from __future__ import annotations

from mcp_common.skills_signer.manifest import (
    SUPPORTED_ALGORITHM,
    PubkeyManifest,
    PubkeyManifestEntry,
    _public_key_to_b64,  # noqa: F401
    build_pubkey_manifest,
    manifest_entry_from_dict,
    manifest_from_dict,
    merge_manifests,
)

__all__ = [
    "SUPPORTED_ALGORITHM",
    "PubkeyManifest",
    "PubkeyManifestEntry",
    "build_pubkey_manifest",
    "manifest_entry_from_dict",
    "manifest_from_dict",
    "merge_manifests",
]
