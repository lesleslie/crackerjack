"""Exception hierarchy for the skills_signer package.

Thin re-export of :mod:`mcp_common.skills_signer.errors`.
"""

from __future__ import annotations

from mcp_common.skills_signer.errors import (
    InvalidManifestAlgorithmError,
    MalformedManifestError,
    SkillsSignerError,
    UnknownKeyIdError,
)

__all__ = [
    "InvalidManifestAlgorithmError",
    "MalformedManifestError",
    "SkillsSignerError",
    "UnknownKeyIdError",
]
