"""AI service helpers.

Submodules are imported directly. Eager wildcard imports here would pull
``embeddings`` in whenever the leaf ``dimensions`` module is imported,
which recreates the ``semantic_models -> embeddings -> semantic_models``
cycle.
"""
