"""ed25519 keypair generation and serialization.

Thin re-export of :mod:`mcp_common.skills_signer.keys`.
"""

from __future__ import annotations

from mcp_common.skills_signer.keys import (
    KEY_ID_BYTES,
    Keypair,
    _derive_key_id,  # noqa: F401
    generate_keypair,
    load_or_create_keypair,
    public_key_from_bytes,
)

__all__ = [
    "KEY_ID_BYTES",
    "Keypair",
    "generate_keypair",
    "load_or_create_keypair",
    "public_key_from_bytes",
]
