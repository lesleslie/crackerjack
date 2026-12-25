"""Signing API for skill/agent metadata.

Thin re-export of :mod:`mcp_common.skills_signer.sign`.
"""

from __future__ import annotations

from mcp_common.skills_signer.sign import SignedPayload, SkillsSigner

__all__ = [
    "SignedPayload",
    "SkillsSigner",
]
