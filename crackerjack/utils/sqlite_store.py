"""SQLite adapters for the datetime types sqlite3 no longer defaults to.

Python 3.12 deprecated sqlite3's implicit ``datetime``/``date`` adapters
and warns on every use:

    DeprecationWarning: The default datetime adapter is deprecated as of
    Python 3.12; see the sqlite3 documentation for suggested replacement
    recipes

The adapters are scheduled for removal, so the fleet registers its own
equivalents instead of relying on the default.

The registered adapters reproduce the deprecated default's output
**exactly**, so the stored representation of every existing row is
unchanged:

    datetime -> ``value.isoformat(" ")``   (space separator)
    date     -> ``value.isoformat()``

Note the space separator. ``datetime.isoformat()`` uses ``"T"``, so
registering that instead would have silently rewritten the stored
format and broken any reader that parses it with a fixed pattern.

``sqlite3.register_adapter`` is process-global, which is exactly the
scope the deprecated default had - anything that relied on it keeps
working.

# req: REQ-GREENBASE-005 — easily-resolvable warning classes are
# eliminated across the fleet; this removes sqlite3's default-adapter
# DeprecationWarning at the source rather than filtering it.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

__all__ = ["register_default_adapters"]


def register_default_adapters() -> None:
    """Register the datetime/date adapters sqlite3 no longer defaults to.

    Idempotent: re-registering the same adapters is harmless, so every
    module that writes datetimes to sqlite can call this defensively.
    """
    sqlite3.register_adapter(datetime, lambda value: value.isoformat(" "))
    sqlite3.register_adapter(date, lambda value: value.isoformat())
