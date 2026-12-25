"""Deterministic JSON canonicalization for signature payloads.

Thin re-export of :mod:`mcp_common.skills_signer.canonicalize`.
"""

from __future__ import annotations

from mcp_common.skills_signer.canonicalize import (
    SIGNATURE_FIELDS_TO_STRIP,
    canonical_payload_for_signing,
    canonicalize_payload,
)

__all__ = [
    "SIGNATURE_FIELDS_TO_STRIP",
    "canonical_payload_for_signing",
    "canonicalize_payload",
]
