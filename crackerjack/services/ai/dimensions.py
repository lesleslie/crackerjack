"""Leaf embedding-dimension constants for the fleet contract.

This module imports nothing from ``crackerjack.*`` on purpose: both
``crackerjack.models.semantic_models`` and
``crackerjack.services.ai.embeddings`` import it, and any crackerjack
import here would recreate the ``semantic_models -> embeddings ->
semantic_models`` cycle.
"""

from __future__ import annotations

from oneiric.observability.embedding_contract import FLEET_EMBEDDING_MODEL

FLEET_EMBEDDING_DIM = 1024

__all__ = ["FLEET_EMBEDDING_DIM", "FLEET_EMBEDDING_MODEL"]
