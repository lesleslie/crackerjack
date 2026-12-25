"""ed25519 signing infrastructure for skill/agent distribution.

Thin re-export of :mod:`mcp_common.skills_signer`, the shared implementation
used by Bodai servers and clients. See that package for the full documentation
of the cryptographic surface.
"""

from __future__ import annotations

from mcp_common.skills_signer import (
    KEY_ID_BYTES,
    SIGNATURE_FIELDS_TO_STRIP,
    SUPPORTED_ALGORITHM,
    InvalidManifestAlgorithmError,
    Keypair,
    MalformedManifestError,
    PubkeyManifest,
    PubkeyManifestEntry,
    SignedPayload,
    SkillsSigner,
    SkillsSignerError,
    UnknownKeyIdError,
    build_pubkey_manifest,
    canonical_payload_for_signing,
    canonicalize_payload,
    generate_keypair,
    load_or_create_keypair,
    manifest_entry_from_dict,
    manifest_from_dict,
    merge_manifests,
    public_key_from_bytes,
    verify_signature,
)

__all__ = [
    "KEY_ID_BYTES",
    "SIGNATURE_FIELDS_TO_STRIP",
    "SUPPORTED_ALGORITHM",
    "InvalidManifestAlgorithmError",
    "Keypair",
    "MalformedManifestError",
    "PubkeyManifest",
    "PubkeyManifestEntry",
    "SignedPayload",
    "SkillsSigner",
    "SkillsSignerError",
    "UnknownKeyIdError",
    "build_pubkey_manifest",
    "canonical_payload_for_signing",
    "canonicalize_payload",
    "generate_keypair",
    "load_or_create_keypair",
    "manifest_entry_from_dict",
    "manifest_from_dict",
    "merge_manifests",
    "public_key_from_bytes",
    "verify_signature",
]
