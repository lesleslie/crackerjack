"""Signature verification for skill/agent installers.

Thin re-export of :mod:`mcp_common.skills_signer.verify`.
"""

from __future__ import annotations

from mcp_common.skills_signer.verify import logger, verify_signature  # noqa: F401

__all__ = [
    "verify_signature",
]
